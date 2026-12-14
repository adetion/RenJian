"""礼制/节庆 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, ritual as ritual_mod, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["ritual"])


class RitualIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/ritual")
async def get_ritual(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await ritual_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/ritual/perform")
async def perform(
    body: RitualIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await ritual_mod.perform(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"NOT_ELIGIBLE": "此刻不能行礼。", "NO_HOUSEHOLD": "无户可行礼。", "NOT_ENOUGH": "家产不足，备不起祭品。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法行礼"))
    await session.commit()
    return data
