"""宿忆因果谱与家族接力托管。"""

from __future__ import annotations

from conftest import adult_headers


async def test_karma_and_household_trust(client):
    headers = await adult_headers(client, "托管")
    trust = (await client.get("/v1/family/trust", headers=headers)).json()
    assert trust["householdId"]
    assert trust["candidates"]
    target = trust["candidates"][0]["characterId"]
    r = await client.post("/v1/family/trust", json={"stewardCharacterId": target, "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["steward"]["characterId"] == target

    # 死亡后：因果谱与托管接任都不应崩
    d = await client.post("/v1/life/skip", json={"years": 70, "locale": "zh"}, headers=headers)
    assert d.status_code == 200, d.text
    karma = (await client.get("/v1/karma", headers=headers)).json()
    assert len(karma["nodes"]) >= 1
    fam = (await client.get("/v1/books/family", headers=headers)).json()
    assert fam["lineage"]["members"]
