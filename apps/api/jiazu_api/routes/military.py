"""军制/军饷/巡防 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import military as military_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["military"])


class MilitaryIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/military")
async def get_military(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await military_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/military/pay")
async def collect_pay(
    body: MilitaryIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await military_mod.collect_pay(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"NOT_SERVING": "尚未服役。", "ALREADY_PAID": "本期军饷已领。", "NO_HOUSEHOLD": "无户可领。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法领饷"))
    await session.commit()
    return data


@router.post("/v1/military/patrol")
async def patrol(
    body: MilitaryIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await military_mod.patrol(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚未服役，不能巡防。")
    await session.commit()
    return data
