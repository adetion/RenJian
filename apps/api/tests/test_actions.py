"""情景动作盘与个人活动时钟：按钮随年龄/时辰变化，动作消耗时间。"""

from __future__ import annotations

from conftest import adult_headers, auth_headers


async def test_action_catalog_has_groups_and_time(client):
    headers = await adult_headers(client, "动作")
    data = (await client.get("/v1/actions", headers=headers)).json()
    assert data["time"]["label"]
    assert data["groups"]
    ids = [a["id"] for g in data["groups"] for a in g["actions"]]
    assert "look" in ids and "ask" in ids
    assert data["recommended"]


async def test_infant_actions_are_perception_only(client):
    headers = await auth_headers(client, "婴动作")
    data = (await client.get("/v1/actions", headers=headers)).json()
    ids = [a["id"] for g in data["groups"] for a in g["actions"] if a["available"]]
    assert "look" in ids
    assert "ask" not in ids
    assert "walk" not in ids


async def test_action_id_spends_scene_time(client):
    headers = await adult_headers(client, "时辰")
    before = (await client.get("/v1/activity", headers=headers)).json()["sceneSeconds"]
    r = await client.post(
        "/v1/command", json={"text": "看", "actionId": "look", "locale": "zh"}, headers=headers
    )
    assert r.status_code == 200, r.text
    after = (await client.get("/v1/activity", headers=headers)).json()["sceneSeconds"]
    assert after >= before + 600


async def test_sleep_at_night_advances_to_dawn(client, session):
    from jiazu_api import models
    from sqlalchemy import select

    headers = await adult_headers(client, "夜眠")
    me = (await client.get("/v1/life", headers=headers)).json()["character"]["characterId"]
    char = await session.get(models.Character, me)
    attrs = dict(char.attributes or {})
    attrs["activity"] = {"sceneSeconds": 20 * 3600, "fatigue": 90}
    char.attributes = attrs
    await session.commit()
    r = await client.post(
        "/v1/command", json={"text": "睡", "actionId": "sleep", "locale": "zh"}, headers=headers
    )
    assert r.status_code == 200, r.text
    act = (await client.get("/v1/activity", headers=headers)).json()
    assert act["hour"] == 6
    assert act["fatigue"] == 0


async def test_tired_still_allows_observation(client, session):
    from jiazu_api import models
    headers = await adult_headers(client, "困倦观察")
    me = (await client.get("/v1/life", headers=headers)).json()["character"]["characterId"]
    char = await session.get(models.Character, me)
    attrs = dict(char.attributes or {})
    attrs["activity"] = {"sceneSeconds": 20 * 3600, "fatigue": 90}
    char.attributes = attrs
    await session.commit()
    data = (await client.get("/v1/actions", headers=headers)).json()
    by_id = {a["id"]: a for g in data["groups"] for a in g["actions"]}
    assert by_id["look"]["available"] is True
    assert by_id["rest"]["available"] is True
    assert "walk" not in by_id


async def test_exhaustion_locks_panel_to_rest_with_notice(client, session):
    from jiazu_api import models
    headers = await adult_headers(client, "力竭")
    me = (await client.get("/v1/life", headers=headers)).json()["character"]["characterId"]
    char = await session.get(models.Character, me)
    attrs = dict(char.attributes or {})
    attrs["activity"] = {"sceneSeconds": 20 * 3600, "fatigue": 99}
    char.attributes = attrs
    await session.commit()
    data = (await client.get("/v1/actions", headers=headers)).json()
    assert data["time"]["exhausted"] is True
    assert "力竭" in data["note"]
    ids = [a["id"] for g in data["groups"] for a in g["actions"]]
    assert set(ids) <= {"rest", "sleep", "wait_dawn"}
    assert "rest" in ids


def _adult_social():
    return {
        "stage": "adult",
        "rank": "commoner",
        "capabilities": {"canSpeak": True, "canWalkAlone": True, "canMarket": True, "canRequestMatchmaker": True},
    }


def _day_act():
    return {"hour": 10, "night": False, "tired": False, "exhausted": False, "fatigue": 0, "worldSeconds": 0}


def test_persona_cautious_hides_social_actions():
    from jiazu_api import actions as actions_mod

    data = actions_mod.list_actions(_adult_social(), _day_act(), "zh", persona={"value_zh": "怕事"})
    ids = {a["id"] for g in data["groups"] for a in g["actions"]}
    assert "help" not in ids and "visit" not in ids
    assert "look" in ids  # 不成死局
    assert data["persona"]["value"] == "怕事"


def test_persona_renown_biases_recommendation():
    from jiazu_api import actions as actions_mod

    base = actions_mod.list_actions(_adult_social(), _day_act(), "zh")
    assert "help" in {a["id"] for g in base["groups"] for a in g["actions"]}
    data = actions_mod.list_actions(_adult_social(), _day_act(), "zh", persona={"value_zh": "好名"})
    assert data["recommended"][0] in ("read", "practice", "ritual_ancestors")


def test_dynasty_flavours_action_labels():
    from jiazu_api import actions as actions_mod

    zh = actions_mod.list_actions(_adult_social(), _day_act(), "zh", module_id="ming")
    by_id = {a["id"]: a for g in zh["groups"] for a in g["actions"]}
    assert by_id["read"]["label"] == "读制艺"
    assert zh["moduleId"] == "ming"
    base = actions_mod.list_actions(_adult_social(), _day_act(), "zh")
    bb = {a["id"]: a for g in base["groups"] for a in g["actions"]}
    assert bb["read"]["label"] == "读书"


async def test_action_palette_exposes_persona_lens(client):
    headers = await adult_headers(client, "人格盘")
    data = (await client.get("/v1/actions", headers=headers)).json()
    assert "persona" in data
    assert data["persona"]["value"]
    assert data["recommended"]
