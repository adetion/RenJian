"""史册提要：总结、节点、未了、前世回响。"""

from __future__ import annotations

from conftest import incarnate


async def test_chronicle_has_life_digest(client):
    d = await incarnate(client, "史册甲", age=20.0, gender="male")
    h = {"Authorization": "Bearer " + d["token"]}
    # 一次有分量的家庭事件
    assert (await client.post("/v1/family/marry", json={"locale": "zh"}, headers=h)).status_code == 200
    data = (await client.get("/v1/books/chronicle", headers=h)).json()
    dg = data.get("digest") or {}
    assert dg.get("summary"), data
    assert dg.get("headline"), dg
    assert isinstance(dg.get("chapters"), list)
    assert isinstance(dg.get("keyEvents"), list)
    assert isinstance(dg.get("unresolved"), list)
    assert dg.get("rebirth"), dg
    # /v1/chronicle 也返回同一份提要
    c = (await client.get("/v1/chronicle", headers=h)).json()
    assert c.get("digest", {}).get("summary"), c


async def test_archive_keeps_digest_and_past_life_memory(client):
    d = await incarnate(client, "入史甲", age=20.0, gender="male")
    h = {"Authorization": "Bearer " + d["token"]}
    assert (await client.post("/v1/family/marry", json={"locale": "zh"}, headers=h)).status_code == 200
    skip = await client.post("/v1/life/skip", json={"years": 90}, headers=h)
    assert skip.status_code == 200, skip.text
    assert skip.json().get("alive") is False, skip.text
    mine = await client.get("/v1/lives/mine/current", headers=h)
    assert mine.status_code == 200, mine.text
    archive = mine.json().get("archive") or mine.json() or {}
    assert archive.get("archiveId"), mine.text
    detail = await client.get(f"/v1/lives/{archive['archiveId']}")
    assert detail.status_code == 200, detail.text
    mems = (await client.get("/v1/books/memory?limit=100", headers=h)).json()
    past = mems.get("pastLife") or []
    assert any("前世提要" in (m.get("summary") or "") for m in past), past
