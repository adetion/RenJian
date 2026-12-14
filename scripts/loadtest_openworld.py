#!/usr/bin/env python3
"""开放世界只读压测：登录、地图、在线心跳；不创建交易/委托/聊天内容。

用法：
  LOADTEST_ACCOUNTS='[{"identifier":"...","password":"..."}]' \
    python scripts/loadtest_openworld.py --base https://renjian.wop.cc --concurrency 3 --seconds 30
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import time
from typing import Any, Dict, List

import httpx


async def one_worker(token: str, base: str, seconds: float, idx: int) -> Dict[str, Any]:
    lat: List[float] = []
    errors: List[str] = []
    workers: Dict[str, int] = {}
    deadline = time.monotonic() + seconds
    async with httpx.AsyncClient(base_url=base, timeout=30.0) as c:
        h = {"Authorization": "Bearer " + token}
        while time.monotonic() < deadline:
            started = time.perf_counter()
            try:
                resp = await c.get("/v1/world/map", headers=h)
                wid = resp.headers.get("X-Worker-Pid", "unknown")
                workers[wid] = workers.get(wid, 0) + 1
                if resp.status_code != 200:
                    errors.append("map:" + str(resp.status_code))
                else:
                    await c.post("/v1/world/presence", headers=h, json={"activity": "压测巡视"})
            except Exception as exc:  # noqa: BLE001
                errors.append(type(exc).__name__ + ":" + str(exc)[:120])
            lat.append((time.perf_counter() - started) * 1000.0)
            await asyncio.sleep(0.05)
    return {"idx": idx, "lat": lat, "errors": errors, "workers": workers}


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://renjian.wop.cc")
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--seconds", type=float, default=20.0)
    args = ap.parse_args()
    raw = os.environ.get("LOADTEST_ACCOUNTS", "")
    if not raw:
        print("set LOADTEST_ACCOUNTS JSON list")
        return 2
    accounts = json.loads(raw)
    if not accounts:
        print("empty LOADTEST_ACCOUNTS")
        return 2
    started = time.monotonic()
    # 先按账号登录一次，再复用 token，避免压测自身触发登录限流。
    tokens: List[str] = []
    async with httpx.AsyncClient(base_url=args.base, timeout=30.0) as login_client:
        for account in accounts:
            r = await login_client.post("/v1/auth/login", json={"identifier": account["identifier"], "password": account["password"]})
            if r.status_code != 200:
                print("login failed for {}: {} {}".format(account.get("identifier"), r.status_code, r.text[:200]))
                return 3
            tokens.append(r.json()["token"])
    results = await asyncio.gather(*[
        one_worker(tokens[i % len(tokens)], args.base, args.seconds, i)
        for i in range(max(1, args.concurrency))
    ])
    lat = [x for r in results for x in r["lat"]]
    errors = [e for r in results for e in r["errors"]]
    worker_counts: Dict[str, int] = {}
    for r in results:
        for k, v in (r.get("workers") or {}).items():
            worker_counts[k] = worker_counts.get(k, 0) + v
    lat.sort()

    def pct(p: float) -> float:
        if not lat:
            return 0.0
        return lat[min(len(lat) - 1, max(0, int(len(lat) * p) - 1))]

    print(json.dumps({
        "base": args.base,
        "concurrency": args.concurrency,
        "seconds": args.seconds,
        "requests": len(lat),
        "errors": len(errors),
        "errorSamples": errors[:5],
        "workerDistribution": worker_counts,
        "latencyMs": {
            "mean": round(statistics.mean(lat), 1) if lat else 0,
            "p50": round(pct(0.50), 1),
            "p95": round(pct(0.95), 1),
            "max": round(max(lat), 1) if lat else 0,
        },
        "elapsed": round(time.monotonic() - started, 2),
    }, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
