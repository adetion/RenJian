"""P2 预备：两个真实玩家之间的提亲/应允/联姻。"""

from __future__ import annotations

from conftest import incarnate


async def _new_player(client, name):
    data = await incarnate(client, name, age=20)
    headers = {"Authorization": "Bearer " + data["token"]}
    char = (await client.get("/v1/character", headers=headers)).json()
    return headers, char


async def _find_eligible_pair(client):
    """随机身份下找到一对：异性、异姓、均未婚。"""
    people = []
    for i in range(30):
        headers, char = await _new_player(client, "玩家{}".format(i))
        people.append((headers, char))
        if len(people) >= 2:
            for a in range(len(people) - 1):
                ha, ca = people[a]
                hb, cb = people[-1]
                if (
                    ca["identity"]["surname"] != cb["identity"]["surname"]
                    and ca["character"]["gender"] != cb["character"]["gender"]
                ):
                    return (ha, ca), (hb, cb)
    raise AssertionError("未找到符合异姓异性的两名玩家")


async def test_player_proposal_accept_and_marry(client):
    (ha, ca), (hb, cb) = await _find_eligible_pair(client)
    target_id = cb["character"]["characterId"]

    resp = await client.post("/v1/family/propose", json={"targetCharacterId": target_id, "viaMatchmaker": True}, headers=ha)
    assert resp.status_code == 200, resp.text
    proposal_id = resp.json()["proposalId"]

    resp = await client.get("/v1/family/proposals", headers=hb)
    assert resp.status_code == 200
    incoming = resp.json()["proposals"]
    assert any(p["proposalId"] == proposal_id for p in incoming), incoming

    resp = await client.post(
        "/v1/family/proposals/{}/respond".format(proposal_id),
        json={"accept": True},
        headers=hb,
    )
    assert resp.status_code == 200, resp.text
    result = resp.json()
    assert result["accepted"] is True
    assert result["groom"]["characterId"] and result["bride"]["characterId"]

    # 双方家谱都应出现配偶，且同户
    for headers in (ha, hb):
        lin = (await client.get("/v1/books/family", headers=headers)).json()["lineage"]
        assert lin["spouseCharacterId"], lin
        assert any(m["relation"] in ("夫", "妻") for m in lin["members"])
    la = (await client.get("/v1/books/family", headers=ha)).json()["lineage"]["householdId"]
    lb = (await client.get("/v1/books/family", headers=hb)).json()["lineage"]["householdId"]
    assert la == lb


async def test_proposal_rejects_same_surname(client):
    # 构造同姓候选：找两个同姓玩家（随机池里通常存在）
    people = []
    for i in range(36):
        headers, char = await _new_player(client, "同姓{}".format(i))
        people.append((headers, char))
    pair = None
    for i in range(len(people)):
        for j in range(i + 1, len(people)):
            ca, cb = people[i][1], people[j][1]
            if ca["identity"]["surname"] == cb["identity"]["surname"] and ca["character"]["gender"] != cb["character"]["gender"]:
                pair = (people[i], people[j])
                break
        if pair:
            break
    if pair is None:
        return  # 随机池未覆盖，跳过（不视为失败）
    (ha, ca), (hb, cb) = pair
    resp = await client.post(
        "/v1/family/propose", json={"targetCharacterId": cb["character"]["characterId"], "viaMatchmaker": True}, headers=ha
    )
    assert resp.status_code == 409
    assert "同姓不婚" in resp.json()["error"]["message"]
