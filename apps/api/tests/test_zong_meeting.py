"""P2.11 跨玩家族会：同宗两名真实玩家共议。"""

from __future__ import annotations

from conftest import incarnate


async def _player(client, name):
    d = await incarnate(client, name, age=20)
    h = {"Authorization": "Bearer " + d["token"]}
    ch = (await client.get("/v1/character", headers=h)).json()
    return h, ch["character"], ch["identity"]


async def _married_pair(client):
    people = []
    for i in range(20):
        people.append(await _player(client, "族会{}".format(i)))
        for j in range(len(people) - 1):
            ca, cb = people[j][2], people[-1][2]
            if ca["surname"] != cb["surname"] and ca["gender"] != cb["gender"]:
                (ha, cha, _), (hb, chb, _) = people[j], people[-1]
                r = await client.post("/v1/family/propose", json={"targetCharacterId": chb["characterId"], "viaMatchmaker": True}, headers=ha)
                if r.status_code != 200:
                    continue
                pid = r.json()["proposalId"]
                r = await client.post("/v1/family/proposals/{}/respond".format(pid), json={"accept": True}, headers=hb)
                if r.status_code == 200:
                    return (ha, cha), (hb, chb)
    raise AssertionError("未找到可成婚的玩家对")


async def test_zong_meeting_with_two_players(client):
    (ha, ca), (hb, cb) = await _married_pair(client)
    r = await client.post("/v1/family/zong/meeting", json={"topic": "族产"}, headers=ha)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["verdict"]
    names = {p["name"] for p in data["participants"]}
    assert ca["name"] in names and cb["name"] in names
    assert data["memberWealthBei"] >= 0


async def test_zong_meeting_needs_two_players(client):
    h, c, _ = await _player(client, "独族")
    r = await client.post("/v1/family/zong/meeting", json={"topic": "族产"}, headers=h)
    assert r.status_code == 409


async def test_zong_meeting_split_decision_applies(client):
    (ha, ca), (hb, cb) = await _married_pair(client)
    before = (await client.get("/v1/family/estate", headers=ha)).json()["estate"]["household"]["id"]
    r = await client.post(
        "/v1/family/zong/meeting", json={"topic": "分家", "decision": "split"}, headers=ha
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["applied"] and data["applied"]["kind"] == "split"
    assert data["applied"]["householdId"] != before
    after = (await client.get("/v1/family/estate", headers=ha)).json()["estate"]["household"]
    assert after["id"] == data["applied"]["householdId"]
    # 配偶（另一玩家）也随之迁入新户
    est_b = (await client.get("/v1/family/estate", headers=hb)).json()["estate"]["household"]
    assert est_b["id"] == data["applied"]["householdId"]


async def test_zong_meeting_arrange_marriage_for_adult_child(client, session):
    from sqlalchemy import select
    from jiazu_api import models

    # 1) 两名玩家成婚（同宗/同居）
    (ha, ca), (hb, cb) = await _married_pair(client)
    ca_identity_surname = (await client.get("/v1/character", headers=ha)).json()["identity"]["surname"]
    # 2) 生子
    r = await client.post("/v1/family/child", json={"locale": "zh"}, headers=ha)
    assert r.status_code == 200, r.text
    child_id = r.json()["child"]["characterId"]
    # 3) 与另一异宗玩家结盟（须与孩子姓氏不同，孩子可能随父姓）
    child_row = await session.get(models.Character, child_id)
    child_ident = await session.get(models.Identity, child_row.identity_id)
    child_surname = child_ident.surname
    our_zong = (await client.get("/v1/family/estate", headers=ha)).json()["estate"]["zong"]["id"]
    other = None
    for i in range(14):
        d = await client.post("/v1/incarnate", json={"player_name": "盟族{}".format(i), "device": "phone", "locale": "zh", "gender": "male"})
        # 成年后才能同席
        if d.status_code == 201:
            from jiazu_api import db, models
            factory = db.get_session_factory()
            async with factory() as s2:
                c2 = await s2.get(models.Character, d.json()["character"]["characterId"])
                if c2 is not None:
                    c2.age_gy = 20.0
                    c2.life_anchor_age_gy = 20.0
                    if ca.get("locationId"):
                        c2.location_id = ca["locationId"]
                        hh = await s2.get(models.Household, c2.household_id) if c2.household_id else None
                        if hh is not None:
                            hh.location_id = ca["locationId"]
                    await s2.commit()
        if d.status_code != 201:
            continue
        hx = {"Authorization": "Bearer " + d.json()["token"]}
        zx = (await client.get("/v1/family/estate", headers=hx)).json()["estate"]["zong"]["id"]
        sx = (await client.get("/v1/character", headers=hx)).json()["identity"]["surname"]
        if zx != our_zong and sx != child_surname:
            other = hx
            break
    assert other is not None
    r = await client.post("/v1/scene/sync", json={"title": "盟"}, headers=ha)
    fid = r.json()["frame"]["frameId"]
    await client.post("/v1/scene/sync/{}/join".format(fid), headers=other)
    r = await client.post("/v1/scene/sync/{}/say".format(fid), json={"text": "盟", "action": "ally"}, headers=ha)
    assert r.status_code == 200 and r.json().get("alliances"), r.text

    # 4) 把孩子设为成年
    child = await session.get(models.Character, child_id)
    child.age_gy = 18.0
    await session.commit()

    r = await client.post(
        "/v1/family/zong/meeting", json={"topic": "婚", "decision": "arrange"}, headers=ha
    )
    assert r.status_code == 200, r.text
    applied = r.json()["applied"]
    assert applied and applied["kind"] == "arranged_marriage"
    assert applied["childCharacterId"] == child_id
    assert applied["spouseName"]
    assert "定了" in r.json()["verdict"]
