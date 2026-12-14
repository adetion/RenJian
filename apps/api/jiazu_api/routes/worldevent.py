"""天下大事 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, timeline as timeline_mod, worldevent as worldevent_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["world-event"])


class WorldEventIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")
    eventId: str = Field(default="", max_length=32)
    kind: str = Field(default="money", pattern="^(money|grain|labor)$")


@router.get("/v1/world/great-event")
async def get_great_event(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    await worldevent_mod.tick(session, char, gs)
    data = await worldevent_mod.current(session, char, gs, locale)
    await session.commit()
    return data


@router.get("/v1/world/great-event/leaderboard")
async def leaderboard(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await worldevent_mod.leaderboard(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/world/great-event/contribute")
async def contribute(
    body: WorldEventIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await worldevent_mod.contribute(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale, body.eventId, body.kind)
    except ValueError as exc:
        mapping = {"NO_SEASON": "赛季未开。", "RESOLVED": "此件大事已了。", "NO_HOUSEHOLD": "无户可出。", "NOT_ENOUGH": "家产不足。", "NOT_ENOUGH_GRAIN": "存粮不足。", "TOO_TIRED": "精力已尽，先歇一歇。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法出资"))
    await session.commit()
    return data
