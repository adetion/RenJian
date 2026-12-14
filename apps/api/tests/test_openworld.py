"""开放世界层：历史地图、在线存在、本地聊天、同行、行路。"""

from __future__ import annotations

from jiazu_api import openworld, openworld_map
from conftest import incarnate


def test_openworld_map_is_historical_and_complete():
    assert openworld_map.validate() == []
    assert len(openworld_map.BY_MODULE) == 20
    for module_id, rows in openworld_map.BY_MODULE.items():
        assert len(rows) >= 4, module_id
        for row in rows:
            assert row["nameZh"] and row["nameEn"] and row["sourceNote"]
            assert row["startYear"] <= row["endYear"]
            assert row["moduleId"] == module_id
    # 关键历史都邑必须存在（不是幻想地名）
    for rid in ("hao_jing", "luo_yi", "tang_changan", "tang_luoyang", "nsong_kaifeng", "ssong_linan", "ming_shuntian", "qing_beijing"):
        assert rid in openworld_map.REGIONS, rid


async def test_world_scars_are_read_only(client):
    d = await incarnate(client, "地景", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    resp = await client.get("/v1/world/scars", headers=h)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert isinstance(data.get("items"), list)
    for item in data["items"]:
        assert item.get("regionId")
        assert item.get("title")
        assert item.get("kind")


async def test_world_map_presence_chat_travel(client):
    d = await incarnate(client, "行路者", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    m = await client.get("/v1/world/map", headers=h)
    assert m.status_code == 200, m.text
    data = m.json()
    assert data["era"]["moduleId"] == "western_zhou"
    assert data["current"]["regionId"]
    assert data["current"].get("kindLabel")
    assert len(data["regions"]) >= 4
    assert data.get("community", {}).get("choices"), data.get("community")
    assert isinstance(data.get("associations"), list)
    assert "association" in data
    assert isinstance(data.get("marketListings"), list)
    assert isinstance(data.get("tasks"), list) and data["tasks"]
    assert isinstance(data.get("contacts"), list)
    assert isinstance(data.get("feed"), list)
    assert data.get("livelihood", {}).get("occupation")
    assert any(p["name"] == d["character"]["name"] for p in data["presence"])

    chat = await client.post("/v1/world/chat", json={"text": "有人同行吗？", "channel": "local"}, headers=h)
    assert chat.status_code == 200, chat.text
    got = await client.get("/v1/world/chat", headers=h)
    assert any(x["text"] == "有人同行吗？" for x in got.json()["messages"])

    current = data["current"]
    target = current["neighbors"][0]
    moved = await client.post("/v1/world/travel", json={"regionId": target, "withParty": True}, headers=h)
    assert moved.status_code == 200, moved.text
    body = moved.json()
    assert body["to"] == target
    journey = body.get("journey") or {}
    assert journey.get("steps") and len(journey["steps"]) >= 4
    assert journey.get("durationMs", 0) >= 1600
    assert journey.get("from", {}).get("regionId") == current["regionId"]
    assert journey.get("to", {}).get("regionId") == target
    assert body.get("arrivalText")
    assert body.get("fatigue") is not None
    assert journey.get("encounter", {}).get("text")
    m2 = await client.get("/v1/world/map", headers=h)
    assert m2.status_code == 200
    assert m2.json()["current"]["regionId"] == target


async def test_party_join_and_local_chat(client):
    a = await incarnate(client, "同行甲", age=20.0)
    b = await incarnate(client, "同行乙", age=20.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    await client.get("/v1/world/map", headers=ha)
    await client.get("/v1/world/map", headers=hb)
    made = await client.post("/v1/world/parties", json={"name": "丰里同行", "purpose": "去洛邑"}, headers=ha)
    assert made.status_code == 200, made.text
    pid = made.json()["party"]["partyId"]
    joined = await client.post(f"/v1/world/parties/{pid}/join", headers=hb)
    assert joined.status_code == 200, joined.text
    members = joined.json()["party"]["members"]
    assert {x["characterId"] for x in members} == {a["character"]["characterId"], b["character"]["characterId"]}
    assert {x["name"] for x in members} == {a["character"]["name"], b["character"]["name"]}
    said = await client.post("/v1/world/chat", json={"text": "出发吧", "channel": "party"}, headers=ha)
    assert said.status_code == 200, said.text
    read = await client.get("/v1/world/chat?channel=party", headers=hb)
    assert any(x["text"] == "出发吧" for x in read.json()["messages"])
    left = await client.post(f"/v1/world/parties/{pid}/leave", headers=hb)
    assert left.status_code == 200, left.text


async def test_party_leave_and_rejoin(client):
    a = await incarnate(client, "再行甲", age=20.0)
    b = await incarnate(client, "再行乙", age=20.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    for h in (ha, hb):
        await client.get("/v1/world/map", headers=h)
    p1 = await client.post("/v1/world/parties", json={"name": "一队"}, headers=ha)
    pid = p1.json()["party"]["partyId"]
    assert (await client.post(f"/v1/world/parties/{pid}/join", headers=hb)).status_code == 200
    assert (await client.post(f"/v1/world/parties/{pid}/leave", headers=hb)).status_code == 200
    # 乙可以另建/另入一队
    p2 = await client.post("/v1/world/parties", json={"name": "二队"}, headers=hb)
    assert p2.status_code == 200, p2.text


async def test_openworld_discovery_is_recorded_once(client):
    d = await incarnate(client, "探路者", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    m = await client.get("/v1/world/map", headers=h)
    data = m.json()
    assert data["current"]["regionId"]
    assert 1 <= int(data["exploredCount"]) <= int(data["regionCount"])
    assert data["regions"] and any(r["discovered"] for r in data["regions"])
    m2 = await client.get("/v1/world/map", headers=h)
    assert int(m2.json()["exploredCount"]) >= int(data["exploredCount"])


async def test_presence_touch_throttles_same_activity(client, session):
    d = await incarnate(client, "心跳人", age=20.0)
    from jiazu_api import models, openworld
    from sqlalchemy import select
    ch = await session.get(models.Character, d["character"]["characterId"])
    first = await openworld.touch_presence(session, ch, d["playerId"], game_seconds=100000, activity="四望")
    seen = first.last_seen_at
    second = await openworld.touch_presence(session, ch, d["playerId"], game_seconds=100001, activity="四望", min_interval_seconds=15)
    assert second.last_seen_at == seen


def test_every_region_has_local_terrain_and_customs():
    from jiazu_api import openworld_map
    for node in openworld_map.REGIONS.values():
        p = openworld_map.region_profile(node)
        assert p["terrain"] in openworld_map.TERRAIN_LABELS
        assert p["terrainZh"] and p["terrainEn"]
        assert p["customs"] and len(p["customs"]) <= 4
    assert openworld_map.region_profile(openworld_map.get_region("tang_chengdu"))["terrain"] == "water"
    assert "蜀锦" in openworld_map.region_profile(openworld_map.get_region("tang_chengdu"))["customs"]
    assert openworld_map.region_profile(openworld_map.get_region("ssong_quanzhou"))["terrain"] == "coast"


def test_location_payload_exposes_local_profile():
    from jiazu_api import locations
    p = locations.location_payload("tang_chengdu", "zh")
    assert p["profile"]["terrain"] == "water"
    assert "蜀锦" in p["profile"]["customs"]


def test_era_institutions_complete():
    from jiazu_api import era_institutions
    a = era_institutions.audit()
    assert a["ok"] and a["modules"] == 20 and a["categories"] == 14
    tang = era_institutions.module_institutions("tang")
    assert tang["known"] and len(tang["categories"]) == 14
    assert "三省六部" in next(c["text"] for c in tang["categories"] if c["id"] == "polity")
    assert era_institutions.module_institutions("qing")["caveat"]


def test_era_economy_complete():
    from jiazu_api import era_economy
    a = era_economy.audit()
    assert a["ok"] and a["modules"] == 20
    tang = era_economy.for_module("tang")
    assert tang["known"] and "通宝" in tang["currency"]
    assert "柜坊" in tang["credit"]


def test_era_career_ladders_complete():
    from jiazu_api import era_career
    a = era_career.audit()
    assert a["ok"] and a["modules"] == 20
    tang = era_career.for_module("tang")
    assert [x["zh"] for x in tang] == ["县尉", "县令", "刺史", "侍郎"]
    assert era_career.for_module("ming")[0]["zh"] == "秀才"


def test_codex_overview_and_detail():
    from jiazu_api import codex
    d = codex.overview("zh")
    assert d["count"] == 151
    assert len(d["modules"]) == 20
    cd = codex.detail("tang_chengdu")
    assert cd["terrain"] == "water" and "蜀锦" in cd["customs"]
