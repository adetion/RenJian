"""世相：农桑、职业、名望、金融、政体军事等系统。"""

from __future__ import annotations

from conftest import adult_headers


async def test_society_snapshot_has_all_systems(client):
    headers = await adult_headers(client, "世相")
    data = (await client.get("/v1/society", headers=headers)).json()
    for key in ("classLabel", "occupationLabel", "reputation", "agriculture", "festival", "geography", "commerce", "finance", "polity", "customs"):
        assert key in data, key
    assert data["agriculture"]["landMu"] > 0
    assert data["finance"]["credit"] > 0


async def test_occupation_can_be_chosen_by_class_and_age(client):
    headers = await adult_headers(client, "择业")
    before = (await client.get("/v1/society", headers=headers)).json()
    allowed = before["allowedOccupations"]
    target = next(o for o in allowed if o["id"] != before["occupation"])
    r = await client.post("/v1/society/occupation", json={"occupationId": target["id"], "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["occupation"] == target["id"]


async def test_finance_borrow_and_repay(client):
    headers = await adult_headers(client, "借贷")
    before = (await client.get("/v1/society", headers=headers)).json()
    r = await client.post("/v1/society/finance", json={"action": "borrow", "amount": 5, "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["finance"]["debtBei"] >= 5
    r2 = await client.post("/v1/society/finance", json={"action": "repay", "amount": 5, "locale": "zh"}, headers=headers)
    assert r2.status_code == 200, r2.text
    assert r2.json()["finance"]["debtBei"] < r.json()["finance"]["debtBei"]


async def test_farm_action_produces_grain(client):
    headers = await adult_headers(client, "农事")
    before = (await client.get("/v1/society", headers=headers)).json()["agriculture"]["grainDou"]
    r = await client.post("/v1/command", json={"text": "下田", "actionId": "farm", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    after = (await client.get("/v1/society", headers=headers)).json()["agriculture"]["grainDou"]
    # 冬季/同日重复可能不增；至少接口不崩，且正常月份会增加
    assert after >= before


async def test_military_service_and_leave(client):
    headers = await adult_headers(client, "军役", age=20.0, gender="male")
    r = await client.post("/v1/society/military", json={"action": "join", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["polity"]["military"] == "服役"
    r2 = await client.post("/v1/society/military", json={"action": "leave", "locale": "zh"}, headers=headers)
    assert r2.status_code == 200, r2.text
    assert r2.json()["polity"]["military"] == "归田"


async def test_finance_loan_has_rate_and_due(client):
    # 独立验证贷款的月息与到期字段。
    headers = await adult_headers(client, "钱息")
    before = (await client.get("/v1/society", headers=headers)).json()
    limit = float(before["finance"]["loanLimitBei"])
    assert limit >= 1
    r = await client.post("/v1/society/finance", json={"action": "borrow", "amount": 1, "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    fin = r.json()["finance"]
    assert fin["debtBei"] >= 1
    assert fin["loan"]["active"] is True
    assert 0.015 <= fin["loan"]["rateMonthly"] <= 0.045
    assert fin["loan"]["dueInDays"] >= 0


async def test_fiscal_assessment_and_corvee(client):
    headers = await adult_headers(client, "赋役")
    data = (await client.get("/v1/society", headers=headers)).json()
    assert data["fiscal"]["known"] is True
    assert data["fiscal"]["due"] >= 0
    if not data["fiscal"]["paid"]:
        r = await client.post("/v1/fiscal/corvee", json={"locale": "zh"}, headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["paid"] is True


async def test_law_system_and_mediation(client):
    headers = await adult_headers(client, "诉讼")
    data = (await client.get("/v1/society", headers=headers)).json()
    assert data["law"]["known"] is True
    assert data["law"]["court"] and data["law"]["code"]
    r = await client.post("/v1/law/case", json={"kind": "debt", "strategy": "mediate", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["result"]["outcome"] == "mediated"
    assert body["case"]["id"] == "debt"


async def test_exam_route_and_attempt(client):
    headers = await adult_headers(client, "应举", age=20.0, gender="male")
    data = (await client.get("/v1/society", headers=headers)).json()
    assert data["exam"]["known"] is True
    assert data["exam"]["degrees"]
    if data["exam"]["can"]:
        r = await client.post("/v1/exam/attempt", json={"locale": "zh"}, headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["outcome"] in ("pass", "fail")


async def test_military_stipend_and_patrol(client):
    headers = await adult_headers(client, "边军", age=20.0, gender="male")
    join = await client.post("/v1/society/military", json={"action": "join", "locale": "zh"}, headers=headers)
    assert join.status_code == 200, join.text
    data = (await client.get("/v1/military", headers=headers)).json()
    if data["canCollect"]:
        r = await client.post("/v1/military/pay", json={"locale": "zh"}, headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["serving"] is True
    p = await client.post("/v1/military/patrol", json={"locale": "zh"}, headers=headers)
    assert p.status_code == 200, p.text
    assert p.json()["state"]["merit"] >= 1


async def test_ritual_system_and_perform(client):
    headers = await adult_headers(client, "行礼")
    data = (await client.get("/v1/ritual", headers=headers)).json()
    assert data["known"] is True
    assert data["system"]["rites"] and data["system"]["festivals"]
    if data["can"]:
        r = await client.post("/v1/ritual/perform", json={"locale": "zh"}, headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["state"]["performed"] is True


async def test_school_study_and_exam_bonus(client):
    headers = await adult_headers(client, "读书", age=20.0, gender="male")
    data = (await client.get("/v1/school", headers=headers)).json()
    assert data["known"] is True
    assert data["system"]["curriculum"]
    if data["can"]:
        r = await client.post("/v1/school/study", json={"locale": "zh"}, headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["state"]["points"] >= 1


async def test_banquet_custom_and_hold(client):
    headers = await adult_headers(client, "设宴")
    data = (await client.get("/v1/banquet", headers=headers)).json()
    assert data["known"] is True
    assert data["system"]["customs"]
    if data["can"]:
        r = await client.post("/v1/banquet/hold", json={"locale": "zh"}, headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["state"]["can"] is False


async def test_censor_system_requires_office(client):
    headers = await adult_headers(client, "台谏")
    data = (await client.get("/v1/censor", headers=headers)).json()
    assert data["known"] is True
    assert data["system"]["office"]
    r = await client.post("/v1/censor/remonstrate", json={"kind": "corruption", "locale": "zh"}, headers=headers)
    # 无官身时应被拒绝；有官身时返回 accepted/backfire
    assert r.status_code in (200, 409)
    if r.status_code == 200:
        assert r.json()["outcome"] in ("accepted", "backfire")


async def test_frontier_system_and_non_frontier(client):
    headers = await adult_headers(client, "边关")
    data = (await client.get("/v1/frontier", headers=headers)).json()
    assert data["known"] is True
    assert data["region"]["terrain"]
    r = await client.post("/v1/frontier/patrol", json={"locale": "zh"}, headers=headers)
    if data["canPatrol"]:
        assert r.status_code == 200, r.text
    else:
        assert r.status_code in (409,), r.text


async def test_disaster_state_and_relief_guard(client):
    headers = await adult_headers(client, "荒政")
    data = (await client.get("/v1/disaster", headers=headers)).json()
    assert data["known"] is True
    assert data["severity"] in ("light", "moderate", "heavy")
    r = await client.post("/v1/disaster/relief", json={"locale": "zh"}, headers=headers)
    if data["canRelief"]:
        assert r.status_code in (200, 409)
    else:
        assert r.status_code == 409


async def test_caravan_state_and_send_rules(client):
    headers = await adult_headers(client, "商队")
    data = (await client.get("/v1/caravan", headers=headers)).json()
    assert data["known"] is True
    assert data["routes"]
    if data["canSend"]:
        r = await client.post("/v1/caravan/send", json={"target": data["routes"][0]["regionId"], "amount": 3, "locale": "zh"}, headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["state"]["pending"]
    r2 = await client.post("/v1/caravan/collect", json={"locale": "zh"}, headers=headers)
    assert r2.status_code == 409


async def test_festival_links_banquet_and_ritual(client):
    headers = await adult_headers(client, "节庆")
    b = (await client.get("/v1/banquet", headers=headers)).json()
    r = (await client.get("/v1/ritual", headers=headers)).json()
    assert "festivalLabel" in b and "festivalLabel" in r


async def test_shipping_system_non_water(client):
    headers = await adult_headers(client, "水运")
    data = (await client.get("/v1/shipping", headers=headers)).json()
    assert data["known"] is True
    assert data["system"]["vessels"]
    r = await client.post("/v1/shipping/collect", json={"locale": "zh"}, headers=headers)
    assert r.status_code == 409


async def test_achievements_state_and_claim_guard(client):
    headers = await adult_headers(client, "称号")
    data = (await client.get("/v1/achievements", headers=headers)).json()
    assert data["total"] == 10
    assert data["achievements"]
    r = await client.post("/v1/achievements/claim", json={"id": "no_such", "locale": "zh"}, headers=headers)
    assert r.status_code == 409


async def test_battle_system_and_non_frontier(client):
    headers = await adult_headers(client, "战事")
    data = (await client.get("/v1/battle", headers=headers)).json()
    assert data["known"] is True
    assert data["system"]["enemies"]
    r = await client.post("/v1/battle/join", json={"locale": "zh"}, headers=headers)
    if data["canFight"]:
        assert r.status_code == 200, r.text
        assert "won" in r.json()
    else:
        assert r.status_code == 409


async def test_festival_activity_and_join_guard(client):
    headers = await adult_headers(client, "赴节")
    data = (await client.get("/v1/festival", headers=headers)).json()
    assert "canJoin" in data
    r = await client.post("/v1/festival/join", json={"locale": "zh"}, headers=headers)
    if data["canJoin"]:
        assert r.status_code == 200, r.text
        assert r.json()["state"]["joined"] is True
    else:
        assert r.status_code == 409


async def test_society_calendar_has_next_festivals(client):
    headers = await adult_headers(client, "岁时")
    data = (await client.get("/v1/society", headers=headers)).json()
    assert data["calendar"]["next"]
    assert len(data["calendar"]["next"]) == 3
    assert data["calendar"]["next"][0]["daysUntil"] >= 0


async def test_public_event_state_or_absent(client):
    headers = await adult_headers(client, "公共")
    data = (await client.get("/v1/world/public-event", headers=headers)).json()
    assert "active" in data
    if data["active"]:
        assert data["target"] > 0 and data["label"]
        r = await client.post("/v1/world/public-event/contribute", json={"locale": "zh"}, headers=headers)
        assert r.status_code in (200, 409)


async def test_clan_estate_contribute_and_relief(client):
    headers = await adult_headers(client, "义庄")
    data = (await client.get("/v1/clan", headers=headers)).json()
    assert data["active"] is True
    r = await client.post("/v1/clan/contribute", json={"amount": 1}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["fundBei"] >= 1
    d = await client.post("/v1/clan/relief", json={"locale": "zh"}, headers=headers)
    assert d.status_code in (200, 409)


async def test_clan_land_and_scholarship(client):
    headers = await adult_headers(client, "族产")
    cur = (await client.get("/v1/clan", headers=headers)).json()
    # 先确保公账有钱
    contrib = await client.post("/v1/clan/contribute", json={"amount": 9}, headers=headers)
    assert contrib.status_code == 200, contrib.text
    land = await client.post("/v1/clan/buy-land", json={"mu": 1}, headers=headers)
    assert land.status_code == 200, land.text
    assert land.json()["landMu"] >= 1
    sch = await client.post("/v1/clan/scholarship", json={"locale": "zh"}, headers=headers)
    assert sch.status_code in (200, 409)


async def test_life_story_overview(client):
    headers = await adult_headers(client, "生平")
    data = (await client.get("/v1/life/story", headers=headers)).json()
    assert "chapters" in data and len(data["chapters"]) == 4
    assert "turningPoints" in data
    assert "unresolved" in data


async def test_life_story_has_mainline_after_sync(client):
    headers = await adult_headers(client, "主线")
    data = (await client.get("/v1/life/story", headers=headers)).json()
    assert "mainline" in data
    assert data["mainline"].get("stage")
    assert 1 <= data["mainline"].get("conflict", 0) <= 5


def test_story_stage_consequence_matrix():
    from jiazu_api import story_engine
    class E:
        type = "battle.join"
        payload = {"won": False}
    c1 = story_engine._consequence_for(E(), 1)
    c2 = story_engine._consequence_for(E(), 2)
    assert c1["code"].startswith("story.obstacle.")
    assert c2["code"].startswith("story.reversal.")
    assert c1["effects"] != c2["effects"]


async def test_world_great_event(client):
    headers = await adult_headers(client, "天下大事")
    d = (await client.get("/v1/world/great-event", headers=headers)).json()
    assert "active" in d
    if d.get("active"):
        assert d.get("target", 0) > 0
        r = await client.post("/v1/world/great-event/contribute", json={"locale": "zh"}, headers=headers)
        assert r.status_code in (200, 409)


async def test_family_lifecycle_api(client):
    headers = await adult_headers(client, "家庭")
    d = (await client.get("/v1/family/lifecycle", headers=headers)).json()
    assert "spouse" in d and "children" in d
    assert "pregnancy" in d
    assert d["household"]["memberCount"] >= 1


async def test_clan_relief_application_and_support(client):
    headers = await adult_headers(client, "族规")
    await client.get("/v1/clan", headers=headers)
    await client.post("/v1/clan/contribute", json={"amount": 5}, headers=headers)
    app = await client.post("/v1/clan/apply", json={"reason": "急难", "amount": 2}, headers=headers)
    assert app.status_code == 200, app.text
    apps = app.json()["applications"]
    assert apps and apps[0]["supporters"] >= 0
    sup = await client.post("/v1/clan/support", json={"applicationId": apps[0]["id"]}, headers=headers)
    assert sup.status_code == 200, sup.text


async def test_family_lifecycle_has_adoption_flag(client):
    headers = await adult_headers(client, "立嗣")
    d = (await client.get("/v1/family/lifecycle", headers=headers)).json()
    assert "canAdopt" in d


async def test_world_great_event_has_phase(client):
    headers = await adult_headers(client, "大事阶段")
    d = (await client.get("/v1/world/great-event", headers=headers)).json()
    assert "phase" in d and "progress" in d
    if d.get("active"):
        assert d["phaseId"] in ("omen", "outbreak", "response")


async def test_world_line_switch(client):
    headers = await adult_headers(client, "分线")
    r = await client.post("/v1/world/line", json={"line": 2}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["line"] == 2
    m = (await client.get("/v1/world/map", headers=headers)).json()
    assert m["line"] == 2 and m["maxLines"] == 3


async def test_world_announcements_endpoint(client):
    headers = await adult_headers(client, "公告")
    d = (await client.get("/v1/world/announcements?limit=5", headers=headers)).json()
    assert "announcements" in d


async def test_world_great_event_concurrent_slots(client):
    headers = await adult_headers(client, "并发大事")
    d = (await client.get("/v1/world/great-event", headers=headers)).json()
    assert len(d.get("events", [])) >= 1
    if d.get("active"):
        assert d["events"][0]["active"] is True


async def test_cluster_status_endpoint(client):
    d = (await client.get("/v1/world/cluster")).json()
    assert d["crossServer"] is False
    assert d["lineMax"] == 3
    assert "mergeEnabled" in d


async def test_command_meta_has_story(client):
    headers = await adult_headers(client, "主线提示")
    async with client.stream("POST", "/v1/command", json={"text": "看"}, headers=headers) as r:
        assert r.status_code == 200
        text = "".join([chunk async for chunk in r.aiter_text()])
    assert "done" in text
    assert "story" in text


async def test_announcement_push_does_not_break(client):
    from jiazu_api import announcements
    from jiazu_api.db import get_session_factory
    headers = await adult_headers(client, "公告推送")
    # 只验证公告写入路径可调用（无 Redis 时退回进程内广播）
    assert callable(announcements.announce)


async def test_world_map_has_public_event(client):
    headers = await adult_headers(client, "地图事件")
    d = (await client.get("/v1/world/map", headers=headers)).json()
    assert "publicEvent" in d


async def test_family_marriage_candidates_api(client):
    headers = await adult_headers(client, "议婚候选")
    d = (await client.get("/v1/family/marriage_candidates", headers=headers)).json()
    assert "candidates" in d
    assert isinstance(d["candidates"], list)


async def test_family_lifecycle_has_heir_field(client):
    headers = await adult_headers(client, "承嗣")
    d = (await client.get("/v1/family/lifecycle", headers=headers)).json()
    assert "heirId" in d
    assert all("isHeir" in c for c in d["children"])


async def test_family_lifecycle_children_teach_flags(client):
    headers = await adult_headers(client, "教子")
    d = (await client.get("/v1/family/lifecycle", headers=headers)).json()
    for c in d["children"]:
        assert "canTeach" in c and "education" in c


async def test_family_lifecycle_has_coming_of_age_flags(client):
    headers = await adult_headers(client, "成年礼")
    d = (await client.get("/v1/family/lifecycle", headers=headers)).json()
    for c in d["children"]:
        assert "isAdult" in c and "canComingOfAge" in c


async def test_clan_rules_update(client):
    headers = await adult_headers(client, "族规修订")
    r = await client.post("/v1/clan/rules", json={"relief": "孤寡与急难可支"}, headers=headers)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["rules"]["relief"] == "孤寡与急难可支"


async def test_clan_ledger_after_contribution(client):
    headers = await adult_headers(client, "义庄账本")
    await client.get("/v1/clan", headers=headers)
    await client.post("/v1/clan/contribute", json={"amount": 2}, headers=headers)
    d = (await client.get("/v1/clan", headers=headers)).json()
    assert d.get("ledger")
    assert any("捐输" in (x.get("text") or "") for x in d["ledger"])


async def test_family_lifecycle_has_child_marriage_flags(client):
    headers = await adult_headers(client, "子女议婚")
    d = (await client.get("/v1/family/lifecycle", headers=headers)).json()
    for c in d["children"]:
        assert "canArrangeMarriage" in c


async def test_public_event_has_contributors_field(client):
    headers = await adult_headers(client, "地方出力")
    d = (await client.get("/v1/world/public-event", headers=headers)).json() if False else None
    m = (await client.get("/v1/world/map", headers=headers)).json()
    pe = (m.get("publicEvent") or {})
    if pe.get("active"):
        assert "contributors" in pe


async def test_family_lifecycle_has_independence_flag(client):
    headers = await adult_headers(client, "子女分家")
    d = (await client.get("/v1/family/lifecycle", headers=headers)).json()
    for c in d["children"]:
        assert "canIndependence" in c


async def test_life_story_mainline_has_epilogue_field(client):
    headers = await adult_headers(client, "主线余波")
    d = (await client.get("/v1/life/story", headers=headers)).json()
    assert "epilogue" in (d.get("mainline") or {})


async def test_world_great_event_history_field(client):
    headers = await adult_headers(client, "往期大事")
    d = (await client.get("/v1/world/great-event", headers=headers)).json()
    assert "history" in d and isinstance(d["history"], list)


async def test_world_event_grain_contribute(client):
    headers = await adult_headers(client, "出粮")
    d = (await client.get("/v1/world/great-event", headers=headers)).json()
    if d.get("active") and d.get("events"):
        r = await client.post("/v1/world/great-event/contribute", json={"kind": "grain"}, headers=headers)
        assert r.status_code in (200, 409)


async def test_world_event_grain_updates_fund(client):
    headers = await adult_headers(client, "出粮入账")
    d = (await client.get("/v1/world/great-event", headers=headers)).json()
    events = [e for e in d.get("events", []) if e.get("active")]
    if not events:
        return
    before = float(events[0].get("fund") or 0)
    r = await client.post("/v1/world/great-event/contribute", json={"kind": "grain", "eventId": events[0]["id"]}, headers=headers)
    assert r.status_code == 200, r.text
    after = (await client.get("/v1/world/great-event", headers=headers)).json()
    row = next(e for e in after["events"] if e["id"] == events[0]["id"])
    assert float(row["fund"]) > before, (before, row)


async def test_public_event_contribution_persists(client):
    headers = await adult_headers(client, "地方入账")
    d = (await client.get("/v1/world/map", headers=headers)).json()
    pe = d.get("publicEvent") or {}
    if not pe.get("active"):
        return
    before = float(pe.get("fund") or 0)
    r = await client.post("/v1/world/public-event/contribute", json={"locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    after = (await client.get("/v1/world/map", headers=headers)).json().get("publicEvent") or {}
    assert float(after.get("fund") or 0) > before, (before, after)


async def test_local_public_event_grain_contribution(client):
    headers = await adult_headers(client, "地方出粮")
    d = (await client.get("/v1/world/map", headers=headers)).json()
    pe = d.get("publicEvent") or {}
    if not pe.get("active"):
        return
    before = float(pe.get("fund") or 0)
    r = await client.post("/v1/world/public-event/contribute", json={"kind": "grain"}, headers=headers)
    assert r.status_code == 200, r.text
    after = (await client.get("/v1/world/map", headers=headers)).json().get("publicEvent") or {}
    assert float(after.get("fund") or 0) > before


async def test_local_public_event_labor_contribution(client):
    headers = await adult_headers(client, "地方出工")
    d = (await client.get("/v1/world/map", headers=headers)).json()
    pe = d.get("publicEvent") or {}
    if not pe.get("active"):
        return
    r = await client.post("/v1/world/public-event/contribute", json={"kind": "labor"}, headers=headers)
    assert r.status_code in (200, 409), r.text


async def test_world_event_labor_contribution(client):
    headers = await adult_headers(client, "天下出工")
    d = (await client.get("/v1/world/great-event", headers=headers)).json()
    active = [e for e in d.get("events", []) if e.get("active")]
    if not active:
        return
    r = await client.post("/v1/world/great-event/contribute", json={"kind": "labor", "eventId": active[0]["id"]}, headers=headers)
    assert r.status_code in (200, 409), r.text


async def test_local_public_event_has_history_field(client):
    headers = await adult_headers(client, "地方往事")
    d = (await client.get("/v1/world/map", headers=headers)).json()
    assert "history" in (d.get("publicEvent") or {})


async def test_event_payloads_have_my_contribution(client):
    headers = await adult_headers(client, "我的份子")
    d = (await client.get("/v1/world/great-event", headers=headers)).json()
    assert all("myContribution" in e for e in d.get("events", []))


async def test_world_event_leaderboard(client):
    headers = await adult_headers(client, "出力榜")
    d = (await client.get("/v1/world/great-event/leaderboard", headers=headers)).json()
    assert "rows" in d and isinstance(d["rows"], list)


async def test_world_line_auto_switch(client):
    headers = await adult_headers(client, "自动分线")
    r = await client.post("/v1/world/line", json={"line": 0}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["line"] in (1, 2, 3)


async def test_family_lifecycle_household_economy_fields(client):
    headers = await adult_headers(client, "户产")
    d = (await client.get("/v1/family/lifecycle", headers=headers)).json()
    h = d.get("household") or {}
    for key in ("landMu", "grainDou", "debtBei", "creditScore"):
        assert key in h


async def test_local_public_event_phase_field(client):
    headers = await adult_headers(client, "地方阶段")
    d = (await client.get("/v1/world/map", headers=headers)).json()
    pe = d.get("publicEvent") or {}
    if pe.get("active"):
        assert "phase" in pe and "progress" in pe


async def test_local_public_history_has_tops(client):
    headers = await adult_headers(client, "地方往期详情")
    d = (await client.get("/v1/world/map", headers=headers)).json()
    pe = d.get("publicEvent") or {}
    for h in pe.get("history", []):
        assert "topContributors" in h


async def test_marriage_candidates_are_stable_across_calls(client):
    headers = await adult_headers(client, "候选复用")
    a = (await client.get("/v1/family/marriage_candidates", headers=headers)).json()
    b = (await client.get("/v1/family/marriage_candidates", headers=headers)).json()
    assert [x["candidateId"] for x in a["candidates"]] == [x["candidateId"] for x in b["candidates"]]


async def test_world_districts_api(client):
    headers = await adult_headers(client, "城中区划")
    d = (await client.get("/v1/world/districts", headers=headers)).json()
    assert d.get("districts")
    first = d["districts"][0]
    r = await client.post("/v1/world/districts", json={"districtId": first["districtId"]}, headers=headers)
    assert r.status_code == 200, r.text
    m = (await client.get("/v1/world/map", headers=headers)).json()
    assert m.get("districts")
    assert m.get("district")


def test_sublocations_cover_all_regions_and_key_capitals():
    from jiazu_api import openworld_map, sublocations
    assert openworld_map.REGIONS
    sizes = [len(sublocations.for_region(n)) for n in openworld_map.REGIONS.values()]
    assert min(sizes) >= 4
    names = [d["zh"] for d in sublocations.for_region(openworld_map.get_region("tang_changan"))]
    assert "东市" in names and "西市" in names and "国子监" in names
    names2 = [d["zh"] for d in sublocations.for_region(openworld_map.get_region("wh_changan"))]
    assert "未央宫" in names2 and "太学" in names2


async def test_any_city_districts_lookup(client):
    headers = await adult_headers(client, "他城区划")
    d = (await client.get("/v1/world/districts?regionId=hao_jing", headers=headers)).json()
    assert d["regionId"] == "hao_jing"
    assert d["isCurrent"] is False
    assert d["districts"]


def test_sublocations_have_ambient_and_directive():
    from jiazu_api import openworld_map, sublocations
    node = openworld_map.get_region("tang_changan")
    ds = sublocations.for_region(node)
    d = ds[0]
    assert sublocations.ambient(node, d, 0, "zh")
    assert sublocations.directive(node, d, "zh")


async def test_world_district_has_local_affair(client):
    headers = await adult_headers(client, "区划小事")
    d = (await client.get("/v1/world/districts", headers=headers)).json()
    assert d["districts"]
    assert any(x.get("affair") for x in d["districts"])


async def test_district_switch_marks_visited(client):
    headers = await adult_headers(client, "区划足迹")
    d = (await client.get("/v1/world/districts", headers=headers)).json()
    target = next((x for x in d["districts"] if not x.get("visited")), d["districts"][-1])
    r = await client.post("/v1/world/districts", json={"districtId": target["districtId"]}, headers=headers)
    assert r.status_code == 200, r.text
    d2 = (await client.get("/v1/world/districts", headers=headers)).json()
    assert d2["visitedCount"] >= 1
    assert any(x["districtId"] == target["districtId"] and x.get("visited") for x in d2["districts"])


async def test_first_district_visit_reports_discovery(client):
    headers = await adult_headers(client, "初到")
    d = (await client.get("/v1/world/districts", headers=headers)).json()
    target = d["districts"][-1]["districtId"]
    r1 = (await client.post("/v1/world/districts", json={"districtId": target}, headers=headers)).json()
    r2 = (await client.post("/v1/world/districts", json={"districtId": target}, headers=headers)).json()
    assert r1["firstVisit"] is True
    assert r2["firstVisit"] is False


def test_every_district_has_life_details():
    from jiazu_api import openworld_map, sublocations
    for node in openworld_map.REGIONS.values():
        for d in sublocations.for_region(node):
            assert sublocations.ambient(node, d, 0, "zh"), (node["regionId"], d["districtId"])
            assert sublocations.directive(node, d, "zh"), (node["regionId"], d["districtId"])
            assert sublocations.affair(node, d, "zh"), (node["regionId"], d["districtId"])


async def test_codex_detail_includes_districts(client):
    headers = await adult_headers(client, "风物区划")
    d = (await client.get("/v1/codex/tang_changan", headers=headers)).json()
    assert d.get("districtCount", 0) >= 10
    assert any(x["nameZh"] == "东市" for x in d.get("districts", []))


async def test_life_story_places_aggregate_scenes(client, session):
    from sqlalchemy import select
    from jiazu_api import models
    headers = await adult_headers(client, "行迹聚合")
    life = (await client.get("/v1/life", headers=headers)).json()
    char = await session.get(models.Character, life["character"]["characterId"])
    for i, label in enumerate(["宗周·丰邑·丰里 · 里门", "宗周·丰邑·丰里 · 里门", "宗周·丰邑·丰里 · 井台"]):
        session.add(models.Scene(
            id=f"sc_places_{i}", character_id=char.id, player_id=char.player_id, kind="daily",
            locale="zh", game_seconds=1000 + i, place_label=label, blocks=[], viewport_width=390, degraded="D0",
        ))
    await session.commit()
    d = (await client.get("/v1/life/story", headers=headers)).json()
    labels = {p["label"]: p["visits"] for p in d.get("places", [])}
    assert labels.get("宗周·丰邑·丰里 · 里门") == 2
    assert labels.get("宗周·丰邑·丰里 · 井台") == 1


async def test_scene_place_label_includes_district(client, session):
    from jiazu_api import models
    headers = await adult_headers(client, "场景区划标签")
    life = (await client.get("/v1/life", headers=headers)).json()
    char = await session.get(models.Character, life["character"]["characterId"])
    attrs = dict(char.attributes or {})
    attrs["worldDistrict"] = "li_feng:lane"
    char.attributes = attrs
    await session.commit()
    from jiazu_api.routes.command import _scene_place_label
    label = _scene_place_label(char, "zh", 0)
    assert "里门" in label


async def test_archive_scroll_shows_life_places(client, session):
    from jiazu_api import models
    headers = await adult_headers(client, "列传行迹")
    life = (await client.get("/v1/life", headers=headers)).json()
    char = await session.get(models.Character, life["character"]["characterId"])
    archive = models.LifeArchive(
        id="la_places_test", character_id=char.id, player_id=char.player_id, season_id=None,
        soul_id=None, name_zh="行迹测试", name_en="Places Test", birth_gy=0, death_gy=60,
        death_cause="test", title_zh="列传·行迹测试", title_en="Life of Places", epitaph_zh="",
        epitaph_en="", biography_zh="", biography_en="", key_events=[], family={},
        legacy={"places": [{"label": "宗周·丰邑·丰里 · 里门", "visits": 3, "age": None}]},
        visibility="public",
    )
    session.add(archive)
    await session.commit()
    r = await client.get("/share/archive/la_places_test")
    assert r.status_code == 200, r.text
    assert "行 迹" in r.text
    assert "里门" in r.text
