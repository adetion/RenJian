"""全上下文一致性守卫：局部修正、不截断正文。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api.narrative import coherence


def _req(age=20.0, season="冬", weather="晴", location="丰里", present=("你",), last=""):
    return SimpleNamespace(
        world=SimpleNamespace(location=SimpleNamespace(
            location_id="li_feng", name=location, kind="village",
            season_label=season, weather=weather,
        )),
        character=SimpleNamespace(name="你", age_gy=age),
        continuity={"location": location, "present": [{"name": n} for n in present], "last_scene_text": last},
        fact_pack=SimpleNamespace(facts=()),
    )


def test_age_contradiction_is_patched_without_dropping_good_sentence():
    req = _req(age=1.5)
    text = "母亲在灶边添柴。你独自上街买布。灶火映着墙。"
    issues = coherence.audit_text(text, req)
    assert any(i["kind"] == "age" for i in issues)
    fixed, n = coherence.patch_text(text, issues, req)
    assert n >= 1
    assert "母亲在灶边添柴。" in fixed
    assert "灶火映着墙。" in fixed
    assert "你独自上街买布" not in fixed


def test_summer_snow_is_patched_and_rest_preserved():
    req = _req(season="夏", weather="晴")
    text = "院里落着大雪。母亲在檐下缝衣。"
    issues = coherence.audit_text(text, req)
    fixed, _ = coherence.patch_text(text, issues, req)
    assert "母亲在檐下缝衣。" in fixed
    assert "大雪" not in fixed


def test_blocked_action_contradiction_is_patched():
    req = _req()
    action = {"effects": [{"kind": "blocked", "label": "家里没有可补的衣物。"}]}
    text = "你顺利补好了衣裳。母亲看着你。"
    issues = coherence.audit_text(text, req, action_result=action)
    fixed, n = coherence.patch_text(text, issues, req, action_result=action)
    assert n >= 1
    assert "母亲看着你。" in fixed


def test_review_blocks_keeps_paragraph_count_and_repairs_only_bad_paragraph():
    req = _req(season="夏")
    blocks = [{
        "body": [
            {"text": "院里落着大雪。", "style": "body"},
            {"text": "母亲把饭端上桌。", "style": "body"},
        ]
    }]
    out = coherence.review_blocks(blocks, req)["blocks"]
    assert len(out[0]["body"]) == 2
    assert "大雪" not in out[0]["body"][0]["text"]
    assert out[0]["body"][1]["text"] == "母亲把饭端上桌。"


def test_scene_duplicate_and_unknown_speaker_are_repaired_in_place():
    req = _req(present=("你", "母亲"))
    blocks = [{"body": [
        {"text": "〔子胥〕「你不该来这里。」", "style": "body"},
        {"text": "〔母亲〕「回家吧。」", "style": "body"},
        {"text": "母亲看着你，没有再说。", "style": "body"},
        {"text": "母亲看着你，没有再说。", "style": "body"},
    ]}]
    out = coherence.review_blocks(blocks, req)["blocks"]
    body = out[0]["body"]
    assert len(body) == 4
    assert "子胥" not in body[0]["text"]
    assert "家里人" in body[0]["text"]
    assert "母亲" in body[1]["text"]
    assert body[2]["text"] == "母亲看着你，没有再说。"
    assert body[3]["text"] != body[2]["text"]


def test_absent_person_in_memory_is_not_rewritten():
    req = _req(present=("你",))
    text = "你想起子胥曰过的话，他还在家中。"
    assert not [i for i in coherence.audit_text(text, req) if i["kind"] == "absent"]
    text2 = "子胥曰：「你来了。」"
    assert [i for i in coherence.audit_text(text2, req) if i["kind"] == "absent"]
