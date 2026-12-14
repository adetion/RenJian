"""P0.3 时泡与时间债测试。"""

from __future__ import annotations

from conftest import auth_headers


async def test_bubble_quota(client):
    headers = await auth_headers(client, "泡客")
    resp = await client.get("/v1/bubble/quota", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["quotaRealHoursPerDay"] == 6.0
    assert data["openBubble"] is False


async def test_bubble_start_end_and_debt(client):
    headers = await auth_headers(client, "入戏")
    resp = await client.post("/v1/bubble/start", json={"kind": "scene"}, headers=headers)
    assert resp.status_code == 200, resp.text
    bubble_id = resp.json()["bubbleId"]

    # 不能重复开泡
    resp = await client.post("/v1/bubble/start", json={"kind": "scene"}, headers=headers)
    assert resp.status_code == 409

    resp = await client.post("/v1/bubble/end", json={"bubbleId": bubble_id}, headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["bubbleId"] == bubble_id
    assert data["debtGameSeconds"] >= 0
    assert data["montage"]
    # 已结束再结束 → 409
    resp = await client.post("/v1/bubble/end", json={"bubbleId": bubble_id}, headers=headers)
    assert resp.status_code == 409


async def test_bubble_unknown_id(client):
    headers = await auth_headers(client, "无泡")
    resp = await client.post("/v1/bubble/end", json={"bubbleId": "bb_nope"}, headers=headers)
    assert resp.status_code == 404
