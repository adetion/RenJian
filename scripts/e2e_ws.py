#!/usr/bin/env python3
"""P2.3 WebSocket 同席 E2E：起 uvicorn 子进程，两个玩家同席实时收发。

    MOCK_LLM=1 .venv/bin/python scripts/e2e_ws.py
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
PORT = int(os.environ.get("E2E_WS_PORT", "8099"))
BASE = "http://127.0.0.1:{}".format(PORT)
WS_BASE = "ws://127.0.0.1:{}".format(PORT)


async def wait_health(timeout: float = 20.0) -> None:
    deadline = asyncio.get_event_loop().time() + timeout
    async with httpx.AsyncClient(timeout=2.0) as c:
        while asyncio.get_event_loop().time() < deadline:
            try:
                r = await c.get(BASE + "/healthz")
                if r.status_code == 200:
                    return
            except Exception:
                pass
            await asyncio.sleep(0.3)
    raise RuntimeError("server not healthy")


async def main() -> int:
    tmp = tempfile.mkdtemp(prefix="jiazu-ws-")
    env = dict(os.environ)
    env.update(
        {
            "MOCK_LLM": "1",
            "DATABASE_URL": "sqlite+aiosqlite:///{}/ws.db".format(tmp),
            "PYTHONPATH": "{}/packages/kernel:{}/apps/api".format(ROOT, ROOT),
        }
    )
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
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        await wait_health()
        async with httpx.AsyncClient(base_url=BASE, timeout=10.0) as c:
            async def player(name: str):
                d = (await c.post("/v1/incarnate", json={"player_name": name, "device": "phone", "locale": "zh"})).json()
                return d["token"], d["character"]["characterId"]

            t1, _ = await player("WS甲")
            t2, _ = await player("WS乙")
            h1 = {"Authorization": "Bearer " + t1}
            h2 = {"Authorization": "Bearer " + t2}
            r = await c.post("/v1/scene/sync", headers=h1, json={"title": "WS 同席", "kind": "meet"})
            assert r.status_code == 200, r.text
            fid = r.json()["frame"]["frameId"]
            r = await c.post("/v1/scene/sync/{}/join".format(fid), headers=h2)
            assert r.status_code == 200, r.text

        import websockets

        async with websockets.connect("{}/ws/scene/sync/{}?token={}".format(WS_BASE, fid, t1)) as ws1, \
                   websockets.connect("{}/ws/scene/sync/{}?token={}".format(WS_BASE, fid, t2)) as ws2:
            hello1 = await asyncio.wait_for(ws1.recv(), timeout=5)
            hello2 = await asyncio.wait_for(ws2.recv(), timeout=5)
            assert '"type": "hello"' in hello1.replace("'", '"') or '"type":"hello"' in hello1.replace(" ", ""), hello1[:200]
            assert hello2
            await ws1.send('{"type":"say","text":"WS 实时一句话。"}')
            import json as _json

            got = None
            for _ in range(5):
                msg = await asyncio.wait_for(ws2.recv(), timeout=5)
                data = _json.loads(msg)
                if data.get("type") == "message" and data.get("message", {}).get("text") == "WS 实时一句话。":
                    got = data
                    break
            assert got is not None, "对方未收到 WebSocket 广播"
            print("[ok] websocket hello + say broadcast:", got["message"]["text"])

            # P2.4 同席动作：敬酒广播 + 关系变化
            await ws1.send('{"type":"act","action":"toast"}')
            act = None
            for _ in range(5):
                msg = await asyncio.wait_for(ws2.recv(), timeout=5)
                data = _json.loads(msg)
                if data.get("type") == "action":
                    act = data
                    break
            assert act is not None, "对方未收到 WebSocket 动作广播"
            assert act["narration"] and act["effects"], act
            assert act.get("sceneText"), "动作后应有 Narrator 场景更新"
            print("[ok] websocket action broadcast:", act["narration"])
    finally:
        proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), timeout=10)
        except Exception:
            proc.kill()
    print("\nE2E WS OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
