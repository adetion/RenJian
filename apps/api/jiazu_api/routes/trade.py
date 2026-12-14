"""商队跨地贸易 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import caravan, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["trade"])


class BuyIn(BaseModel):
    goodsId: str = Field(min_length=1, max_length=24)
    qty: int = Field(default=1, ge=1, le=20)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class TravelIn(BaseModel):
    locationId: str = Field(min_length=1, max_length=24)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class SellIn(BaseModel):
    itemId: str = Field(min_length=1, max_length=32)
    qty: int = Field(default=1, ge=1, le=20)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/trade")
async def trade_state(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await caravan.state(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/trade/buy")
async def buy(
    body: BuyIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        result = await caravan.buy(session, char, body.goodsId, body.qty, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"TOO_YOUNG": "尚未成人，不能独立行商。", "MARKET_CLOSED": "今日节庆闭市。", "NOT_ENOUGH": "本钱不足。", "CAPACITY": "货担已满。", "BAD_ORDER": "货单不合。", "NO_HOUSEHOLD": "无户可支钱。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法进货"))
    try:
        from .. import causality
        gs = timeline_mod.scene_gs(char, game_seconds_now())
        await causality.record_major(session, char, source_kind="trade", source_id=body.goodsId, code="trade.buy", domain="wealth", zh="你进了一批{}。货担与市价从此相关。".format(body.goodsId), en="You bought caravan goods.", severity=0.3, due_in_days=7, effects={"memory": "你进过一批货。"}, game_seconds=gs)
    except Exception: pass
    try:
        from .. import causality
        gs = timeline_mod.scene_gs(char, game_seconds_now())
        await causality.record_major(session, char, source_kind="trade", source_id=body.itemId, code="trade.sell", domain="wealth", zh="你卖出一批货。家里的本钱与货担因此改变。", en="You sold caravan goods.", severity=0.25, due_in_days=5, effects={"memory": "你卖过一批货。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return result


@router.post("/v1/trade/travel")
async def travel(
    body: TravelIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        result = await caravan.travel(session, char, body.locationId, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"TOO_YOUNG": "尚未成人，不能押货远行。", "NOT_ADJACENT": "此地不相邻，商队不能一日可达。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法行商"))
    try:
        from .. import causality
        gs = timeline_mod.scene_gs(char, game_seconds_now())
        await causality.record_major(session, char, source_kind="trade", source_id=body.locationId, code="trade.travel", domain="travel", zh="你押货前往{}。路上会发生什么，会进入你的人生。".format(body.locationId), en="You traveled with goods.", severity=0.35, due_in_days=3, effects={"memory": "你押货走过一段路。"}, game_seconds=gs)
    except Exception: pass
    try:
        from .. import causality
        gs = timeline_mod.scene_gs(char, game_seconds_now())
        await causality.record_major(session, char, source_kind="trade", source_id=body.itemId, code="trade.sell", domain="wealth", zh="你卖出一批货。家里的本钱与货担因此改变。", en="You sold caravan goods.", severity=0.25, due_in_days=5, effects={"memory": "你卖过一批货。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return result


@router.post("/v1/trade/sell")
async def sell(
    body: SellIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        result = await caravan.sell(session, char, body.itemId, body.qty, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"TOO_YOUNG": "尚未成人，不能独立行商。", "MARKET_CLOSED": "今日节庆闭市。", "NO_ITEM": "货担中没有这件货。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法卖货"))
    try:
        from .. import causality
        gs = timeline_mod.scene_gs(char, game_seconds_now())
        await causality.record_major(session, char, source_kind="trade", source_id=body.itemId, code="trade.sell", domain="wealth", zh="你卖出一批货。家里的本钱与货担因此改变。", en="You sold caravan goods.", severity=0.25, due_in_days=5, effects={"memory": "你卖过一批货。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return result
