"""P1.4 婚配候选与同姓/近亲校验。"""

from __future__ import annotations

from conftest import adult_headers


async def _me(client, headers):
    return (await client.get("/v1/character", headers=headers)).json()


async def test_candidates_are_opposite_gender_and_other_surname(client):
    headers = await adult_headers(client, "候选")
    me = await _me(client, headers)
    my_surname = me["identity"]["surname"]
    resp = await client.get("/v1/family/marriage_candidates", headers=headers)
    assert resp.status_code == 200, resp.text
    cands = resp.json()["candidates"]
    assert len(cands) == 3
    for c in cands:
        assert c["candidateId"] and c["name"]
        assert c["surname"] != my_surname
        assert c["gender"] != me["character"]["gender"]
        assert c["ageGy"] >= 0


async def test_marry_chosen_candidate(client):
    headers = await adult_headers(client, "选婚")
    cands = (await client.get("/v1/family/marriage_candidates", headers=headers)).json()["candidates"]
    chosen = cands[0]
    resp = await client.post(
        "/v1/family/marry",
        json={"locale": "zh", "candidate_id": chosen["candidateId"]},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["spouse"]["name"] == chosen["name"]
    lin = (await client.get("/v1/books/family", headers=headers)).json()["lineage"]
    assert lin["spouseCharacterId"] == chosen["candidateId"]
    assert any(m["relation"] == "夫" or m["relation"] == "妻" for m in lin["members"])


async def test_same_surname_candidate_rejected(client, session):
    from jiazu_api import models
    from jiazu_api.repositories import new_id

    headers = await adult_headers(client, "同姓")
    me = await _me(client, headers)
    my_identity = me["identity"]
    # 造一个同姓候选（表亲/同宗 NPC）
    ident = models.Identity(
        id=new_id("id"),
        tier="presumed",
        surname=my_identity["surname"],
        clan_name=my_identity["clanName"] or "",
        given_name="某",
        full_name="{}某".format(my_identity["clanName"] or my_identity["surname"]),
        gender="female" if me["character"]["gender"] == "male" else "male",
        birth_gy=my_identity["birthGy"],
        home_town=my_identity["homeTown"],
        father_name="祖",
        quad_hash=new_id("q"),
        state="active",
    )
    session.add(ident)
    await session.flush()
    cand = models.Character(
        id=new_id("ch"),
        identity_id=ident.id,
        name=ident.full_name,
        gender=ident.gender,
        birth_gy=ident.birth_gy,
        birth_game_seconds=ident.birth_gy * 31_556_952,
        life_state="alive",
        age_gy=20.0,
        location_id=me["character"]["locationId"],
        is_npc=True,
    )
    session.add(cand)
    await session.commit()

    resp = await client.post(
        "/v1/family/marry", json={"locale": "zh", "candidate_id": cand.id}, headers=headers
    )
    assert resp.status_code == 409, resp.text
    assert "同姓不婚" in resp.json()["error"]["message"] or "同姓不婚" in str(resp.json())


async def test_marriage_market_reflects_world_echo(client, session):
    from conftest import adult_headers
    from jiazu_api import models
    from jiazu_api.repositories import new_id

    h = await adult_headers(client, "风声婚配")
    me = (await client.get("/v1/life", headers=h)).json()
    loc = me["character"].get("locationId") or "li_feng"
    session.add(models.WorldRipple(id=new_id("wr"), place_id=loc, action="丑闻", effects={"marriage": -0.3}))
    await session.commit()
    r = await client.get("/v1/family/marriage_candidates", headers=h)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["marriageEcho"] <= -0.3
    assert "风声" in data["echoNote"] or "说亲" in data["echoNote"]
