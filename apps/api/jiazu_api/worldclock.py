"""世界钟（持久化基座 + 计算）。

世界历：现实秒 × WORLD_RATE_GD_PER_SECOND → 游戏秒。
存储：world_state 表只存「基准游戏秒 + 基准真实时刻」，真实时间自然流逝；
重启后由 db.init_db() 重新装载，不归零。冻结/推进由 skip/die/岁月如流写入新基准。
"""

from __future__ import annotations

import datetime as _dt
from typing import Optional

from .config import settings

GAME_SECONDS_PER_YEAR = 31_556_952  # 365.2425 * 86400
OPENING_GAME_SECONDS = 4 * GAME_SECONDS_PER_YEAR  # 开局 = 成王初年（gy 4）

_BASE_GS: Optional[int] = None
_BASE_TS: Optional[_dt.datetime] = None
_GENERATION: int = 1
_VOLUME_ID: Optional[str] = None


def utcnow() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def world_rate_gd_per_second() -> float:
    try:
        from jiazu_kernel import balance  # type: ignore

        return float(balance.WORLD_RATE_GD_PER_SECOND)
    except Exception:
        return 60.0 * 365.2425 / (90.0 * 24.0) / 3600.0


def configure(
    base_game_seconds: int,
    base_real_ts: _dt.datetime,
    generation: int = 1,
    volume_id: Optional[str] = None,
) -> None:
    global _BASE_GS, _BASE_TS, _GENERATION, _VOLUME_ID
    _BASE_GS = int(base_game_seconds)
    if base_real_ts.tzinfo is None:
        base_real_ts = base_real_ts.replace(tzinfo=_dt.timezone.utc)
    _BASE_TS = base_real_ts
    _GENERATION = int(generation)
    _VOLUME_ID = volume_id


def base() -> tuple[int, _dt.datetime]:
    """返回 (基准游戏秒, 基准真实时刻)；未配置时用进程启动时刻。"""
    global _BASE_GS, _BASE_TS
    if _BASE_GS is None or _BASE_TS is None:
        configure(OPENING_GAME_SECONDS, utcnow())
    assert _BASE_GS is not None and _BASE_TS is not None
    return _BASE_GS, _BASE_TS


def now() -> int:
    base_gs, base_ts = base()
    elapsed = max(0.0, (utcnow() - base_ts).total_seconds())
    return int(base_gs + elapsed * world_rate_gd_per_second() * 86_400.0)


def generation() -> int:
    return _GENERATION


def volume_id() -> Optional[str]:
    return _VOLUME_ID


def snapshot() -> dict:
    base_gs, base_ts = base()
    return {
        "baseGameSeconds": base_gs,
        "baseRealTs": base_ts.isoformat(),
        "clockGeneration": _GENERATION,
        "volumeId": _VOLUME_ID,
        "rateWorldGdPerHour": world_rate_gd_per_second() * 3600.0,
        "currentGameSeconds": now(),
        "lifeTargetRealDays": 90,
    }
