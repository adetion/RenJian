"""同世/同地、异地留言、异世禁信、黑名单。"""

from __future__ import annotations

from conftest import incarnate


async def _char_headers(client, name, *, age=20.0, location="li_feng", dynasty=None):
    if dynasty:
        r = await client.post("/v1/incarnate", json={"player_name": name, "device": "phone", "locale": "zh", "firstDynasty": dynasty})
        assert r.status_code == 201, r.text
        data = r.json()
    else:
        data = await incarnate(client, name, age=age, location_id=location)
    return {"Authorization": "Bearer " + data["token"]}, data["character"]["characterId"], data["character"]["name"]


async def test_cross_place_letter_is_immediate_and_direct_interaction_is_not(client):
    ha, ca, na = await _char_headers(client, "信甲", location="li_feng")
    hb, cb, nb = await _char_headers(client, "信乙", location="hao_jing")
    r = await client.post("/v1/letters", json={"to": nb, "body": "别来无恙？我在丰里。"}, headers=ha)
    assert r.status_code == 201, r.text
    out = r.json()
    assert out["delivery"] == "inbox"
    assert out["toCharacterId"] == cb
    inbox = (await client.get("/v1/letters", headers=hb)).json()
    assert any(x["letterId"] == out["letterId"] for x in inbox["letters"])
    assert inbox["unread"] >= 1
    # 异地直接互动仍被空间规则拒绝
    direct = await client.post("/v1/social/interact", json={"targetId": cb, "actionId": "greet", "locale": "zh"}, headers=ha)
    assert direct.status_code in (409, 404), direct.text


async def test_same_place_letter_allowed_with_nearby_hint(client):
    ha, ca, na = await _char_headers(client, "同城甲", location="li_feng")
    hb, cb, nb = await _char_headers(client, "同城乙", location="li_feng")
    r = await client.post("/v1/letters", json={"to_character_id": cb, "body": "就在附近，留书一封。"}, headers=ha)
    assert r.status_code == 201, r.text
    assert r.json()["sameLocation"] is True
    assert r.json()["delivery"] == "nearby"
    # 同地实时互动仍可用（礼法/年龄校验之外不受空间阻拦）
    direct = await client.post("/v1/social/interact", json={"targetId": cb, "actionId": "greet", "locale": "zh"}, headers=ha)
    assert direct.status_code == 200, direct.text


async def test_different_realm_cannot_exchange_letters(client):
    ha, ca, na = await _char_headers(client, "共世甲", location="li_feng")
    hb, cb, nb = await _char_headers(client, "唐人乙", dynasty="tang")
    r = await client.post("/v1/letters", json={"to_character_id": cb, "body": "异世通信不应成功。"}, headers=ha)
    assert r.status_code == 409, r.text


async def test_blocked_player_cannot_letter(client):
    ha, ca, na = await _char_headers(client, "屏蔽甲", location="li_feng")
    hb, cb, nb = await _char_headers(client, "屏蔽乙", location="li_feng")
    blk = await client.post("/v1/moderation/block", json={"characterId": cb, "block": True}, headers=ha)
    assert blk.status_code == 200, blk.text
    r = await client.post("/v1/letters", json={"to_character_id": cb, "body": "不该送达。"}, headers=ha)
    assert r.status_code == 403, r.text
