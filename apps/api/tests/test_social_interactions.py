"""真实玩家之间的人际互动：有来有往、有喜怒、有痕迹。"""

from __future__ import annotations

from conftest import adult_headers, auth_headers


async def _pair(client):
    ha = await adult_headers(client, "甲友")
    hb = await adult_headers(client, "乙友")
    ca = (await client.get("/v1/life", headers=ha)).json()["character"]
    cb = (await client.get("/v1/life", headers=hb)).json()["character"]
    return ha, hb, ca, cb


async def test_real_player_interaction_and_feed(client):
    ha, hb, ca, cb = await _pair(client)
    opts = (await client.get(f"/v1/social/options?targetId={cb['characterId']}", headers=ha)).json()
    ids = {o["id"] for o in opts["options"]}
    assert "greet" in ids and "quarrel" in ids and "help" in ids
    r = await client.post(
        "/v1/social/interact",
        json={"targetId": cb["characterId"], "actionId": "greet", "text": "今日风大。", "locale": "zh"},
        headers=ha,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["changes"]["strength"] > 0
    rels = (await client.get("/v1/books/relations", headers=ha)).json()["relations"]
    assert any(x["toCharacterId"] == cb["characterId"] for x in rels)
    feed = (await client.get("/v1/social/feed", headers=hb)).json()
    assert any(ca["name"] in (x.get("body") or "") for x in feed["items"])
    assert feed["unread"] >= 1


async def test_npc_and_underage_cannot_be_targets(client):
    adult = await adult_headers(client, "真人")
    target = (await client.get("/v1/life", headers=adult)).json()["character"]
    # 找一个 NPC
    fam = (await client.get("/v1/books/family", headers=adult)).json()["lineage"]["members"]
    npc = next(m for m in fam if m["isNpc"])
    r = await client.post(
        "/v1/social/interact",
        json={"targetId": npc["characterId"], "actionId": "greet", "locale": "zh"},
        headers=adult,
    )
    assert r.status_code == 409
    # 幼童
    young = await auth_headers(client, "幼童")
    yid = (await client.get("/v1/life", headers=young)).json()["character"]["characterId"]
    r2 = await client.post(
        "/v1/social/interact",
        json={"targetId": target["characterId"], "actionId": "greet", "locale": "zh"},
        headers=young,
    )
    assert r2.status_code == 409


async def test_negative_action_has_consequence(client):
    ha, hb, ca, cb = await _pair(client)
    r = await client.post(
        "/v1/social/interact",
        json={"targetId": cb["characterId"], "actionId": "quarrel", "text": "你这话不对。", "locale": "zh"},
        headers=ha,
    )
    assert r.status_code == 200, r.text
    assert r.json()["changes"]["enmity"] > 0
    rel = next(x for x in (await client.get("/v1/books/relations", headers=ha)).json()["relations"] if x["toCharacterId"] == cb["characterId"])
    assert rel["enmity"] > 0


async def test_teen_neighbors_can_greet_but_not_full_social(client):
    from conftest import incarnate

    a = await incarnate(client, "少年甲", age=14.0)
    b = await incarnate(client, "少年乙", age=14.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    b_id = b["character"]["characterId"]
    enc = (await client.get("/v1/encounters", headers=ha)).json()
    assert enc["locked"] is False
    assert any(c.get("strangerId") == b_id for c in enc.get("encounters", [])), enc
    r = await client.post("/v1/social/interact", json={"targetId": b_id, "actionId": "greet", "text": "你好", "locale": "zh"}, headers=ha)
    assert r.status_code == 200, r.text
    r2 = await client.post("/v1/social/interact", json={"targetId": b_id, "actionId": "quarrel", "text": "吵", "locale": "zh"}, headers=ha)
    assert r2.status_code == 409
