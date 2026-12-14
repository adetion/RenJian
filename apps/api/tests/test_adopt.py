"""P2.22 过继：无亲生子女者可过继，入谱入同户。"""

from __future__ import annotations

from conftest import adult_headers


async def test_adopt_when_childless(client):
    headers = await adult_headers(client, "过继")
    r = await client.post("/v1/family/adopt", json={"locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    child = r.json()["child"]
    assert child["characterId"] and child["name"]
    lin = (await client.get("/v1/books/family", headers=headers)).json()["lineage"]
    rels = [m["relation"] for m in lin["members"]]
    assert "养子" in rels or "养女" in rels, rels


async def test_adopt_blocked_when_has_child(client):
    headers = await adult_headers(client, "有子")
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    r = await client.post("/v1/family/adopt", json={"locale": "zh"}, headers=headers)
    assert r.status_code == 409
