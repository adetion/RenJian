"""商队贸易 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import caravan_expedition as caravan_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["caravan"])


class CaravanIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class SendIn(BaseModel):
    target: str = Field(min_length=1, max_length=32)
    amount: float = Field(gt=0, le=500)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/caravan")
async def get_caravan(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await caravan_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/caravan/send")
async def send(
    body: SendIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await caravan_mod.send(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.target, body.amount, body.locale)
    except ValueError as exc:
        mapping = {"BUSY": "已有商队在外。", "BAD_ROUTE": "此路不通。", "BAD_AMOUNT": "本钱不足或数目不对。", "NO_HOUSEHOLD": "无户可支。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法派出商队"))
    await session.commit()
    return data


@router.post("/v1/caravan/collect")
async def collect(
    body: CaravanIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await caravan_mod.collect(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"NO_CARAVAN": "没有在外的商队。", "NOT_READY": "商队尚未返回。", "NO_HOUSEHOLD": "无户可收。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法收账"))
    await session.commit()
    return data
