"""动作后果必须可结算、可验证，并进入场景 done 元信息。"""

from __future__ import annotations

import json
import re

import pytest

from conftest import adult_headers


def _done_meta(text: str) -> dict:
    m = re.findall(r"event: done\ndata: (.+)", text)
    assert m, text[-300:]
    return json.loads(m[-1])


async def test_farm_has_grain_effect_and_persists(client):
    headers = await adult_headers(client, "动作果")
    actions = (await client.get("/v1/actions", headers=headers)).json()
    farm = next((a for g in actions.get("groups", []) for a in g.get("actions", []) if a.get("id") == "farm"), None)
    if not farm or not farm.get("available"):
        pytest.skip("农时/昼夜不可下田")
    before = (await client.get("/v1/society", headers=headers)).json()["agriculture"]["grainDou"]
    r = await client.post("/v1/command", json={"text": "下田", "actionId": "farm", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    meta = _done_meta(r.text)
    assert meta.get("actionId") == "farm"
    labels = [e.get("label", "") for e in meta.get("effects", [])]
    assert any(("粟" in x) or ("农" in x) or ("田" in x) for x in labels), labels
    after = (await client.get("/v1/society", headers=headers)).json()["agriculture"]["grainDou"]
    # 可能同日第二次或冬季；至少不应凭空减少
    assert after >= before


async def test_look_has_observation_effect(client):
    headers = await adult_headers(client, "观察果")
    r = await client.post("/v1/command", json={"text": "看", "actionId": "look", "locale": "zh"}, headers=headers)
    meta = _done_meta(r.text)
    assert meta["effects"]
    assert any(e.get("kind") in ("observe", "time") for e in meta["effects"])


async def test_natural_text_resolves_action_and_target(client):
    import json
    import re

    headers = await adult_headers(client, "话里有动")
    # 用不受昼夜限制的“请安”验证自然语言 → 动作 + 目标；下田另有昼夜/季节约束，单独测。
    r = await client.post("/v1/command", json={"text": "给母亲请安", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    m = re.findall(r"event: done\ndata: (.+)", r.text)
    assert m
    meta = json.loads(m[-1])
    assert meta.get("natural", {}).get("actionId") == "salute", meta.get("natural")
    assert meta.get("natural", {}).get("targetName")
    assert meta.get("effects")

    r2 = await client.post("/v1/command", json={"text": "给母亲请安", "locale": "zh"}, headers=headers)
    m2 = re.findall(r"event: done\ndata: (.+)", r2.text)
    assert m2
    nat = json.loads(m2[-1]).get("natural", {})
    assert nat.get("actionId") == "salute", nat
    assert nat.get("targetName")


async def test_natural_blocked_action_does_not_pretend_success(client):
    import json
    import re

    headers = await adult_headers(client, "不可为")
    actions = (await client.get("/v1/actions", headers=headers)).json()
    sleep = next((a for g in actions.get("groups", []) for a in g.get("actions", []) if a.get("id") == "sleep"), None)
    if sleep and sleep.get("available"):
        pytest.skip("当前时辰可以睡，换时辰再测受阻")
    r = await client.post("/v1/command", json={"text": "我现在要睡觉", "locale": "zh"}, headers=headers)
    # 白天睡觉不可用：不应报 409；应正常叙事并标注 blocked，且无动作效果
    assert r.status_code == 200, r.text
    m = re.findall(r"event: done\ndata: (.+)", r.text)
    assert m
    meta = json.loads(m[-1])
    nat = meta.get("natural", {})
    assert not nat.get("actionId")
    assert nat.get("matchedActionId") == "sleep"
    # 受阻也是一种后果：必须留下效果，不能静默
    assert meta.get("effects")
    assert any(e.get("kind") == "blocked" for e in meta["effects"])


async def test_continue_is_a_scene_not_a_dead_button(client):
    import json
    import re

    headers = await adult_headers(client, "继续")
    before = (await client.get("/v1/activity", headers=headers)).json()["sceneSeconds"]
    r = await client.post("/v1/command", json={"text": "继续", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    m = re.findall(r"event: done\ndata: (.+)", r.text)
    assert m, r.text[-300:]
    meta = json.loads(m[-1])
    assert meta.get("continue") is True
    assert meta.get("effects")
    assert any(e.get("kind") == "continue" for e in meta["effects"])
    after = (await client.get("/v1/activity", headers=headers)).json()["sceneSeconds"]
    # 继续不扣动作时辰；活动秒数只随真实时间自然走几秒
    assert after - before < 120, (before, after)
    assert "event: done" in r.text


def test_unrelated_narrative_gets_action_opening():
    from jiazu_api import action_effects

    blocks = [{"body": [{"text": "院里的水汽还没散。姒姝坐在灶旁。"}], "dialogue": []}]
    out = action_effects.ensure_action_presence(
        blocks,
        {"actionId": "salute", "actionLabel": "请安", "targetName": "姒姝", "effects": []},
        "zh",
    )
    first = out[0]["body"][0]["text"]
    assert "请安" in first and "姒姝" in first, out


def test_action_opening_appends_and_keeps_original_text():
    """对齐补句是「前置追加」，不得覆盖模型原文。"""
    from jiazu_api import action_effects

    original = "院里的水汽还没散。姒姝坐在灶旁。"
    blocks = [{"body": [{"text": original}], "dialogue": []}]
    out = action_effects.ensure_action_presence(
        blocks,
        {"actionId": "salute", "actionLabel": "请安", "targetName": "姒姝", "effects": []},
        "zh",
    )
    texts = [p.get("text", "") for p in out[0]["body"]]
    assert any(original in t for t in texts), texts
    assert "请安" in texts[0], texts


def test_english_action_opening_has_no_cjk():
    """英文场景里补动作句/过渡，不得混入中文。"""
    from jiazu_api import action_effects

    for aid, label in (("cut_wood", "Cut wood"), ("fetch_water", "Fetch water"), ("cook", "Cook")):
        blocks = [{"body": [{"text": "The rain kept falling. You stop by the wall."}], "dialogue": []}]
        out = action_effects.ensure_action_presence(
            blocks, {"actionId": aid, "actionLabel": label, "effects": []}, "en"
        )
        joined = "".join(p.get("text", "") for b in out for p in b.get("body") or [])
        assert joined.strip()
        assert not any("\u4e00" <= ch <= "\u9fff" for ch in joined), (aid, joined)


def test_english_fallback_has_no_cjk():
    from jiazu_api import action_effects

    action = {
        "actionId": "cook",
        "actionLabel": "Cook",
        "effects": [{"kind": "observe", "label": "你到灶前做了一顿饭"}],
    }
    fb = action_effects.fallback_action_blocks(
        action=action, locale="en", place_label="Fengli", time_label=""
    )
    text = "".join(p["text"] for p in fb[0]["body"])
    assert text.strip()
    assert not any("\u4e00" <= ch <= "\u9fff" for ch in text), text


def test_farm_noun_misleading_does_not_skip_action_opening():
    from jiazu_api import action_effects

    blocks = [{"body": [{"text": "母亲把最后一升粟倒进陶罐。"}], "dialogue": []}]
    out = action_effects.ensure_action_presence(
        blocks,
        {"actionId": "farm", "actionLabel": "下田", "targetName": "", "effects": []},
        "zh",
    )
    assert "下田" in out[0]["body"][0]["text"]


async def test_client_command_id_replays_same_scene_without_duplicate(client):
    import json
    import re

    headers = await adult_headers(client, "重放")
    body = {"text": "看", "actionId": "look", "locale": "zh", "clientCommandId": "cid-test-1"}
    r1 = await client.post("/v1/command", json=body, headers=headers)
    r2 = await client.post("/v1/command", json=body, headers=headers)
    assert r1.status_code == 200 and r2.status_code == 200
    m1 = json.loads(re.findall(r"event: done\ndata: (.+)", r1.text)[-1])
    m2 = json.loads(re.findall(r"event: done\ndata: (.+)", r2.text)[-1])
    assert m1["sceneId"] == m2["sceneId"]
    assert m2.get("replayed") is True


def test_target_is_kept_even_when_action_label_already_appears():
    from jiazu_api import action_effects

    blocks = [{"body": [{"text": "你行了一礼，院里的人没应声。"}], "dialogue": []}]
    out = action_effects.ensure_action_presence(
        blocks,
        {"actionId": "salute", "actionLabel": "请安", "targetName": "任媛", "effects": []},
        "zh",
    )
    first = out[0]["body"][0]["text"]
    assert "任媛" in first, out


def test_absent_requested_target_is_not_replaced_by_another_person():
    from jiazu_api import action_effects

    blocks = [{"body": [{"text": "院里只有风声。"}], "dialogue": []}]
    out = action_effects.ensure_action_presence(
        blocks,
        {"actionId": "salute", "actionLabel": "请安", "targetName": "", "requestedTargetName": "母亲", "effects": []},
        "zh",
    )
    text = "".join(p.get("text", "") for b in out for p in b.get("body") or [])
    assert "母亲" not in text, out


def test_model_alignment_detects_missing_target_and_falls_back_to_deterministic_scene():
    from jiazu_api import action_effects

    blocks = [{"body": [{"text": "雨还在下，你躺在草席上听灶火。"}], "dialogue": []}]
    action = {
        "actionId": "approach",
        "actionLabel": "搭话",
        "targetName": "一个挑担的年轻人",
        "effects": [{"kind": "observe", "label": "与一个挑担的年轻人搭上了话"}],
    }
    assert action_effects.model_mentions_action(blocks, action) is False
    fallback = action_effects.fallback_action_blocks(
        action=action, locale="zh", time_label="酉时", place_label="丰里", kind="encounter",
        hint="麻衣、草鞋，担子里有陶罐相碰的声响",
    )
    text = "".join(p.get("text", "") for b in fallback for p in b.get("body") or [])
    assert "一个挑担的年轻人" in text
    assert "麻衣、草鞋" in text
    assert "草席" not in text


def test_aligned_model_target_is_kept():
    from jiazu_api import action_effects

    blocks = [{"body": [{"text": "你走到任媛跟前，垂手请安。"}], "dialogue": []}]
    action = {"actionId": "salute", "actionLabel": "请安", "targetName": "任媛", "effects": []}
    assert action_effects.model_mentions_action(blocks, action) is True
