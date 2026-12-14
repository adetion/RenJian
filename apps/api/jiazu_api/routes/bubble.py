"""时泡与时间债（P0.3）：入戏定帧 → 结束结算 debt = 世界历增量 − 场景历增量。

- ``POST /v1/bubble/start``  开始一次时泡（同一角色同时只能有一个）
- ``POST /v1/bubble/end``    结束并结算时间债（游戏日）
- ``GET  /v1/bubble/quota``  今日剩余额度（6 现实小时/现实日）

说明：世界钟照常走；时泡只冻结「参与者的人生历与场景时钟」的叙事口径，
差额以岁月蒙太奇摘要偿还，不改变年龄（见 docs/00 C2、docs/16 §2）。
"""

from __future__ import annotations

import datetime as _dt
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, worldclock
from ..config import settings
from ..repositories import new_id
from . import character_summary, clock_labels, current_player_id, game_seconds_now, get_db, require_character

router = APIRouter(tags=["bubble"])

QUOTA_REAL_HOURS = 6.0


def _utcnow() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def _aware(value: _dt.datetime | None) -> _dt.datetime | None:
    """SQLite 会丢 tzinfo；统一按 UTC 处理，避免 aware/naive 相减报错。"""
    if value is None:
        return None
    return value if value.tzinfo is not None else value.replace(tzinfo=_dt.timezone.utc)


def _time_debt_game_days(real_seconds: float) -> float:
    try:
        from jiazu_kernel.clock import Clock  # type: ignore

        return float(Clock().time_debt(real_seconds).game_days)
    except Exception:
        # 兜底：世界-场景 = (10.146 - 1) 游戏日/现实小时
        return max(0.0, real_seconds / 3600.0 * 9.1456)


async def _used_real_hours_today(session: AsyncSession, player_id: str) -> float:
    since = _utcnow() - _dt.timedelta(hours=24)
    stmt = select(models.BubbleSession).where(
        models.BubbleSession.player_id == player_id,
        models.BubbleSession.ended_real_ts.is_not(None),
        models.BubbleSession.ended_real_ts >= since,
    )
    rows = list((await session.execute(stmt)).scalars().all())
    total = 0.0
    for row in rows:
        started = _aware(row.started_real_ts)
        ended = _aware(row.ended_real_ts)
        if started and ended:
            total += max(0.0, (ended - started).total_seconds())
    return total / 3600.0


async def _open_bubble(session: AsyncSession, player_id: str) -> Optional[models.BubbleSession]:
    stmt = (
        select(models.BubbleSession)
        .where(models.BubbleSession.player_id == player_id, models.BubbleSession.ended_real_ts.is_(None))
        .order_by(models.BubbleSession.started_real_ts.desc())
        .limit(1)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


class BubbleStartIn(BaseModel):
    kind: str = Field(default="scene", max_length=24)


@router.get("/v1/bubble/quota")
async def bubble_quota(
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> dict:
    used = await _used_real_hours_today(session, player_id)
    return {
        "quotaRealHoursPerDay": QUOTA_REAL_HOURS,
        "usedRealHours": round(used, 3),
        "remainingRealHours": round(max(0.0, QUOTA_REAL_HOURS - used), 3),
        "openBubble": bool(await _open_bubble(session, player_id)),
    }


@router.post("/v1/bubble/start")
async def bubble_start(
    body: BubbleStartIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if char.life_state not in ("alive", "dying"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此生已终，无法入戏")
    if await _open_bubble(session, player_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="已有一个未结束的时泡")
    used = await _used_real_hours_today(session, player_id)
    if used >= QUOTA_REAL_HOURS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="今日入戏额度已用完（6 现实小时），场景将降级为快速叙事",
        )
    gs = game_seconds_now()
    bubble = models.BubbleSession(
        id=new_id("bb"),
        player_id=player_id,
        character_id=char.id,
        kind=body.kind,
        started_real_ts=_utcnow(),
        world_game_seconds_at_start=gs,
    )
    session.add(bubble)
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="bubble", source_id=bubble.id, code="bubble.start", domain="inner", zh="你入戏了。此身暂时停在原处，世界仍在走。", en="You entered a scene bubble.", severity=0.1, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {
        "bubbleId": bubble.id,
        "kind": bubble.kind,
        "startedRealTs": bubble.started_real_ts.isoformat(),
        "worldClock": _clock_payload(gs),
        "quota": {
            "quotaRealHoursPerDay": QUOTA_REAL_HOURS,
            "usedRealHours": round(used, 3),
            "remainingRealHours": round(QUOTA_REAL_HOURS - used, 3),
        },
    }


class BubbleEndIn(BaseModel):
    bubbleId: str


@router.post("/v1/bubble/end")
async def bubble_end(
    body: BubbleEndIn,
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> dict:
    bubble = await session.get(models.BubbleSession, body.bubbleId)
    if bubble is None or bubble.player_id != player_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="时泡不存在")
    if bubble.ended_real_ts is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="时泡已结束")
    now_ts = _utcnow()
    started = _aware(bubble.started_real_ts) or now_ts
    duration = max(0.0, (now_ts - started).total_seconds())
    gs_end = game_seconds_now()
    debt_days = _time_debt_game_days(duration)
    bubble.ended_real_ts = now_ts
    bubble.world_game_seconds_at_end = gs_end
    bubble.debt_game_seconds = int(round(debt_days * 86_400.0))

    if duration >= 60:
        summary = "你入戏的这 {} 现实分钟里，世界已过了约 {:.1f} 个游戏日。".format(
            int(duration // 60), debt_days
        )
    else:
        summary = "这一场很短。世界只过去了一小会儿。"
    try:
        from .. import causality
        actor = await session.get(models.Character, bubble.character_id)
        if actor is not None:
            await causality.record_major(session, actor, source_kind="bubble", source_id=bubble.id, code="bubble.end", domain="inner", zh="时泡结束：你入戏{}分钟，世界已过去约{:.1f}日。".format(int(duration // 60), debt_days), en="The scene bubble ended.", severity=0.15, game_seconds=gs_end)
    except Exception: pass
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=bubble.character_id,
            type="bubble.settled",
            payload={
                "bubbleId": bubble.id,
                "durationRealSeconds": int(duration),
                "debtGameDays": round(debt_days, 4),
            },
            game_seconds=gs_end,
        )
    )
    await session.commit()
    return {
        "bubbleId": bubble.id,
        "durationRealSeconds": int(duration),
        "debtGameDays": round(debt_days, 4),
        "debtGameSeconds": bubble.debt_game_seconds,
        "montage": summary,
        "worldClock": _clock_payload(gs_end),
    }


def _clock_payload(gs: int) -> dict:
    payload = dict(clock_labels(gs))
    payload.update(worldclock.snapshot())
    return payload
