"""P1.1 联姻与生育测试。"""

from __future__ import annotations

from conftest import adult_headers


async def test_marry_creates_spouse_and_relation(client):
    headers = await adult_headers(client, "婚配")
    resp = await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["spouse"]["name"]
    assert data["message"]

    resp = await client.get("/v1/books/family", headers=headers)
    lin = resp.json()["lineage"]
    assert lin["spouseCharacterId"]
    rels = {m["relation"] for m in lin["members"]}
    assert "夫" in rels or "妻" in rels

    # 二次成婚 → 409
    resp = await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 409


async def test_child_requires_marriage(client):
    headers = await adult_headers(client, "未婚")
    resp = await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 409


async def test_child_born_into_lineage(client):
    headers = await adult_headers(client, "生子")
    resp = await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 200
    resp = await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    child = resp.json()["child"]
    assert child["characterId"] and child["ageGy"] == 0.0

    resp = await client.get("/v1/books/family", headers=headers)
    lin = resp.json()["lineage"]
    rels = [m["relation"] for m in lin["members"]]
    assert "子" in rels or "女" in rels
    child_row = next(m for m in lin["members"] if m["relation"] in ("子", "女"))
    assert child_row["isNpc"] is True
    # 谱系边：父/母 → 子，共 2 条
    assert len([e for e in lin["edges"] if e["role"] in ("father", "mother")]) >= 2


async def test_household_ages_refresh_on_skip(client):
    headers = await adult_headers(client, "岁月")
    resp = await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 200
    resp = await client.post("/v1/life/skip", json={"years": 10, "locale": "zh"}, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    if data["alive"]:
        resp = await client.get("/v1/books/family", headers=headers)
        spouse = next(m for m in resp.json()["lineage"]["members"] if m["relation"] in ("夫", "妻"))
        assert spouse["ageGy"] >= 5
