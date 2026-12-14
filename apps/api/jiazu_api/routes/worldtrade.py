"""玩家市帖 API。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, worldtrade
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["worldtrade"])


class ListIn(BaseModel):
    itemId: str = Field(min_length=1, max_length=32)
    price: float = Field(default=1.0, gt=0, le=1000)
    targetCharacterId: Optional[str] = Field(default=None, max_length=32)


@router.get("/v1/world/market/listings")
async def market_listings(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    rows = await worldtrade.listings(session, char, game_seconds_now())
    mine = await worldtrade.my_listings(session, char)
    return {
        "listings": [worldtrade.payload(r) for r in rows],
        "mine": [worldtrade.payload(r) for r in mine],
    }


@router.post("/v1/world/market/listings")
async def create_listing(
    body: ListIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        row = await worldtrade.create_listing(session, char, item_id=body.itemId, price=body.price, game_seconds=game_seconds_now(), target_character_id=body.targetCharacterId)
    except ValueError as exc:
        mapping = {
            "DEAD": "此生已终", "TOO_YOUNG": "年少，不能独立交易", "NO_ITEM": "行囊里没有此物",
            "MONEY_NOT_LISTED": "钱贝不能挂市", "ALREADY_LISTED": "此物已在市上",
            "BAD_TARGET": "定向之人不可交易", "TARGET_REMOTE": "定向之人不在同地",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法挂市"))
    await session.commit()
    return {"listing": worldtrade.payload(row), "message": "你把{}挂到了市上。".format(row.item_name)}


@router.post("/v1/world/market/listings/{listing_id}/buy")
async def buy_listing(
    listing_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await worldtrade.buy_listing(session, char, listing_id, game_seconds_now())
    except ValueError as exc:
        mapping = {
            "NO_LISTING": "此帖已不在", "OWN_LISTING": "不能买自己的东西",
            "LISTING_STALE": "卖主或货已不在", "REMOTE": "此市不在同地", "NOT_TARGET": "此帖是定向给别人的",
            "NO_MONEY": "家中贝不足", "NO_HOUSEHOLD": "无户可记账",
            "DEAD": "此生已终", "TOO_YOUNG": "年少，不能独立交易",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法成交"))
    await session.commit()
    return data


@router.post("/v1/world/market/listings/{listing_id}/cancel")
async def cancel_listing(
    listing_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        row = await worldtrade.cancel_listing(session, char, listing_id)
    except ValueError as exc:
        mapping = {"NO_LISTING": "此帖已不在", "NOT_OWNER": "不是你的市帖"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法撤帖"))
    await session.commit()
    return {"listingId": row.id, "state": row.state, "message": "你撤下了市帖。"}
