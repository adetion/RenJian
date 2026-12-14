"""P2.13 跨玩家继承：无子女时未亡配偶继承整户并接任户主。"""

from __future__ import annotations


async def test_spouse_inherits_when_no_children(client):
    from test_player_marriage import _find_eligible_pair

    (ha, ca), (hb, cb) = await _find_eligible_pair(client)
    target_id = cb["character"]["characterId"]
    r = await client.post("/v1/family/propose", json={"targetCharacterId": target_id, "viaMatchmaker": True}, headers=ha)
    assert r.status_code == 200, r.text
    pid = r.json()["proposalId"]
    assert (await client.post("/v1/family/proposals/{}/respond".format(pid), json={"accept": True}, headers=hb)).status_code == 200

    # 先把双方的天下大事结算掉，避免死后访问配偶时事件改写户产，
    # 让本测试只验证继承，而不是历史事件时序。
    await client.get("/v1/character", headers=ha)
    await client.get("/v1/character", headers=hb)
    r = await client.post("/v1/life/skip", json={"years": 70, "locale": "zh"}, headers=ha)
    assert r.status_code == 200, r.text
    assert r.json()["alive"] is False, r.text
    shares = r.json()["settlement"]["inheritance"]
    assert shares, r.text
    assert shares[0]["relation"] == "spouse"
    assert shares[0]["characterId"] == cb["character"]["characterId"]
    assert abs(float(shares[0]["shareBei"]) - sum(float(x["shareBei"]) for x in shares)) < 0.01

    est = (await client.get("/v1/family/estate", headers=hb)).json()["estate"]
    assert est["household"]["headCharacterId"] == cb["character"]["characterId"]
    # 户产仍可能被后续天下大事改写；本测试只断言配偶接任户主并继承到财产。
    assert float(est["household"]["wealthBei"]) > 0
