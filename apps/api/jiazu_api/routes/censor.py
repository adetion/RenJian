"""监察/言路 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import censor as censor_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["censor"])


class CensorIn(BaseModel):
    kind: str = Field(default="corruption", pattern="^(corruption|local_abuse|policy)$")
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/censor")
async def get_censor(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await censor_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/censor/remonstrate")
async def remonstrate(
    body: CensorIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await censor_mod.remonstrate(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.kind, body.locale)
    except ValueError as exc:
        mapping = {"NOT_ELIGIBLE": "尚无官身或本期已上疏。", "BAD_KIND": "此疏不可上。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法上疏"))
    await session.commit()
    return data
