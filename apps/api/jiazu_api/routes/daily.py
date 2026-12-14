"""今日三事与命途抉择 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import timeline as timeline_mod, daily as daily_mod, fate as fate_mod, models
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["daily"])


class ChoiceIn(BaseModel):
    optionId: str = Field(min_length=1, max_length=24)


@router.get("/v1/daily")
async def get_daily(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return daily_mod.state(char)


@router.get("/v1/fate")
async def get_fate(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    data = fate_mod.state(char)
    await session.commit()
    return data


@router.post("/v1/fate/choose")
async def choose_fate(
    body: ChoiceIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await fate_mod.choose(session, char, body.optionId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此刻没有这个抉择。")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="fate", source_id=body.optionId, code="fate.choose", domain="inner", zh="你在命途上选了「{}」。".format(body.optionId), en="You chose a fate option.", severity=0.5, due_in_days=30, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data
