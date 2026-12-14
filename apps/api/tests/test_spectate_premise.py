"""游魂旁观 + 一句话降生。"""

from __future__ import annotations

from conftest import incarnate


async def test_spectate_is_public_and_safe(client):
    r = await client.get("/v1/spectate")
    assert r.status_code == 200
    data = r.json()
    assert "stories" in data
    assert "private" in data["note"].lower() or "私密" in data["note"]


async def test_one_sentence_birth_is_recorded(client, session):
    from jiazu_api import models

    data = await incarnate(client, "一句话")
    # 直接通过接口再次注入 premise，避免依赖随机中文名
    d = await client.post(
        "/v1/incarnate",
        json={"player_name": "一句话二", "device": "phone", "locale": "zh", "gender": "female", "premise": "我想做乱世里的医女"},
    )
    assert d.status_code == 201, d.text
    cid = d.json()["character"]["characterId"]
    c = await session.get(models.Character, cid)
    assert c is not None
    assert (c.attributes or {}).get("birthPremise") == "我想做乱世里的医女"
    assert data["character"]["characterId"] != cid
