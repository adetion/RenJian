"""年龄门槛：幼童不存在议婚/生育/过继/族会等操作。"""

from __future__ import annotations

from conftest import adult_headers, auth_headers


async def test_newborn_cannot_marry_or_bear_or_adopt(client):
    headers = await auth_headers(client, "幼童")
    for path, payload in [
        ("/v1/family/marry", {"locale": "zh"}),
        ("/v1/family/child", {"locale": "zh"}),
        ("/v1/family/adopt", {"locale": "zh"}),
        ("/v1/family/split", {"locale": "zh"}),
        ("/v1/family/meeting", {"topic": "族产", "locale": "zh"}),
    ]:
        r = await client.post(path, json=payload, headers=headers)
        assert r.status_code == 409, (path, r.status_code, r.text)
    cand = await client.get("/v1/family/marriage_candidates", headers=headers)
    assert cand.status_code == 409


async def test_underage_propose_rejected(client):
    young = {"Authorization": "Bearer " + (await client.post("/v1/incarnate", json={"player_name": "幼提亲", "device": "phone", "locale": "zh"})).json()["token"]}
    adult = await adult_headers(client, "成年对象")
    target = (await client.get("/v1/life", headers=adult)).json()["character"]["characterId"]
    r = await client.post("/v1/family/propose", json={"targetCharacterId": target, "locale": "zh", "viaMatchmaker": True}, headers=young)
    assert r.status_code == 409
    assert "年幼" in r.text


async def test_adult_can_marry_and_child(client):
    headers = await adult_headers(client, "成年", age=20)
    assert (await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)).status_code == 200
    r = await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text


async def test_marriage_age_boundary(client):
    # 15 岁可婚；14.9 岁不可婚
    h15 = await adult_headers(client, "十五", age=15.0)
    assert (await client.post("/v1/family/marry", json={"locale": "zh"}, headers=h15)).status_code == 200
    h14 = await adult_headers(client, "十四", age=14.9)
    assert (await client.post("/v1/family/marry", json={"locale": "zh"}, headers=h14)).status_code == 409


async def test_multiplayer_surfaces_only_real_players(client):
    headers = await adult_headers(client, "真实玩家")
    enc = (await client.get("/v1/encounters", headers=headers)).json()["encounters"]
    for card in enc:
        if card.get("kind") == "player":
            assert card.get("isRealPlayer") is True
        if card.get("kind") == "npc":
            assert card.get("isRealPlayer") is False
    # NPC 不能作为提亲对象（玩家交互不得由机器人扮演）
    cands = (await client.get("/v1/family/marriage_candidates", headers=headers)).json()["candidates"]
    if cands:
        r = await client.post(
            "/v1/family/propose",
            json={"targetCharacterId": cands[0]["candidateId"], "locale": "zh", "viaMatchmaker": True},
            headers=headers,
        )
        assert r.status_code == 409
