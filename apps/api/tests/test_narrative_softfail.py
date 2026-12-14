"""叙事软硬违规：泛称说话人/婴儿被叫不应触发整段替换；真违规仍拦。"""

from __future__ import annotations

from types import SimpleNamespace as NS

from jiazu_api import logic_rules
from jiazu_api.narrative import continuity
from jiazu_kernel.contracts import Fact, FactPack


def _req(age=20.0, location="li_feng", present=None, absent=None, at_home=True):
    pack = FactPack(scene_id="sc", facts=(Fact("character.name", "测试者", "person"),), hash="h")
    return NS(
        character=NS(name="测试者", age_gy=age),
        world=NS(location=NS(location_id=location)),
        continuity={
            "location": "丰里",
            "at_home": at_home,
            "present": [{"name": n} for n in (present or ["测试者"])],
            "absent_family": absent or [],
        },
        fact_pack=pack,
    )


def test_infant_called_not_task_is_fine():
    assert logic_rules.violation("母亲叫你一声，把你抱起来喂了奶。", _req(age=1.5), "zh") == ""


def test_infant_ordered_adult_task_flagged():
    assert (
        logic_rules.violation("母亲让你去市集买盐。", _req(age=1.5), "zh") == "INFANT_ORDERED_TASK"
    )


def test_generic_role_speaker_allowed():
    req = _req(age=20)
    assert continuity.violation("[SPEAK:里正]「社日要凑份子。」", req, "zh") == ""
    req2 = _req(age=20)
    assert continuity.violation("[SPEAK:远亲]「我路过，只住一晚。」", req2, "zh") == ""


def test_unknown_proper_name_still_flagged():
    leak = continuity.violation("[SPEAK:张三]「我来了。」", _req(age=20), "zh")
    assert leak.startswith("ABSENT_SPEAKER"), leak


def test_english_speaker_check_skipped():
    assert continuity.violation('[SPEAK:Su He] "I passed by."', _req(age=20), "en") == ""
