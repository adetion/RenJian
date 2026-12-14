"""千人千面：不同角色/行动应得到不同今日局面，mock 不再固定打水买盐。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api import scene_seed


def _char(cid, age=20, premise=""):
    return SimpleNamespace(id=cid, age_gy=age, attributes={"birthPremise": premise} if premise else {}, household_id="h")


def test_different_characters_get_different_or_at_least_personal_seed():
    a = scene_seed.build(_char("c1"), "look", 10**9)
    b = scene_seed.build(_char("c2"), "look", 10**9)
    assert a["situation"] and b["situation"]
    assert a["id"] != b["id"] or a["situation"] != b["situation"]


def test_premise_is_carried_into_scene_seed():
    d = scene_seed.build(_char("c3", premise="我想做乱世里的医女"), "look", 10**9)
    assert "医女" in d["situation"]


def test_action_seed_is_action_specific():
    d = scene_seed.build(_char("c4"), "farm", 10**9)
    assert d["id"] == "farm"
    assert "田" in d["situation"] or "水" in d["situation"]


def test_infant_seed_is_age_appropriate():
    d = scene_seed.build(_char("c5", age=0), "look", 10**9)
    assert d["id"] in ("mother_tired", "visitor", "cold")
