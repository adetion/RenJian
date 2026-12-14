"""P1.2 家族共治：族产 / 分家 / 族会 / 继承 / 五服近亲。"""

from __future__ import annotations

from conftest import adult_headers


async def test_estate_summary(client):
    headers = await adult_headers(client, "家产")
    resp = await client.get("/v1/family/estate", headers=headers)
    assert resp.status_code == 200, resp.text
    est = resp.json()["estate"]
    assert est["household"]["id"]
    assert est["household"]["wealthBei"] > 0
    assert est["household"]["memberCount"] >= 3
    assert est["zong"]["name"] and est["family"]["name"]


async def test_split_household(client):
    headers = await adult_headers(client, "分家")
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    before = (await client.get("/v1/family/estate", headers=headers)).json()["estate"]["household"]
    resp = await client.post("/v1/family/split", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["householdId"] != before["id"]
    assert data["shareBei"] > 0
    assert len(data["members"]) >= 2

    after = (await client.get("/v1/family/estate", headers=headers)).json()["estate"]["household"]
    assert after["id"] == data["householdId"]
    assert after["wealthBei"] == data["shareBei"]
    # 旧户仍存在（父母），新户是自己当家
    assert after["headCharacterId"] == data["members"][0]["characterId"]


async def test_family_meeting(client):
    headers = await adult_headers(client, "族议")
    resp = await client.post("/v1/family/meeting", json={"topic": "族产", "locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["verdict"]
    assert data["wealthBei"] > 0
    resp = await client.post("/v1/family/meeting", json={"topic": "婚", "locale": "zh"}, headers=headers)
    assert "同姓不婚" in resp.json()["verdict"]


async def test_inheritance_on_death(client):
    headers = await adult_headers(client, "继承")
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    resp = await client.post("/v1/life/skip", json={"years": 60, "locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["alive"] is False
    inheritance = data["settlement"]["inheritance"]
    assert inheritance, data["settlement"]
    assert inheritance[0]["shareBei"] > 0


async def test_close_kin_detection(session):
    from jiazu_api import models
    from jiazu_api.family import are_close_kin
    from jiazu_api.repositories import new_id

    def ident(i: str, name: str) -> models.Identity:
        return models.Identity(
            id=i,
            tier="presumed",
            surname="姬",
            clan_name="井",
            given_name=name,
            full_name=name,
            gender="male",
            birth_gy=0,
            home_town="丰里",
            father_name="",
            quad_hash="quad_" + i,
            state="active",
        )

    grand = ident("id_grand", "祖")
    a = ident("id_a", "甲")
    b = ident("id_b", "乙")
    session.add_all([grand, a, b])
    await session.flush()
    for child in (a, b):
        session.add(models.LineageEdge(id=new_id("ln"), parent_identity_id=grand.id, child_identity_id=child.id, role="father"))
    await session.flush()
    assert await are_close_kin(session, a.id, b.id) is True
    assert await are_close_kin(session, a.id, "id_unrelated") is False
