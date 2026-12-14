"""离乡后不得出现原本在出生地的家人。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api.narrative import continuity


def _req():
    return SimpleNamespace(
        continuity={
            "location": "宗周·镐京·丰邑·丰里",
            "at_home": False,
            "absent_family": [{"characterId": "ch_mother", "name": "姒姜", "relation": "母"}],
            "present": [],
        },
        character=SimpleNamespace(name="旅人", age_gy=20.0),
        fact_pack=None,
        world=SimpleNamespace(location=SimpleNamespace(location_id="li_feng")),
    )


def test_absent_family_interaction_is_rejected():
    assert continuity.violation("母亲把陶罐推到你面前，说今日去邑中换盐。", _req()).startswith("ABSENT_FAMILY")


def test_absent_family_name_is_rejected():
    assert continuity.violation("姒姜站在门口，递给你一块布。", _req()).startswith("ABSENT_FAMILY")


def test_memory_of_absent_family_is_allowed():
    assert "ABSENT_FAMILY" not in continuity.violation("你想起母亲临行前说的话。", _req())


def test_scene_seed_skips_home_only_situations_when_away():
    from jiazu_api import scene_seed

    char = SimpleNamespace(id="c-away", age_gy=2, attributes={}, household_id="h")
    seen = {scene_seed.build(char, "look", 1000 + i, at_home=False)["id"] for i in range(40)}
    assert not (seen & {"mother_tired", "visitor", "cold", "sick_kin"})
