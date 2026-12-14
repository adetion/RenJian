"""怀孕/生育：怀孕即可生产；生产后自动过去三十日。"""

from __future__ import annotations

from conftest import incarnate


async def test_npc_spouse_pregnancy_and_automatic_time_skip(client):
    d = await incarnate(client, "求子甲", age=20.0, gender="male")
    h = {"Authorization": "Bearer " + d["token"]}
    m = await client.post("/v1/family/marry", json={"locale": "zh"}, headers=h)
    assert m.status_code == 200, m.text
    r = await client.post("/v1/family/try_child", json={"locale": "zh"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["needsConsent"] is False, r.text
    state = (await client.get("/v1/family/pregnancy", headers=h)).json()
    assert state["active"] is True, state
    assert state["pregnancy"]["state"] == "pregnant", state
    birth = await client.post("/v1/family/birth", json={"locale": "zh"}, headers=h)
    assert birth.status_code == 200, birth.text
    out = birth.json()
    assert out["child"]["characterId"], out
    assert out["timeSkipDays"] == 30, out
    after = (await client.get("/v1/family/pregnancy", headers=h)).json()
    assert after["active"] is False, after


async def test_player_spouse_must_consent_to_pregnancy(client):
    from test_player_marriage import _find_eligible_pair

    (ha, ca), (hb, cb) = await _find_eligible_pair(client)
    pid = (await client.post("/v1/family/propose", json={"targetCharacterId": cb["character"]["characterId"], "viaMatchmaker": True}, headers=ha)).json()["proposalId"]
    assert (await client.post(f"/v1/family/proposals/{pid}/respond", json={"accept": True}, headers=hb)).status_code == 200
    r = await client.post("/v1/family/try_child", json={"locale": "zh"}, headers=ha)
    assert r.status_code == 200, r.text
    assert r.json()["needsConsent"] is True, r.text
    preg_id = r.json()["pregnancy"]["pregnancyId"]
    # 发起方不能自己生产，必须先得到配偶应允
    bad = await client.post("/v1/family/birth", json={"locale": "zh"}, headers=ha)
    assert bad.status_code == 409, bad.text
    ans = await client.post(f"/v1/family/pregnancy/respond?pregnancy_id={preg_id}", json={"accept": True, "pregnancyId": preg_id}, headers=hb)
    assert ans.status_code == 200, ans.text
    assert ans.json()["pregnancy"]["state"] == "pregnant", ans.text
    birth = await client.post("/v1/family/birth", json={"locale": "zh"}, headers=hb)
    assert birth.status_code == 200, birth.text
    assert birth.json()["timeSkipDays"] == 30
