"""clock.py 回归测试：双率换算、时间债、寿命、额度（docs/16 §2）。

测试只依赖 contracts / balance，不碰 I/O；重点是把「world / scene 两个 rate 不可混用」
钉死为可回归的数字。
"""

from __future__ import annotations

import pytest

from jiazu_kernel import balance
from jiazu_kernel.clock import Clock, GAME_DAYS_PER_GAME_YEAR
from jiazu_kernel.contracts import ClockConfig, GameTime

# docs/16 §2 的权威推导值（60 游戏年 / 90 现实日）
WORLD_RATE = 60.0 * 365.2425 / (90.0 * 24.0)      # ≈ 10.145625 游戏日/现实小时
SCENE_RATE = 1.0                                   # 1 游戏日/现实小时


def test_default_clock_uses_balance_config() -> None:
    clock = Clock()
    assert clock.config is balance.CLOCK
    assert clock.world_rate_gd_per_hour == pytest.approx(WORLD_RATE, rel=1e-12)
    assert clock.scene_rate_gd_per_hour == pytest.approx(SCENE_RATE)


def test_world_rate_one_real_hour() -> None:
    """1 现实小时 ≈ 10.146 游戏日（世界历）。"""
    clock = Clock()
    assert clock.world_game_days(3600.0) == pytest.approx(10.1457, abs=1e-4)
    assert clock.world_game_days(3600.0) == pytest.approx(WORLD_RATE, rel=1e-12)


def test_scene_rate_one_real_hour_is_one_game_day() -> None:
    """1 现实小时 = 1 游戏日（场景历，玩家入戏节奏）。"""
    clock = Clock()
    assert clock.scene_game_days(3600.0) == pytest.approx(1.0)
    assert clock.scene_game_days(1800.0) == pytest.approx(0.5)
    assert clock.scene_game_days(0.0) == 0.0


def test_world_and_scene_rates_are_distinct() -> None:
    """双 rate 必须显式区分（docs/16 R1：混用视为 P0 级 bug）。"""
    clock = Clock()
    one_hour = 3600.0
    assert clock.world_game_days(one_hour) > clock.scene_game_days(one_hour) * 10
    assert clock.world_rate_gd_per_hour != clock.scene_rate_gd_per_hour


def test_time_debt_one_hour() -> None:
    """时间债：1 现实小时 = 10.145625 − 1 ≈ 9.146 游戏日。"""
    clock = Clock()
    debt = clock.time_debt(3600.0)
    assert debt.game_days == pytest.approx(WORLD_RATE - SCENE_RATE, rel=1e-12)
    assert debt.game_days == pytest.approx(9.146, abs=1e-3)
    assert debt.reason == "scene_bubble"
    assert debt.is_empty is False


def test_time_debt_empty_for_zero_and_custom_reason() -> None:
    clock = Clock()
    assert clock.time_debt(0.0).is_empty is True
    assert clock.time_debt(60.0, reason="session_end").reason == "session_end"


def test_advance_world_and_scene_diverge() -> None:
    """同一现实时长，按 world 推进 10 倍于 scene。"""
    clock = Clock()
    start = GameTime(0)
    world_after = clock.advance_world(start, 3600.0)
    scene_after = clock.advance_scene(start, 3600.0)

    # 1 小时世界历 ≈ 876582 游戏秒；场景历 = 86400 游戏秒（1 游戏日）
    assert world_after.game_seconds == pytest.approx(876582, abs=1)
    assert scene_after.game_seconds == 86400
    assert world_after.game_seconds > scene_after.game_seconds

    # 整数增量接口与 advance_* 完全同口径
    assert clock.real_seconds_to_world_game_seconds(3600.0) == world_after.game_seconds
    assert clock.real_seconds_to_scene_game_seconds(3600.0) == scene_after.game_seconds


def test_advance_accumulates_on_game_time() -> None:
    clock = Clock()
    t = GameTime(1234567)
    t2 = clock.advance_world(t, 7200.0)
    assert t2.game_seconds == t.game_seconds + clock.real_seconds_to_world_game_seconds(7200.0)
    assert t2 > t


def test_derived_time_anchors_consistent_with_d1() -> None:
    """由 docs/16 §2.1 公式派生的锚点（以公式为准，用于防 rate 漂移）。

    注意：docs/16 §2.2 的「1 游戏日 ≈2.365 现实分钟、1 游戏年 ≈14.4 现实小时」
    两行是 v1.x 残留，与 §2.1 公式及 D1（60 游戏年 = 90 现实日）矛盾；
    本测试锁定与 §2.1 自洽的值，待文档修订后同步。
    """
    clock = Clock()
    # 1 游戏日（世界历）≈ 5.914 现实分钟
    assert clock.world_game_days_to_real_seconds(1.0) / 60.0 == pytest.approx(5.9144, abs=1e-3)
    # 1 游戏年（世界历）= 36 现实小时 = 1.5 现实日
    assert clock.world_game_days_to_real_seconds(GAME_DAYS_PER_GAME_YEAR) == pytest.approx(
        36.0 * 3600.0, rel=1e-9
    )
    # 西周→现代 3072 游戏年 ≈ 12.6 现实年
    real_years = clock.world_game_days_to_real_seconds(3072.0 * GAME_DAYS_PER_GAME_YEAR) / (
        365.2425 * 86400.0
    )
    assert real_years == pytest.approx(12.62, abs=0.01)


def test_life_span_real_days_is_ninety() -> None:
    """60 游戏年（世界历）≈ 90 现实天（docs/16 D1）。"""
    clock = Clock()
    assert clock.life_span_real_days() == pytest.approx(90.0, abs=1e-9)
    assert clock.life_span_real_days() == pytest.approx(balance.LIFE_TARGET_REAL_DAYS)


def test_game_days_to_real_seconds_both_clocks() -> None:
    clock = Clock()
    # 一条命 = 60*365.2425 游戏日 → 90 现实日
    life_gd = 60.0 * GAME_DAYS_PER_GAME_YEAR
    assert clock.game_days_to_real_seconds(life_gd, "world") == pytest.approx(90.0 * 86400.0)
    # 场景历：1 游戏日 → 1 现实小时
    assert clock.game_days_to_real_seconds(1.0, "scene") == pytest.approx(3600.0)
    # 具名别名与总入口一致
    assert clock.world_game_days_to_real_seconds(life_gd) == clock.game_days_to_real_seconds(
        life_gd, "world"
    )
    assert clock.scene_game_days_to_real_seconds(2.0) == pytest.approx(7200.0)


def test_game_days_to_real_seconds_rejects_bad_clock() -> None:
    clock = Clock()
    with pytest.raises(ValueError):
        clock.game_days_to_real_seconds(1.0, "world_scene")  # type: ignore[arg-type]


def test_bubble_quota_and_remaining() -> None:
    clock = Clock()
    assert clock.bubble_quota() == pytest.approx(balance.BUBBLE_QUOTA_REAL_HOURS)
    assert clock.bubble_quota() == pytest.approx(6.0)
    assert clock.bubble_quota_scene_game_days() == pytest.approx(6.0)
    assert clock.remaining_quota(0.0) == pytest.approx(6.0)
    assert clock.remaining_quota(2.5) == pytest.approx(3.5)
    assert clock.remaining_quota(6.0) == 0.0
    assert clock.remaining_quota(10.0) == 0.0


def test_negative_real_seconds_rejected() -> None:
    clock = Clock()
    with pytest.raises(ValueError):
        clock.world_game_days(-1.0)
    with pytest.raises(ValueError):
        clock.scene_game_days(-1.0)
    with pytest.raises(ValueError):
        clock.advance_world(GameTime(0), -1.0)
    with pytest.raises(ValueError):
        clock.advance_scene(GameTime(0), -1.0)
    with pytest.raises(ValueError):
        clock.remaining_quota(-0.1)


def test_custom_config_is_respected() -> None:
    """注入 ClockConfig 后所有派生值跟着变（环境变量可覆盖的落点）。"""
    config = ClockConfig(
        life_span_gy=30.0,
        life_target_real_days=30.0,
        scene_rate_gd_per_hour=2.0,
        bubble_quota_real_hours=3.0,
    )
    clock = Clock(config)
    assert clock.world_rate_gd_per_hour == pytest.approx(30.0 * 365.2425 / (30.0 * 24.0))
    assert clock.scene_game_days(3600.0) == pytest.approx(2.0)
    assert clock.bubble_quota() == pytest.approx(3.0)
    assert clock.bubble_quota_scene_game_days() == pytest.approx(6.0)
    # 30 游戏年 / 30 现实天 依旧自洽
    assert clock.life_span_real_days() == pytest.approx(30.0)


def test_clock_is_deterministic_pure_function() -> None:
    """同一输入必须同一输出（事件重放依赖）。"""
    clock = Clock()
    assert clock.advance_world(GameTime(999), 123.456) == clock.advance_world(
        GameTime(999), 123.456
    )
    assert clock.time_debt(123.456) == clock.time_debt(123.456)


def test_no_wall_clock_dependency() -> None:
    """领域时钟不得依赖 datetime.now()（可注入、可重放）。"""
    import jiazu_kernel.clock as clock_module

    source = open(clock_module.__file__, "r", encoding="utf-8").read()
    # 不许 import 挂钟；docstring 里提到 datetime.now 不算
    assert "import datetime" not in source
    assert "from datetime" not in source
    assert "import time" not in source
    assert "time.time(" not in source
