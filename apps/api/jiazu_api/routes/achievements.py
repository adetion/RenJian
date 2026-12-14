"""成就/称号 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import achievements as ach_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["achievements"])


class ClaimIn(BaseModel):
    id: str = Field(min_length=1, max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/achievements")
async def get_achievements(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await ach_mod.state(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/achievements/claim")
async def claim(
    body: ClaimIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await ach_mod.claim(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.id, body.locale)
    except ValueError as exc:
        mapping = {"NO_ACHIEVEMENT": "无此称号。", "NOT_CLAIMABLE": "条件未到或已领。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法领取"))
    await session.commit()
    return data
