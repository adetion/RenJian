"""世界认领：新玩家/已死玩家认领待产空位，成为某户孩子。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from conftest import adult_headers


async def _married(client, name="婚者"):
    headers = await adult_headers(client, name, age=20)
    m = await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    assert m.status_code == 200, m.text
    return headers


async def _make_offer(client, headers, visibility="open"):
    r = await client.post("/v1/family/child/offers", json={"visibility": visibility}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


async def _register(client, username):
    r = await client.post(
        "/v1/auth/register",
        json={"username": username, "password": "abc12345", "device": "web", "locale": "zh"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["hasCharacter"] is False
    return {"Authorization": "Bearer " + data["token"]}, data


async def test_create_and_list_open_offer(client):
    headers = await _married(client, "挂出者")
    offer = await _make_offer(client, headers, "open")
    assert offer["offerId"] and offer["visibility"] == "open"
    pool = (await client.get("/v1/family/child/offers/open")).json()["offers"]
    assert any(o["offerId"] == offer["offerId"] for o in pool)
    mine = (await client.get("/v1/family/child/offers/mine", headers=headers)).json()["offers"]
    assert any(o["offerId"] == offer["offerId"] for o in mine)


async def test_new_player_claims_open_offer_first_life(client):
    headers = await _married(client, "父亲甲")
    offer = await _make_offer(client, headers, "open")
    new_headers, _ = await _register(client, "新生甲001")
    r = await client.post(
        "/v1/incarnate",
        json={"player_name": "新生甲001", "device": "web", "locale": "zh", "birthOfferId": offer["offerId"]},
        headers=new_headers,
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["character"]["isFirstLife"] is True
    assert data["character"]["ageGy"] == 0.0
    assert data["soul"]["incarnationIndex"] == 1
    # offer 已 born，二次认领被拒
    other_headers, _ = await _register(client, "新生乙002")
    r2 = await client.post(
        "/v1/incarnate",
        json={"player_name": "新生乙002", "device": "web", "locale": "zh", "birthOfferId": offer["offerId"]},
        headers=other_headers,
    )
    assert r2.status_code == 409, r2.text


async def test_directed_code_lookup_and_claim(client):
    headers = await _married(client, "父亲乙")
    offer = await _make_offer(client, headers, "directed")
    code = offer.get("inviteCode")
    assert code
    preview = await client.get("/v1/family/child/offers/lookup", params={"code": code})
    assert preview.status_code == 200 and preview.json()["offerId"] == offer["offerId"]
    new_headers, _ = await _register(client, "新生丙003")
    r = await client.post(
        "/v1/incarnate",
        json={"player_name": "新生丙003", "device": "web", "locale": "zh", "birthOfferCode": code},
        headers=new_headers,
    )
    assert r.status_code == 201, r.text
    assert r.json()["soul"]["incarnationIndex"] == 1


async def test_living_character_cannot_claim(client):
    headers = await _married(client, "父亲丙")
    offer = await _make_offer(client, headers, "open")
    # 已婚者本身已有在世角色，直接认领应被拒
    r = await client.post(
        "/v1/incarnate",
        json={"player_name": "父亲丙", "device": "web", "locale": "zh", "birthOfferId": offer["offerId"]},
        headers=headers,
    )
    assert r.status_code == 409, r.text


async def test_expired_offer_cannot_be_claimed(client, session):
    from jiazu_api import models

    headers = await _married(client, "父亲丁")
    offer = await _make_offer(client, headers, "open")
    row = await session.get(models.BirthOffer, offer["offerId"])
    row.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    await session.commit()
    new_headers, _ = await _register(client, "新生丁004")
    r = await client.post(
        "/v1/incarnate",
        json={"player_name": "新生丁004", "device": "web", "locale": "zh", "birthOfferId": offer["offerId"]},
        headers=new_headers,
    )
    assert r.status_code == 409, r.text


async def test_dead_player_rebirth_via_offer_continues_incarnation(client, session):
    from conftest import incarnate
    from jiazu_api import models

    # 供孩子的一户
    offer_headers = await _married(client, "供子家")
    offer = await _make_offer(client, offer_headers, "open")
    # 一名已死的旧玩家（第一世已过）
    data0 = await incarnate(client, "旧魂戊", age=20)
    char_id = data0["character"]["characterId"]
    dead_headers = {"Authorization": "Bearer " + data0["token"]}
    char = await session.get(models.Character, char_id)
    soul = await session.get(models.Soul, char.soul_id)
    soul.incarnation_count = 1
    char.life_state = "dead"
    await session.commit()
    r = await client.post(
        "/v1/life/rebirth",
        json={"locale": "zh", "birthOfferId": offer["offerId"]},
        headers=dead_headers,
    )
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["mode"] == "world_claim"
    assert out["incarnation"] == 2
    assert out["character"]["isFirstLife"] is False


async def test_parent_sees_birth_rite_for_player_child(client):
    from conftest import incarnate as _inc

    a = await _inc(client, "父母庚", age=20)
    h = {"Authorization": "Bearer " + a["token"]}
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=h)
    offer = await _make_offer(client, h, "open")
    new_headers, _ = await _register(client, "宝宝辛006")
    r = await client.post(
        "/v1/incarnate",
        json={"player_name": "宝宝辛006", "device": "web", "locale": "zh", "birthOfferId": offer["offerId"]},
        headers=new_headers,
    )
    assert r.status_code == 201, r.text
    child_id = r.json()["character"]["characterId"]
    # 父母礼制目录应能看到这个「玩家宝宝」的洗三
    cat = (await client.get("/v1/rituals", headers=h)).json()
    found = [x for x in cat["rituals"] if x["key"] == "birth.wash3" and x["subject"]["characterId"] == child_id]
    assert found, cat


async def test_rebirth_lineage_skips_player_children(client, session):
    from conftest import incarnate as _inc
    from jiazu_api import family, models

    a = await _inc(client, "始祖己", age=20)
    h = {"Authorization": "Bearer " + a["token"]}
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=h)
    offer = await _make_offer(client, h, "open")
    new_headers, _ = await _register(client, "玩家子005")
    r = await client.post(
        "/v1/incarnate",
        json={"player_name": "玩家子005", "device": "web", "locale": "zh", "birthOfferId": offer["offerId"]},
        headers=new_headers,
    )
    assert r.status_code == 201, r.text
    child = await session.get(models.Character, r.json()["character"]["characterId"])
    assert child.is_npc is False

    last = await session.get(models.Character, a["character"]["characterId"])
    soul = await session.get(models.Soul, last.soul_id)
    player = await session.get(models.Player, a["playerId"])
    out = await family.rebirth_into_lineage(
        session, last=last, soul=soul, player=player, incarnation=2, game_seconds=1_700_000_000
    )
    # 唯一在世子女是玩家孩子：不能被当作香火继承者，也不得被强制婚配
    assert out is None
    await session.refresh(child)
    assert child.spouse_character_id is None
