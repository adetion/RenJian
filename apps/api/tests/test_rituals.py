"""婚育成长礼制：可开始、按序、完成/降级、同户子代。"""

from __future__ import annotations

from conftest import incarnate


async def test_catalog_exposes_dynasty_ritual_context(client):
    data = await incarnate(client, "礼制甲", age=21.0, gender="male")
    h = {"Authorization": "Bearer " + data["token"]}
    cat = (await client.get("/v1/rituals", headers=h)).json()
    era = cat.get("era") or {}
    assert "moduleId" in era, cat
    if era.get("known"):
        assert era.get("rites"), era
        assert era.get("festivals"), era


async def test_adult_can_hold_own_growth_rite(client):
    data = await incarnate(client, "冠礼甲", age=21.0, gender="male")
    h = {"Authorization": "Bearer " + data["token"]}
    cat = (await client.get("/v1/rituals", headers=h)).json()
    keys = {r["key"] for r in cat["rituals"]}
    assert "growth.guanli" in keys, keys
    start = (await client.post("/v1/rituals/start", json={"key": "growth.guanli"}, headers=h)).json()
    inst = start["ritual"]
    assert inst["state"] == "in_progress"
    # 跳步被拒绝
    bad = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "zi"}, headers=h)
    assert bad.status_code == 409, bad.text
    for sid in ("cap1", "cap2", "zi"):
        r = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": sid}, headers=h)
        assert r.status_code == 200, r.text
    out = r.json()
    assert out["ritual"]["state"] in ("completed", "degraded")
    assert out["ritual"]["stepsCompleted"] == ["cap1", "cap2", "zi"]


async def test_child_birth_rite_is_hosted_by_parent(client):
    h = await incarnate(client, "洗三父", age=20.0, gender="male")
    headers = {"Authorization": "Bearer " + h["token"]}
    m = await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    assert m.status_code == 200, m.text
    c = await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    assert c.status_code == 200, c.text
    child_id = c.json()["child"]["characterId"]
    cat = (await client.get("/v1/rituals", headers=headers)).json()
    found = [r for r in cat["rituals"] if r["key"] == "birth.wash3" and r["subject"]["characterId"] == child_id]
    assert found, cat
    start = await client.post("/v1/rituals/start", json={"key": "birth.wash3", "subjectId": child_id}, headers=headers)
    assert start.status_code == 200, start.text
    inst = start.json()["ritual"]
    assert inst["state"] == "in_progress", inst
    r1 = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "add_coins"}, headers=headers)
    assert r1.status_code == 200, r1.text
    # 母亲/稳婆为 NPC 代行：主持添盆后，洗三自动完成
    assert r1.json()["ritual"]["state"] in ("completed", "degraded"), r1.text
    # 已完成的礼不在目录里再出现
    cat2 = (await client.get("/v1/rituals", headers=headers)).json()
    assert not [r for r in cat2["rituals"] if r["key"] == "birth.wash3" and r["subject"]["characterId"] == child_id]


async def test_player_spouse_workflow_for_wedding(client):
    from test_player_marriage import _find_eligible_pair

    (ha, ca), (hb, cb) = await _find_eligible_pair(client)
    target_id = cb["character"]["characterId"]
    resp = await client.post("/v1/family/propose", json={"targetCharacterId": target_id, "viaMatchmaker": True}, headers=ha)
    assert resp.status_code == 200, resp.text
    pid = resp.json()["proposalId"]
    accept = await client.post(f"/v1/family/proposals/{pid}/respond", json={"accept": True}, headers=hb)
    assert accept.status_code == 200, accept.text
    # 新郎开始成婚礼，配偶玩家被邀请，流程停在 preparing
    start = await client.post("/v1/rituals/start", json={"key": "marriage.wedding"}, headers=ha)
    assert start.status_code == 200, start.text
    inst = start.json()["ritual"]
    assert inst["state"] == "preparing", inst
    assert inst["waitingFor"], inst
    # 新娘在自己的礼仪面板看到邀请并应允
    incoming = (await client.get("/v1/rituals", headers=hb)).json().get("incoming") or []
    row = next((x for x in incoming if x["ritualId"] == inst["ritualId"]), None)
    assert row and row["needsAnswer"], incoming
    ans = await client.post(f"/v1/rituals/{inst['ritualId']}/respond", json={"accept": True}, headers=hb)
    assert ans.status_code == 200, ans.text
    # 新郎先拜天地，二拜高堂由 NPC 代行，随后轮到新娘合卺
    s1 = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "bow_heaven"}, headers=ha)
    assert s1.status_code == 200, s1.text
    assert s1.json()["ritual"]["nextStep"]["actor"] == "spouse", s1.text
    # 新郎不能替新娘做合卺
    bad = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "hejin"}, headers=ha)
    assert bad.status_code == 409, bad.text
    s2 = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "hejin"}, headers=hb)
    assert s2.status_code == 200, s2.text
    s3 = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "miao"}, headers=ha)
    assert s3.status_code == 200, s3.text
    assert s3.json()["ritual"]["state"] in ("completed", "degraded")


async def test_six_rites_workflow_binds_marriage(client):
    from test_player_marriage import _find_eligible_pair

    (ha, ca), (hb, cb) = await _find_eligible_pair(client)
    target_id = cb["character"]["characterId"]
    start = await client.post("/v1/rituals/start", json={"key": "marriage.six_rites", "partnerId": target_id}, headers=ha)
    assert start.status_code == 200, start.text
    inst = start.json()["ritual"]
    assert inst["state"] == "preparing", inst
    # 另一方不请自来地替对方行问名，必须被拒
    bad = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "nacai"}, headers=ha)
    assert bad.status_code == 409, bad.text
    incoming = (await client.get("/v1/rituals", headers=hb)).json().get("incoming") or []
    assert any(x["ritualId"] == inst["ritualId"] for x in incoming), incoming
    ans = await client.post(f"/v1/rituals/{inst['ritualId']}/respond", json={"accept": True}, headers=hb)
    assert ans.status_code == 200, ans.text
    # 纳采 → 对方问名
    s = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "nacai"}, headers=ha)
    assert s.status_code == 200, s.text
    assert s.json()["ritual"]["nextStep"]["actor"] == "spouse", s.text
    s = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "wenming"}, headers=hb)
    assert s.status_code == 200, s.text
    # 男家纳吉、纳征
    for sid in ("naji", "nazheng"):
        s = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": sid}, headers=ha)
        assert s.status_code == 200, s.text
    # 女家请期，男家亲迎
    s = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "qingqi"}, headers=hb)
    assert s.status_code == 200, s.text
    s = await client.post(f"/v1/rituals/{inst['ritualId']}/step", json={"stepId": "qinying"}, headers=ha)
    assert s.status_code == 200, s.text
    assert s.json()["ritual"]["state"] in ("completed", "degraded"), s.text
    lin_a = (await client.get("/v1/books/family", headers=ha)).json()["lineage"]
    lin_b = (await client.get("/v1/books/family", headers=hb)).json()["lineage"]
    assert lin_a["spouseCharacterId"] == cb["character"]["characterId"]
    assert lin_b["spouseCharacterId"] == ca["character"]["characterId"]
