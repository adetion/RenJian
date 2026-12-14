"""屏蔽/举报。"""

from __future__ import annotations

from conftest import adult_headers


async def test_block_and_report(client):
    ha = await adult_headers(client, "甲屏")
    hb = await adult_headers(client, "乙屏")
    bchar = (await client.get("/v1/life", headers=hb)).json()["character"]["characterId"]
    r = await client.post("/v1/moderation/block", json={"characterId": bchar, "block": True}, headers=ha)
    assert r.status_code == 200, r.text
    blocks = (await client.get("/v1/moderation/blocks", headers=ha)).json()
    assert bchar in blocks["characterIds"]
    rep = await client.post("/v1/moderation/report", json={"characterId": bchar, "category": "harassment", "text": "test"}, headers=ha)
    assert rep.status_code == 200, rep.text
    unblock = await client.post("/v1/moderation/block", json={"characterId": bchar, "block": False}, headers=ha)
    assert unblock.status_code == 200
