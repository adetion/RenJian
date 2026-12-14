#!/usr/bin/env python3
"""并发压测（P3.3）：本机 mock 模式下测 API 吞吐/延迟，为 30k 容量规划取基准。

    MOCK_LLM=1 .venv/bin/python scripts/loadtest.py --users 100 --ops 300

流程：每个虚拟用户先 incarnate（真实建角色/家族/身份/人格），再交替
GET /v1/life、POST /v1/command（SSE）。只用于本地容量基准，不代表线上 30k。
"""

from __future__ import annotations

import argparse
import asyncio
import os
import statistics
import time

import httpx

BASE = os.environ.get("LOAD_BASE", "http://127.0.0.1:8095")


async def wait_health(timeout=30.0):
    deadline = time.time() + timeout
    async with httpx.AsyncClient(timeout=2) as c:
        while time.time() < deadline:
            try:
                if (await c.get(BASE + "/healthz")).status_code == 200:
                    return
            except Exception:
                pass
            await asyncio.sleep(0.3)
    raise RuntimeError("server not healthy")


async def virtual_user(user_id: int, ops: int, results: list, errors: list):
    async with httpx.AsyncClient(base_url=BASE, timeout=120.0) as c:
        try:
            t0 = time.perf_counter()
            d = (await c.post(
                "/v1/incarnate",
                json={"player_name": "压测{}".format(user_id), "device": "phone", "locale": "zh"},
            )).json()
            results.append(("incarnate", time.perf_counter() - t0))
            h = {"Authorization": "Bearer " + d["token"]}
            for i in range(max(1, ops)):
                t = time.perf_counter()
                if i % 2 == 0:
                    r = await c.get("/v1/life", headers=h)
                else:
                    r = await c.post(
                        "/v1/command",
                        headers={**h, "Accept": "text/event-stream"},
                        json={"text": "看", "locale": "zh", "viewport_width": 390},
                    )
                if r.status_code >= 400:
                    errors.append((r.status_code, r.text[:120]))
                else:
                    results.append(("command" if i % 2 else "life", time.perf_counter() - t))
        except Exception as exc:
            errors.append((type(exc).__name__, str(exc)[:120]))


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=100)
    ap.add_argument("--ops", type=int, default=3)
    args = ap.parse_args()
    await wait_health()
    results, errors = [], []
    t0 = time.perf_counter()
    await asyncio.gather(*(virtual_user(i, args.ops, results, errors) for i in range(args.users)))
    elapsed = time.perf_counter() - t0
    by_kind = {}
    for kind, dt in results:
        by_kind.setdefault(kind, []).append(dt)
    print("[load] users={} ops/user={} elapsed={:.1f}s requests={} errors={}".format(
        args.users, args.ops, elapsed, len(results), len(errors)
    ))
    for kind, vals in sorted(by_kind.items()):
        vals = sorted(vals)
        p50 = vals[len(vals) // 2]
        p95 = vals[int(len(vals) * 0.95) - 1] if len(vals) > 1 else vals[0]
        print("[load] {:<10} n={:<5} p50={:.3f}s p95={:.3f}s mean={:.3f}s".format(
            kind, len(vals), p50, p95, statistics.mean(vals)
        ))
    if errors:
        print("[load] sample errors:", errors[:5])
        return 1
    print("[load] OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
