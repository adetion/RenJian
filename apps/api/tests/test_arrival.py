"""新玩家入人间：上一纪元末年倒计时只读，不写共享世界。"""

from __future__ import annotations


async def test_arrival_is_public_and_does_not_change_world(client):
    before = (await client.get("/v1/world")).json()["gameSeconds"]
    r = await client.get("/v1/arrival")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["era"] == "上一纪元"
    assert d["stage"]
    assert 3 <= int(d["countdownSeconds"]) <= 60
    after = (await client.get("/v1/world")).json()["gameSeconds"]
    assert after >= before
