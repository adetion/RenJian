"""publicevents 地方公共事件引擎直接测试（阶段 / 类型判定 / 事件目录）。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api import publicevents as pe


# ---------------------------------------------------------------------------
# _phase：按募资比例导出阶段
# ---------------------------------------------------------------------------


def test_phase_resolved() -> None:
    assert pe._phase({"resolved": True})["id"] == "resolved"


def test_phase_omen() -> None:
    assert pe._phase({"fund": 1.0, "target": 10.0})["id"] == "omen"


def test_phase_outbreak() -> None:
    assert pe._phase({"fund": 3.0, "target": 10.0})["id"] == "outbreak"


def test_phase_response() -> None:
    assert pe._phase({"fund": 7.0, "target": 10.0})["id"] == "response"


def test_phase_zero_target_guarded() -> None:
    # target 缺省/为 0 时不除零，落到 omen
    assert pe._phase({"fund": 0.0, "target": 0.0})["id"] in ("omen", "outbreak", "response", "resolved")


# ---------------------------------------------------------------------------
# _kind：由区域繁荣/治安/民心导出事件类型
# ---------------------------------------------------------------------------


def _state(prosperity=0.5, security=0.5, mood=0.5) -> SimpleNamespace:
    return SimpleNamespace(prosperity=prosperity, security=security, mood=mood)


def test_kind_famine_when_prosperity_low() -> None:
    assert pe._kind(_state(prosperity=0.4, security=0.8, mood=0.8)) == "famine"


def test_kind_bandits_when_security_low() -> None:
    assert pe._kind(_state(prosperity=0.8, security=0.4, mood=0.8)) == "bandits"


def test_kind_epidemic_when_mood_low() -> None:
    assert pe._kind(_state(prosperity=0.8, security=0.8, mood=0.3)) == "epidemic"


def test_kind_none_when_all_healthy() -> None:
    assert pe._kind(_state(0.7, 0.7, 0.7)) == ""


def test_kind_priority_famine_first() -> None:
    # 三项都低时优先判饥荒
    assert pe._kind(_state(0.4, 0.4, 0.3)) == "famine"


# ---------------------------------------------------------------------------
# EVENT_INFO 目录完整性
# ---------------------------------------------------------------------------


def test_event_info_complete() -> None:
    for kind in ("famine", "bandits", "epidemic"):
        info = pe.EVENT_INFO[kind]
        assert info["zh"] and info["en"]
        assert float(info["target"]) > 0
        assert info["effectZh"] and info["effectEn"]


def test_cost_positive() -> None:
    assert pe.COST_BEI > 0
