"""history_engine 天下大事影响引擎直接测试（范围 / 健康 / 情境文本）。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api import history_engine as he


# ---------------------------------------------------------------------------
# _in_scope：地域范围判定
# ---------------------------------------------------------------------------


def _char(location_id="li_feng", gender="male", attributes=None) -> SimpleNamespace:
    return SimpleNamespace(location_id=location_id, gender=gender, attributes=attributes)


def test_in_scope_all() -> None:
    assert he._in_scope(_char("anywhere"), "all") is True


def test_in_scope_zhouyuan() -> None:
    assert he._in_scope(_char("li_feng"), "zhouyuan") is True
    assert he._in_scope(_char("hao_jing"), "zhouyuan") is True
    assert he._in_scope(_char("luo_yi"), "zhouyuan") is True
    assert he._in_scope(_char("elsewhere"), "zhouyuan") is False


def test_in_scope_exact() -> None:
    assert he._in_scope(_char("li_feng"), "li_feng") is True
    assert he._in_scope(_char("hao_jing"), "li_feng") is False


# ---------------------------------------------------------------------------
# _health / _set_health：身体数值读写（clamp 1..100）
# ---------------------------------------------------------------------------


def test_health_default_when_missing() -> None:
    assert he._health(_char(attributes=None)) == 70.0
    assert he._health(_char(attributes={})) == 70.0


def test_health_reads_nested_body() -> None:
    assert he._health(_char(attributes={"body": {"health": 42.0}})) == 42.0


def test_set_health_clamps() -> None:
    c = _char(attributes={})
    he._set_health(c, 150.0)
    assert he._health(c) == 100.0
    he._set_health(c, -5.0)
    assert he._health(c) == 1.0


def test_set_health_preserves_other_body_keys() -> None:
    c = _char(attributes={"body": {"health": 50.0, "satiety": 80.0}})
    he._set_health(c, 60.0)
    body = dict(c.attributes["body"])
    assert body["health"] == 60.0
    assert body["satiety"] == 80.0


# ---------------------------------------------------------------------------
# _impact_text：不同事件种类 / 性别 / 身份的情境文本
# ---------------------------------------------------------------------------


def _ev(title_zh="饥荒", kind="drought") -> SimpleNamespace:
    return SimpleNamespace(title_zh=title_zh, kind=kind)


def test_impact_text_unexposed() -> None:
    text = he._impact_text(_ev("战乱", "war"), _char(), "adult", "commoner", False, 0.0, 0.0)
    assert "听说" in text


def test_impact_text_war_adult_male_conscripted() -> None:
    text = he._impact_text(_ev("战乱", "war"), _char(gender="male"), "adult", "commoner", True, -0.1, -5.0)
    assert "征发" in text


def test_impact_text_war_others_hide() -> None:
    text = he._impact_text(_ev("战乱", "war"), _char(gender="female"), "adult", "commoner", True, -0.1, -5.0)
    assert "躲进" in text


def test_impact_text_drought_infant() -> None:
    text = he._impact_text(_ev("大旱", "drought"), _char(), "infant", "commoner", True, 0.0, 0.0)
    assert "粥" in text


def test_impact_text_drought_noble() -> None:
    text = he._impact_text(_ev("大旱", "drought"), _char(), "adult", "noble", True, 0.0, 0.0)
    assert "仓廪" in text


def test_impact_text_tax() -> None:
    text = he._impact_text(_ev("加税", "tax"), _char(), "adult", "commoner", True, 0.0, 0.0)
    assert "收粟" in text


def test_impact_text_plague() -> None:
    text = he._impact_text(_ev("瘟疫", "plague"), _char(), "adult", "commoner", True, 0.0, 0.0)
    assert "病倒" in text


def test_impact_text_festival() -> None:
    text = he._impact_text(_ev("丰收", "festival"), _char(), "adult", "commoner", True, 0.0, 0.0)
    assert "黍酒" in text


def test_impact_text_fallback() -> None:
    text = he._impact_text(_ev("异象", "omen"), _char(), "adult", "commoner", True, 0.0, 0.0)
    assert "卷进" in text
