"""P1.26 子女成年事件：时间跳帧跨过 16 岁写编年事件。"""

from __future__ import annotations

import pytest

from conftest import adult_headers

GS_YEAR = 31_556_952


async def test_child_grown_event_on_skip(client, session):
    headers = await adult_headers(client, "成年")
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    r = await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    child_id = r.json()["child"]["characterId"]

    from jiazu_api import models

    me = (await client.get("/v1/life", headers=headers)).json()
    now_gs = int(me["worldClock"]["currentGameSeconds"])
    child = await session.get(models.Character, child_id)
    child.birth_game_seconds = now_gs - 15 * GS_YEAR
    child.birth_gy = int(child.birth_game_seconds // GS_YEAR)
    child.age_gy = 15.0
    await session.commit()

    r = await client.post("/v1/life/skip", json={"years": 2, "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    if not r.json().get("alive"):
        pytest.skip("推演中自然死亡，换随机种子再测成年事件")

    book = (await client.get("/v1/books/chronicle", headers=headers)).json()
    texts = [e.get("text", "") for e in book["entries"]]
    assert any("子女成年" in t for t in texts), texts
