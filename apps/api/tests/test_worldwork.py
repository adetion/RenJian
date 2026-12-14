"""开放世界营生：职业匹配、每日一件、产出真实。"""

from __future__ import annotations

from jiazu_api import models
from conftest import incarnate


async def test_craft_work_produces_era_item_and_daily_limit(client, session):
    d = await incarnate(client, "做工者", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    occ = await client.post("/v1/society/occupation", json={"occupationId": "gong", "locale": "zh"}, headers=h)
    assert occ.status_code == 200, occ.text
    before = len((await client.get("/v1/items", headers=h)).json()["items"])
    r = await client.post("/v1/world/work", json={"activity": "craft"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["output"].get("itemName")
    after = len((await client.get("/v1/items", headers=h)).json()["items"])
    assert after == before + 1
    again = await client.post("/v1/world/work", json={"activity": "craft"}, headers=h)
    assert again.status_code == 409, again.text


async def test_work_must_match_occupation(client):
    d = await incarnate(client, "错行者", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    # 默认农人，做工会被拒
    r = await client.post("/v1/world/work", json={"activity": "craft"}, headers=h)
    assert r.status_code == 409, r.text
    # 农事若在冬月会因不合农时被拒；无论 200/409，都不能绕过职业校验
    farm = await client.post("/v1/world/work", json={"activity": "farm"}, headers=h)
    assert farm.status_code in (200, 409), farm.text


def test_every_dynasty_has_craft_output():
    from jiazu_api import era_craft, stages
    assert era_craft.validate() == []
    assert len(era_craft.MODULE_CRAFT) == 20
    assert era_craft.for_module("western_zhou")[0] != "青瓷"
    assert era_craft.for_module("northern_song")[0] == "纸卷"
    assert era_craft.for_module("tang")[0] == "唐三彩"
