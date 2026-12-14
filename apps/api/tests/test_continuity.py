"""连续性硬检查：不跨地点、不出现不在场具名者。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api.narrative import continuity


def _req(present=("你",), loc="li_feng"):
    return SimpleNamespace(
        continuity={"location": "丰里", "present": [{"name": n} for n in present]},
        world=SimpleNamespace(location=SimpleNamespace(location_id=loc, name="丰里")),
        character=SimpleNamespace(name="你"),
        fact_pack=SimpleNamespace(facts=()),
    )


def test_blocks_arrival_at_other_location():
    assert continuity.violation("你来到洛邑，城中人声鼎沸。", _req(), "zh").startswith("OTHER_LOCATION")
    assert continuity.violation("你在丰里看天色。", _req(), "zh") == ""


def test_blocks_absent_named_person():
    leak = continuity.violation("子胥曰：此事不可。", _req(present=("你", "母")), "zh")
    assert leak.startswith("ABSENT_PERSON")


def test_present_person_allowed():
    assert continuity.violation("母亲曰：吃饭了。", _req(present=("你", "母亲")), "zh") == ""


def test_continuity_prompt_injected():
    from jiazu_api.narrative import prompts

    req = _req(present=("你", "母亲"))
    req.continuity = {
        "location": "丰里",
        "time": "成王三年·四月",
        "present": [{"name": "你"}, {"name": "母亲"}],
        "last_scene": {"time": "成王三年·三月", "place": "丰里", "command": "看"},
        "last_scene_text": "你看见母亲在灶边。",
    }
    text = prompts.user_prompt(req, None, "zh")
    assert "连续性契约" in text
    assert "母亲" in text
    assert "你看见母亲在灶边" in text


def test_action_contract_prompt_injected():
    from jiazu_api.narrative import prompts

    req = _req(present=("你", "任媛"))
    req.continuity["action_contract"] = {
        "selectedText": "给母亲请安",
        "actionId": "salute",
        "actionLabel": "请安",
        "targetName": "任媛",
        "effects": [{"kind": "relation", "label": "与任媛说了几句话"}],
    }
    text = prompts.user_prompt(req, None, "zh")
    assert "本轮动作契约" in text
    assert "给母亲请安" in text
    assert "任媛" in text
    assert "不得换人" in text
