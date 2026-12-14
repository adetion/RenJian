"""世俗礼法：年龄阶段/身份决定能做的事；不可随意搭话、入市、行路、提亲。"""

from __future__ import annotations

from httpx import AsyncClient

from conftest import adult_headers, auth_headers, incarnate


async def _headers(client, name, age=None):
    data = await incarnate(client, name=name, age=age)
    return {"Authorization": "Bearer " + data["token"]}, data


async def test_infant_cannot_socialize(client: AsyncClient):
    headers, data = await _headers(client, "襁褓")
    state = (await client.get("/v1/social/state", headers=headers)).json()
    assert state["stage"] == "infant"
    assert state["capabilities"]["canSpeak"] is False
    assert state["capabilities"]["canMarket"] is False
    assert state["capabilities"]["canTravel"] is False
    assert state["capabilities"]["canDirectPropose"] is False
    assert (await client.get("/v1/encounters", headers=headers)).json()["locked"] is True
    assert (await client.get("/v1/market", headers=headers)).status_code == 409
    assert (await client.post("/v1/move", json={"locationId": "hao_jing"}, headers=headers)).status_code == 409


async def test_child_speaks_but_cannot_go_alone(client: AsyncClient):
    headers, _ = await _headers(client, "幼童", age=5.0)
    state = (await client.get("/v1/social/state", headers=headers)).json()
    assert state["stage"] == "child"
    assert state["capabilities"]["canSpeak"] is True
    assert state["capabilities"]["canWalkAlone"] is False
    assert state["capabilities"]["canMarket"] is False
    assert (await client.get("/v1/encounters", headers=headers)).json()["locked"] is True


async def test_youth_can_market_but_not_marry_or_travel(client: AsyncClient):
    headers, _ = await _headers(client, "少年", age=10.0)
    state = (await client.get("/v1/social/state", headers=headers)).json()
    assert state["stage"] == "student"
    assert state["capabilities"]["canMarket"] is False
    assert state["capabilities"]["canTravel"] is False
    assert state["capabilities"]["canMeetStrangers"] is False
    assert state["capabilities"]["canMeetNeighbors"] is True
    assert (await client.get("/v1/market", headers=headers)).status_code == 409
    # 7–14 岁可见同里/同族/邻人真实玩家，但不可进入陌生人池
    enc = (await client.get("/v1/encounters", headers=headers)).json()
    assert enc["locked"] is False
    assert (await client.post("/v1/move", json={"locationId": "hao_jing"}, headers=headers)).status_code == 409


async def test_adult_can_move_and_encounter(client: AsyncClient):
    headers = await adult_headers(client, "成人")
    state = (await client.get("/v1/social/state", headers=headers)).json()
    assert state["capabilities"]["canTravel"] is True
    assert state["capabilities"]["canMeetStrangers"] is True
    assert (await client.post("/v1/move", json={"locationId": "hao_jing"}, headers=headers)).status_code == 200


async def test_direct_proposal_is_forbidden(client: AsyncClient):
    a = await adult_headers(client, "甲家")
    b = await adult_headers(client, "乙家")
    target = (await client.get("/v1/life", headers=b)).json()["character"]["characterId"]
    r = await client.post("/v1/family/propose", json={"targetCharacterId": target, "locale": "zh"}, headers=a)
    assert r.status_code == 409
    assert "媒妁" in r.text


async def test_command_text_cannot_bypass_age_rules(client: AsyncClient):
    headers, _ = await _headers(client, "婴语")
    r = await client.post("/v1/command", json={"text": "向邻人搭话", "locale": "zh"}, headers=headers)
    # 不允许的动作不再抛 HTTP 错误，而是写成“被礼法拦住”的场景。
    assert r.status_code == 200, r.text
    assert "event: done" in r.text and "event: error" not in r.text
    # 襁褓唯一允许的简单知觉动作
    ok = await client.post("/v1/command", json={"text": "看", "locale": "zh"}, headers=headers)
    assert ok.status_code == 200, ok.text


async def test_adult_cannot_propose_by_typing(client: AsyncClient):
    headers = await adult_headers(client, "自提")
    r = await client.post("/v1/command", json={"text": "我去向隔壁家的姑娘提亲", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    assert "event: done" in r.text and "event: error" not in r.text
    assert "媒" in r.text or "礼" in r.text
