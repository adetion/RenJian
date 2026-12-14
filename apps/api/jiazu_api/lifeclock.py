"""人生时钟（P1.35）：按年龄阶段加速「角色年龄」，不改世界历史钟。

规则（用户指定）：
- 0–6 岁：每 10 分钟现实时间 = 1 游戏年（6 年/现实小时）；
- 7–14 岁：每 1 小时现实时间 = 1 游戏年（1 年/现实小时）；
- 14–15 岁：原世界流速的 10 倍（约 3.6 现实小时 = 1 游戏年）；
- 15 岁以后：恢复原世界流速（1 游戏年约 36 现实小时）。

世界钟仍是共享的；加速的是「这一世的年龄/成长」，避免所有玩家被同一世界钟拖慢。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from . import models

CHILDHOOD_END = 6.0
YOUTH_END = 14.0
TEEN_END = 15.0
CHILDHOOD_YEARS_PER_HOUR = 6.0       # 10 分钟 = 1 年
YOUTH_YEARS_PER_HOUR = 1.0           # 1 小时 = 1 年
BASE_YEARS_PER_HOUR = (60.0 / 90.0) / 24.0  # 原设定：60 游戏年 / 90 现实日
TEEN_YEARS_PER_HOUR = BASE_YEARS_PER_HOUR * 10.0  # 14–15 岁：原流速的 10 倍


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def accelerated_age(
    anchor_age: float,
    anchor_real: datetime,
    now: Optional[datetime] = None,
) -> float:
    """从锚点年龄起，按分段速率推进到 now。"""
    now = _aware(now or datetime.now(timezone.utc))
    start = _aware(anchor_real)
    assert now is not None and start is not None
    hours = max(0.0, (now - start).total_seconds() / 3600.0)
    age = max(0.0, float(anchor_age or 0.0))
    remaining = hours

    # 童年段
    if age < CHILDHOOD_END and remaining > 0:
        need = (CHILDHOOD_END - age) / CHILDHOOD_YEARS_PER_HOUR
        step = min(remaining, need)
        age += step * CHILDHOOD_YEARS_PER_HOUR
        remaining -= step
    # 少年段
    if age < YOUTH_END and remaining > 0:
        need = (YOUTH_END - age) / YOUTH_YEARS_PER_HOUR
        step = min(remaining, need)
        age += step * YOUTH_YEARS_PER_HOUR
        remaining -= step
    # 14–15 岁：原世界流速的 10 倍
    if age < TEEN_END and remaining > 0:
        need = (TEEN_END - age) / TEEN_YEARS_PER_HOUR
        step = min(remaining, need)
        age += step * TEEN_YEARS_PER_HOUR
        remaining -= step
    # 原设定
    if remaining > 0:
        age += remaining * BASE_YEARS_PER_HOUR
    return age


def reset_anchor(char: models.Character, age: Optional[float] = None) -> None:
    """显式人生推进（skip/卷/死亡）后重置锚点，避免再被自动加速重复计算。"""
    char.life_anchor_real_ts = models.utcnow()
    char.life_anchor_age_gy = float(age if age is not None else (char.age_gy or 0.0))


async def ensure_current_age(session, char: models.Character, now: Optional[datetime] = None) -> float:
    """按现实时间推进「此身年龄」，离线时间也算。

    - 0–6 岁：每 10 分钟现实时间 = 1 游戏年；
    - 6–14 岁：每 1 小时现实时间 = 1 游戏年；
    - 14–15 岁：原世界流速的 10 倍（约 3.6 现实小时 = 1 游戏年）；
    - 15 岁以后：恢复原世界流速（约 36 现实小时 = 1 游戏年）。
    锚点不因普通请求重置；因此玩家离线期间时间照常流逝，回来直接推进年龄。
    """
    if char is None or bool(getattr(char, "is_npc", False)):
        return float(getattr(char, "age_gy", 0.0) or 0.0)
    if char.life_anchor_real_ts is None or char.life_anchor_age_gy is None:
        reset_anchor(char, float(char.age_gy or 0.0))
    age = accelerated_age(
        float(char.life_anchor_age_gy or 0.0),
        _aware(char.life_anchor_real_ts) or datetime.now(timezone.utc),
        now,
    )
    new_age = round(max(0.0, age), 4)
    old_age = float(char.age_gy or 0.0)
    # 高并发只读请求会把同一角色的 age_gy 反复写回，造成 MySQL 行锁等待。
    # 微小推进不落库；下次请求/显式推进仍会更新。阈值远小于玩家可感知年龄。
    if abs(new_age - old_age) < 0.002:
        return old_age
    char.age_gy = new_age
    return float(char.age_gy)
