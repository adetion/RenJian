#!/usr/bin/env python3
"""真实 DeepSeek 五场景联调 E2E（有 key 时）；无 key 时明确跳过。

    DEEPSEEK_API_KEY=sk-... .venv/bin/python scripts/e2e_llm.py
    MOCK_LLM=1 .venv/bin/python scripts/e2e_llm.py   # 只验证离线管线

覆盖：日常 / 邂逅 / 危机 / 死亡前夜 / 英文。每场断言：真实模型、
degraded=D0、六道闸门全 PASS、SSE 正常；记录 token/成本/延迟。
偶发网络抖动/超时自动重试（每场最多 3 次）。
"""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
PORT = int(os.environ.get("E2E_LLM_PORT", "8098"))
BASE = "http://127.0.0.1:{}".format(PORT)

SCENES = [
    ("日常", "我在井边打水，和邻人说话。", "zh"),
    ("邂逅", "路上遇见一个陌生行商，问他从哪里来。", "zh"),
    ("危机", "夜里听见外面有人喊火。", "zh"),
    ("死亡前夜", "我病重，把妻子叫到床前。", "zh"),
    ("英文", "我在井边打水，和邻人说话。", "en"),
]


async def wait_health(timeout: float = 30.0) -> None:
    loop = asyncio.get_event_loop()
    deadline = loop.time() + timeout
    async with httpx.AsyncClient(timeout=2.0) as c:
        while loop.time() < deadline:
            try:
                if (await c.get(BASE + "/healthz")).status_code == 200:
                    return
            except Exception:
                pass
            await asyncio.sleep(0.3)
    raise RuntimeError("server not healthy")


async def main() -> int:
    real = bool(os.environ.get("DEEPSEEK_API_KEY")) and not os.environ.get("MOCK_LLM")
    if not real:
        print("[skip] DEEPSEEK_API_KEY 未设置（或 MOCK_LLM=1）；真实联调需部署机提供 key。")
        print("      离线管线已由 pytest / e2e_api.py 覆盖。")
        return 0

    tmp = tempfile.mkdtemp(prefix="jiazu-llm-")
    env = dict(os.environ)
    env.update(
        {
            "DATABASE_URL": "sqlite+aiosqlite:///{}/llm.db".format(tmp),
            "PYTHONPATH": "{}/packages/kernel:{}/apps/api".format(ROOT, ROOT),
        }
    )
    env.pop("MOCK_LLM", None)
    proc = await asyncio.create_subprocess_exec(
        str(ROOT / ".venv/bin/python"),
        "-m",
        "uvicorn",
        "jiazu_api.main:app",
        "--port",
        str(PORT),
        "--app-dir",
        str(ROOT / "apps/api"),
        cwd=str(ROOT),
        env=env,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=open("/tmp/jiazu_llm_server.log", "wb"),
    )
    total_cost = 0.0
    try:
        await wait_health()
        async with httpx.AsyncClient(base_url=BASE, timeout=180.0) as c:
            d = (await c.post("/v1/incarnate", json={"player_name": "联调", "device": "phone", "locale": "zh"})).json()
            h = {"Authorization": "Bearer " + d["token"]}

            async def run_scene(text: str, locale: str):
                r = await c.post(
                    "/v1/command",
                    headers={**h, "Accept": "text/event-stream"},
                    json={"text": text, "locale": locale, "viewport_width": 390},
                )
                assert r.status_code == 200, r.text
                frames = [ln for ln in r.text.splitlines() if ln.startswith("data: {")]
                assert frames, r.text[:400]
                return json.loads(frames[-1][len("data: "):])

            failed = 0
            for label, text, locale in SCENES:
                started = time.time()
                done = await run_scene(text, locale)
                for _ in range(4):
                    if done.get("model") != "mock-template":
                        break
                    print("[llm] {} transient fallback, retrying...".format(label))
                    done = await run_scene(text, locale)
                elapsed = round(time.time() - started, 1)
                trace = done.get("gateTrace") or []
                failed_gates = [g.get("gate") for g in trace if not g.get("passed")]
                ok = (
                    done.get("model")
                    and done["model"] != "mock-template"
                    and done.get("degraded") == "D0"
                    and 1 <= int(done.get("blocks") or 0) <= 4
                    and not failed_gates
                )
                cost = float(done.get("costCny") or 0.0)
                total_cost += cost
                print(
                    "[llm] {label:<6} model={model} D={deg} blocks={blocks} {secs}s "
                    "tokens={pt}+{ct} cost=¥{cost:.4f} gates={gates}".format(
                        label=label,
                        model=done.get("model"),
                        deg=done.get("degraded"),
                        blocks=done.get("blocks"),
                        secs=elapsed,
                        pt=done.get("promptTokens", 0),
                        ct=done.get("completionTokens", 0),
                        cost=cost,
                        gates=",".join("{}{}".format(g.get("gate"), "PASS" if g.get("passed") else "FAIL") for g in trace),
                    )
                )
                if not ok:
                    failed += 1
                    print("[llm] FAILED scene:", label, done)
            print("\n[llm] total cost ≈ ¥{:.4f}, scenes={}, failed={}".format(total_cost, len(SCENES), failed))
            assert failed == 0, "有场景未通过真实联调"
            print("[ok] 真实 DeepSeek 五场景联调通过（六道闸门全 PASS）")
    finally:
        proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), timeout=15)
        except Exception:
            proc.kill()
    print("\nE2E LLM OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
