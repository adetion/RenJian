"""每日家书、每周族议、每月回望。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import timeline as timeline_mod, models, retention as mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["retention"])


class CouncilIn(BaseModel):
    optionId: str = Field(min_length=1, max_length=24)


@router.get("/v1/retention")
async def get_retention(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    letter = await mod.ensure_daily_letter(session, char, gs)
    weekly = await mod.weekly_state(session, char)
    monthly = await mod.monthly_state(session, char, gs)
    await session.commit()
    return {
        "letter": (
            {"letterId": letter.id, "sender": letter.sender_label, "body": letter.body, "read": bool(letter.read)}
            if letter else None
        ),
        "weekly": weekly,
        "monthly": monthly,
    }


@router.post("/v1/retention/weekly/choose")
async def choose_council(
    body: CouncilIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await mod.weekly_choose(session, char, body.optionId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="本周没有这项族议。")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="retention", source_id=body.optionId, code="retention.council", domain="family", zh="你本周的族议选择是「{}」。家人会记住你的立场。".format(body.optionId), en="You chose a weekly council option.", severity=0.3, due_in_days=7, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data


@router.post("/v1/retention/letter/read")
async def read_letter(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    from sqlalchemy import select

    rows = list(
        (
            await session.execute(
                select(models.Letter).where(models.Letter.to_character_id == char.id, models.Letter.read.is_(False))
            )
        )
        .scalars()
        .all()
    )
    for letter in rows:
        letter.read = True
    if rows:
        try:
            from .. import causality
            await causality.record_major(session, char, source_kind="letter", source_id=rows[0].id, code="letter.read", domain="relationship", zh="你拆读了家中来信；信里的消息会留在心里。", en="You read a letter from home.", severity=0.15, due_in_days=3, effects={"memory": "你读了一封家书。"}, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
        except Exception: pass
    await session.commit()
    return {"read": len(rows)}
