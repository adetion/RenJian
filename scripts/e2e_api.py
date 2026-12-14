#!/usr/bin/env python3
"""P0 API 端到端冒烟：ASGI 内存调用（无需起服务器、无需真实模型）。

    MOCK_LLM=1 .venv/bin/python scripts/e2e_api.py

覆盖：healthz → incarnate → bootstrap → command(SSE) → encounters → approach
      → board 发/读 → letters 发/读 → books → chronicle → volumes → 401。
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages" / "kernel"))
sys.path.insert(0, str(ROOT / "apps" / "api"))

os.environ.setdefault("MOCK_LLM", "1")
_tmp = tempfile.mkdtemp(prefix="jiazu-e2e-")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///" + os.path.join(_tmp, "e2e.db"))

import httpx  # noqa: E402
from jiazu_api.main import app  # noqa: E402


async def main() -> int:
    ok = 0
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://e2e") as c:
            r = await c.get("/healthz"); assert r.status_code == 200, r.text
            print("[ok] healthz", r.json()["db"], "mock", r.json()["mockLlm"]); ok += 1

            r = await c.post("/v1/incarnate", json={"player_name": "e2e", "device": "phone", "locale": "zh"})
            assert r.status_code in (200, 201), r.text
            data = r.json(); token = data["token"]; cid = data["character"]["characterId"]
            h = {"Authorization": "Bearer " + token}
            print("[ok] incarnate", data["character"]["name"], "firstLife", data["character"]["isFirstLife"]); ok += 1

            r = await c.get("/v1/bootstrap", headers=h); assert r.status_code == 200
            wc = r.json()["worldClock"]; assert abs(float(wc["rateWorldGdPerHour"]) - 10.1456) < 0.01
            print("[ok] bootstrap", wc["display"], "rate", wc["rateWorldGdPerHour"]); ok += 1

            r = await c.post("/v1/command", headers={**h, "Accept": "text/event-stream"},
                             json={"text": "看", "locale": "zh", "viewport_width": 390})
            assert r.status_code == 200 and "event: done" in r.text
            frames = [ln for ln in r.text.splitlines() if ln.startswith("data: {")]
            assert frames, r.text[:300]
            print("[ok] command SSE", len(frames), "frames"); ok += 1

            r = await c.get("/v1/encounters", headers=h); assert r.status_code == 200
            enc = r.json().get("encounters", []); assert enc, r.text
            sid = enc[0].get("strangerId")
            print("[ok] encounters", len(enc)); ok += 1

            r = await c.post("/v1/encounters/{}/approach".format(sid), headers=h, json={"locale": "zh"})
            assert r.status_code == 200 and r.json().get("blocks"), r.text
            print("[ok] approach blocks", len(r.json()["blocks"])); ok += 1

            r = await c.post("/v1/board", headers=h, json={"text": "寻牛一头，见者告里门。"}); assert r.status_code in (200, 201)
            r = await c.get("/v1/board", headers=h); assert r.json()["posts"]; ok += 1
            print("[ok] board post/read")

            r = await c.post("/v1/letters", headers=h, json={"to": "", "body": "问邻家安。"}); assert r.status_code in (200, 201)
            r = await c.get("/v1/letters", headers=h); assert r.json()["letters"]; ok += 1
            print("[ok] letters send/inbox")

            for book in ("family", "relations", "chronicle", "memory"):
                r = await c.get("/v1/books/" + book, headers=h); assert r.status_code == 200, (book, r.text)
            print("[ok] books family/relations/chronicle/memory"); ok += 1

            r = await c.get("/v1/chronicle", headers=h); assert r.status_code == 200
            r = await c.get("/v1/volumes", headers=h); assert r.status_code == 200 and r.json().get("current")
            print("[ok] chronicle + volumes"); ok += 1

            r = await c.get("/v1/life", headers=h); assert r.status_code == 200 and r.json()["alive"]
            r = await c.post("/v1/life/skip", headers=h, json={"years": 60, "locale": "zh"})
            assert r.status_code == 200 and r.json()["alive"] is False, r.text
            settle = r.json()["settlement"]
            assert settle["biography"] and settle["keptMemories"]
            r = await c.post("/v1/life/rebirth", headers=h, json={"locale": "zh"})
            assert r.status_code == 200 and r.json()["inheritedMemories"], r.text
            print("[ok] life skip/death/rebirth", settle["deathAgeGy"], "岁，记忆", len(settle["keptMemories"])); ok += 1

            r = await c.post("/v1/family/marry", headers=h, json={"locale": "zh"})
            assert r.status_code == 200 and r.json()["spouse"]["name"], r.text
            r = await c.post("/v1/family/child", headers=h, json={"locale": "zh"})
            assert r.status_code == 200 and r.json()["child"]["name"], r.text
            r = await c.get("/v1/books/family", headers=h)
            assert r.status_code == 200 and any(m["relation"] in ("夫", "妻") for m in r.json()["lineage"]["members"])
            print("[ok] marry + child + family book"); ok += 1

            r = await c.get("/v1/family/estate", headers=h)
            assert r.status_code == 200 and r.json()["estate"]["household"]["wealthBei"] > 0, r.text
            r = await c.post("/v1/family/meeting", headers=h, json={"topic": "族产", "locale": "zh"})
            assert r.status_code == 200 and r.json()["verdict"], r.text
            r = await c.post("/v1/family/split", headers=h, json={"locale": "zh"})
            assert r.status_code == 200 and r.json()["householdId"], r.text
            print("[ok] estate + meeting + split"); ok += 1

            # 传三代：跳 22 年，NPC 子女自动婚育
            r = await c.post("/v1/life/skip", headers=h, json={"years": 20, "locale": "zh"})
            assert r.status_code == 200, r.text
            skip_data = r.json()
            r = await c.get("/v1/books/family", headers=h)
            rels = [m["relation"] for m in r.json()["lineage"]["members"]]
            if skip_data.get("alive"):
                assert ("孙" in rels or "孙女" in rels), rels
                print("[ok] three generations", rels)
            else:
                # 转世后不再是首世，婴幼儿死亡率真实存在；早夭时只校验死亡/族谱可读
                assert skip_data.get("settlement", {}).get("biography")
                rb = await c.post("/v1/life/rebirth", headers=h, json={"locale": "zh"})
                assert rb.status_code == 200, rb.text
                print("[ok] life continued (died young; rebirth done; three-gen covered by pytest)")
            ok += 1

            r = await c.post("/v1/bubble/start", headers=h, json={"kind": "scene"})
            assert r.status_code == 200, r.text
            bid = r.json()["bubbleId"]
            r = await c.post("/v1/bubble/end", headers=h, json={"bubbleId": bid})
            assert r.status_code == 200 and r.json()["montage"], r.text
            print("[ok] bubble start/end debt", r.json()["debtGameDays"]); ok += 1

            d2 = (await c.post("/v1/incarnate", json={"player_name": "同席客", "device": "phone", "locale": "zh"})).json()
            h2 = {"Authorization": "Bearer " + d2["token"]}
            r = await c.post("/v1/scene/sync", headers=h, json={"title": "E2E 同席", "kind": "meet"})
            assert r.status_code == 200, r.text
            fid = r.json()["frame"]["frameId"]
            r = await c.post("/v1/scene/sync/{}/join".format(fid), headers=h2)
            assert r.status_code == 200, r.text
            r = await c.post("/v1/scene/sync/{}/say".format(fid), headers=h, json={"text": "E2E 同席一句话。"})
            assert r.status_code == 200, r.text
            r = await c.get("/v1/scene/sync/{}/messages".format(fid), headers=h2)
            assert r.status_code == 200 and any("E2E 同席一句话" in m["text"] for m in r.json()["messages"]), r.text
            r = await c.post("/v1/scene/sync/{}/say".format(fid), headers=h, json={"text": "结盟", "action": "ally"})
            assert r.status_code == 200, r.text
            act = r.json()
            assert act["narration"], act
            if act.get("alliances"):
                r = await c.get("/v1/family/alliances", headers=h)
                assert r.status_code == 200 and r.json()["alliances"], r.text
                print("[ok] clan alliance from sync ally")
            else:
                print("[ok] sync ally (same zong; alliance covered by pytest)")
            print("[ok] sync frame (2 players)"); ok += 1

            r = await c.post("/v1/volumes/advance", headers={**h, "X-Admin-Token": "dev-admin"})
            assert r.status_code == 200 and r.json()["summary"], r.text
            print("[ok] volumes advance", r.json()["current"]["eraLabel"]); ok += 1

            r = await c.get("/v1/character"); assert r.status_code == 401
            print("[ok] 401 without auth"); ok += 1

    print("\nE2E OK：{} 组检查通过。".format(ok))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
