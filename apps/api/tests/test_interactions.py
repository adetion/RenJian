"""interactions 玩家间互动引擎直接测试（纯规则层）。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api import interactions as inter


# ---------------------------------------------------------------------------
# 动作目录完整性
# ---------------------------------------------------------------------------


def test_action_by_id_found_and_missing() -> None:
    a = inter.action_by_id("greet")
    assert a is not None
    assert a["label_zh"] == "寒暄"
    assert inter.action_by_id("nonexistent") is None


def test_interactions_have_required_fields() -> None:
    for a in inter.INTERACTIONS:
        assert a["id"]
        assert a["label_zh"]
        assert a["label_en"]
        assert a["group"]
        # strength 必填（可正可负），信任/敌意可缺省
        assert "strength" in a


def test_ids_are_unique() -> None:
    ids = [a["id"] for a in inter.INTERACTIONS]
    assert len(ids) == len(set(ids))


# ---------------------------------------------------------------------------
# label / _clamp
# ---------------------------------------------------------------------------


def test_label_locale() -> None:
    a = inter.action_by_id("greet")
    assert inter.label(a, False) == "寒暄"
    assert inter.label(a, True) == "Greet"


def test_clamp_bounds() -> None:
    assert inter._clamp(1.5) == 1.0
    assert inter._clamp(-0.2) == 0.0
    assert inter._clamp(0.4) == 0.4
    assert inter._clamp(2.0, 0.0, 5.0) == 2.0


# ---------------------------------------------------------------------------
# _stage：关系阶段由强度/敌意导出
# ---------------------------------------------------------------------------


def _rel(strength: float, enmity: float) -> SimpleNamespace:
    return SimpleNamespace(strength=strength, enmity=enmity)


def test_stage_enemy() -> None:
    assert inter._stage(_rel(0.0, 0.6)) == "enemy"


def test_stage_close() -> None:
    assert inter._stage(_rel(0.7, 0.1)) == "close"


def test_stage_friend() -> None:
    assert inter._stage(_rel(0.4, 0.1)) == "friend"


def test_stage_acquainted() -> None:
    assert inter._stage(_rel(0.1, 0.0)) == "acquainted"


def test_stage_stranger() -> None:
    assert inter._stage(_rel(0.0, 0.0)) == "stranger"


# ---------------------------------------------------------------------------
# _target_mods：目标人设对动作效果的小幅修正
# ---------------------------------------------------------------------------


def test_target_mods_praise_reputation() -> None:
    action = {"id": "praise"}
    persona = {"value_zh": "好名", "fear_zh": ""}
    mult, _, _ = inter._target_mods(action, persona)
    assert mult == 1.25


def test_target_mods_neutral() -> None:
    action = {"id": "greet"}
    persona = {"value_zh": "恋家", "fear_zh": ""}
    mult, _, _ = inter._target_mods(action, persona)
    assert mult == 1.0


def test_target_mods_quarrel_fear() -> None:
    action = {"id": "quarrel"}
    persona = {"value_zh": "", "fear_zh": "怕事"}
    mult, _, _ = inter._target_mods(action, persona)
    assert mult == 1.2
