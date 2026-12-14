"""水运/船帮 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, shipping as shipping_mod, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["shipping"])


class ShippingIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class SendIn(BaseModel):
    target: str = Field(min_length=1, max_length=32)
    amount: float = Field(gt=0, le=1000)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/shipping")
async def get_shipping(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await shipping_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/shipping/send")
async def send(
    body: SendIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await shipping_mod.send(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.target, body.amount, body.locale)
    except ValueError as exc:
        mapping = {"BUSY": "已有船在外。", "BAD_ROUTE": "此处无水路可达。", "BAD_AMOUNT": "本钱不足或数目不对。", "NO_HOUSEHOLD": "无户可支。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法发船"))
    await session.commit()
    return data


@router.post("/v1/shipping/collect")
async def collect(
    body: ShippingIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await shipping_mod.collect(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"NO_SHIP": "没有在外的船。", "NOT_READY": "船尚未回来。", "NO_HOUSEHOLD": "无户可收。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法收账"))
    await session.commit()
    return data
