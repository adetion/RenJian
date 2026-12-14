"""双时钟（docs/16 §2 · 时间模型 v2.2）：世界历与场景历严格分离。

铁律（docs/16 R1）：
- **世界历（world）**：由寿命目标反推，≈10.146 游戏日 / 现实小时。
  角色年龄、孕育、疾病、国运、史实事件、卷推进的唯一权威。
- **场景历（scene）**：玩家真正在场时的叙事节奏，1 游戏日 / 现实小时。
- 两者之差为**时间债**（``TimeDebt``），以「岁月蒙太奇 + 摘要」偿还，不改变年龄。
- 本模块不向业务代码暴露「裸 rate」：业务代码只能调用名字里带 ``world`` / ``scene``
  的具名函数，防止两个 rate 混用（P0 级 bug）。
- 纯函数、无 I/O、不调用 ``datetime.now()``；当前时间一律由调用方注入 ``GameTime``，
  因此本模块可完全离线单测、可在事件重放中保持确定性。

时间口径与 ``contracts.GameTime`` 一致：``GameTime`` 内部只存世界历游戏秒
（自 game_year 0-01-01 00:00 起算），1 游戏日 = 86 400 游戏秒。
"""

from __future__ import annotations

from typing import Literal

from . import balance
from .contracts import ClockConfig, GameTime, TimeDebt

__all__ = [
    "Clock",
    "ClockKind",
    "GAME_DAYS_PER_GAME_YEAR",
    "GAME_SECONDS_PER_GAME_DAY",
    "HOURS_PER_REAL_DAY",
    "SECONDS_PER_REAL_HOUR",
]

# 「world」= 世界历；「scene」= 场景历。只允许这两个取值。
ClockKind = Literal["world", "scene"]

# --- 单位换算（不是 rate，可以公开） ---------------------------------------
SECONDS_PER_REAL_HOUR: float = 3600.0
HOURS_PER_REAL_DAY: float = 24.0
GAME_SECONDS_PER_GAME_DAY: int = 86_400
# 儒略年 365.2425 日，与 contracts.GameTime / balance 保持一致。
GAME_DAYS_PER_GAME_YEAR: float = 365.2425


def _ensure_non_negative(real_seconds: float) -> None:
    """世界时间不可倒流：拒绝负的现实时长（多半是上游把符号搞错了）。"""
    if real_seconds < 0:
        raise ValueError(f"现实时长不能为负（世界时间不可倒流）：{real_seconds!r}")


class Clock:
    """双时钟换算器。配置默认取 ``balance.CLOCK``（可被环境变量覆盖）。

    用法（只有两种推进方式，绝不混用）::

        clock = Clock()
        world_now = clock.advance_world(world_now, real_seconds)   # 世界历
        bubble_now = clock.advance_scene(bubble_now, real_seconds)  # 场景历
        debt = clock.time_debt(real_seconds)                        # 时间债
    """

    __slots__ = ("_config",)

    def __init__(self, config: ClockConfig | None = None) -> None:
        self._config = balance.CLOCK if config is None else config

    # -- 只读配置 -----------------------------------------------------------
    @property
    def config(self) -> ClockConfig:
        return self._config

    @property
    def world_rate_gd_per_hour(self) -> float:
        """世界历速率（游戏日/现实小时）。名字显式带 world，不是裸 rate。"""
        return self._config.world_rate_gd_per_hour

    @property
    def scene_rate_gd_per_hour(self) -> float:
        """场景历速率（游戏日/现实小时）。名字显式带 scene，不是裸 rate。"""
        return self._config.scene_rate_gd_per_hour

    # -- 世界历 -------------------------------------------------------------
    def world_game_days(self, real_seconds: float) -> float:
        """现实时长 → 世界历游戏日增量。"""
        _ensure_non_negative(real_seconds)
        return real_seconds / SECONDS_PER_REAL_HOUR * self.world_rate_gd_per_hour

    def advance_world(self, now: GameTime, real_seconds: float) -> GameTime:
        """按**世界历**推进时间点（唯一权威时钟）。"""
        _ensure_non_negative(real_seconds)
        return now.plus_gd(self.world_game_days(real_seconds))

    def real_seconds_to_world_game_seconds(self, real_seconds: float) -> int:
        """现实秒 → 世界历游戏秒增量（整数，与 ``advance_world`` 口径一致）。"""
        _ensure_non_negative(real_seconds)
        return int(round(self.world_game_days(real_seconds) * GAME_SECONDS_PER_GAME_DAY))

    # -- 场景历 -------------------------------------------------------------
    def scene_game_days(self, real_seconds: float) -> float:
        """现实时长 → 场景历游戏日增量（仅玩家在场时使用）。"""
        _ensure_non_negative(real_seconds)
        return real_seconds / SECONDS_PER_REAL_HOUR * self.scene_rate_gd_per_hour

    def advance_scene(self, now: GameTime, real_seconds: float) -> GameTime:
        """按**场景历**推进时间点（只用于时泡内的叙事时间）。"""
        _ensure_non_negative(real_seconds)
        return now.plus_gd(self.scene_game_days(real_seconds))

    def real_seconds_to_scene_game_seconds(self, real_seconds: float) -> int:
        """现实秒 → 场景历游戏秒增量（整数，与 ``advance_scene`` 口径一致）。"""
        _ensure_non_negative(real_seconds)
        return int(round(self.scene_game_days(real_seconds) * GAME_SECONDS_PER_GAME_DAY))

    # -- 时间债 / 时泡额度 ---------------------------------------------------
    def time_debt(self, real_seconds: float, reason: str = "scene_bubble") -> TimeDebt:
        """时间债 = 世界历增量 − 场景历增量（游戏日）。"""
        world_gd = self.world_game_days(real_seconds)
        scene_gd = self.scene_game_days(real_seconds)
        return TimeDebt(game_days=world_gd - scene_gd, reason=reason)

    def bubble_quota(self) -> float:
        """时泡额度（现实小时）。默认 6 现实小时/现实日。"""
        return self._config.bubble_quota_real_hours

    def bubble_quota_scene_game_days(self) -> float:
        """时泡额度折算成场景历游戏日（默认 6 现实小时 = 6 游戏日）。"""
        return self._config.bubble_quota_real_hours * self.scene_rate_gd_per_hour

    def remaining_quota(self, used_real_hours: float) -> float:
        """剩余时泡额度（现实小时，不为负）。"""
        if used_real_hours < 0:
            raise ValueError(f"已用额度不能为负：{used_real_hours!r}")
        return max(0.0, self.bubble_quota() - used_real_hours)

    # -- 寿命 / 反算 ---------------------------------------------------------
    def life_span_real_days(self) -> float:
        """一条命（life_span_gy 游戏年）按**世界历**折算的现实天数（默认 ≈90）。"""
        lifetime_gd = self._config.life_span_gy * GAME_DAYS_PER_GAME_YEAR
        return lifetime_gd / (self.world_rate_gd_per_hour * HOURS_PER_REAL_DAY)

    def game_days_to_real_seconds(self, game_days: float, clock: ClockKind = "world") -> float:
        """游戏日 → 现实秒。必须显式声明是 ``world`` 还是 ``scene``。"""
        if clock == "world":
            gd_per_hour = self.world_rate_gd_per_hour
        elif clock == "scene":
            gd_per_hour = self.scene_rate_gd_per_hour
        else:  # pragma: no cover - 防御性分支
            raise ValueError(f"clock 只能取 'world' 或 'scene'，收到 {clock!r}")
        return game_days / gd_per_hour * SECONDS_PER_REAL_HOUR

    def world_game_days_to_real_seconds(self, game_days: float) -> float:
        return self.game_days_to_real_seconds(game_days, "world")

    def scene_game_days_to_real_seconds(self, game_days: float) -> float:
        return self.game_days_to_real_seconds(game_days, "scene")

    def __repr__(self) -> str:  # pragma: no cover - 调试辅助
        return (
            "Clock(world_rate_gd_per_hour={:.6f}, scene_rate_gd_per_hour={:.6f}, "
            "life_span_gy={}, bubble_quota_real_hours={})".format(
                self.world_rate_gd_per_hour,
                self.scene_rate_gd_per_hour,
                self._config.life_span_gy,
                self._config.bubble_quota_real_hours,
            )
        )
