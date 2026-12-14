"""P2.19 市集买卖：贝为一般等价物。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import market as market_mod
from .. import models, openworld, protocol as social_protocol, timeline as timeline_mod
from ..repositories import new_id
from .. import festival_effects
from . import clock_labels, current_player_id, game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["market"])


class BuyIn(BaseModel):
    goodsId: str = Field(max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class SellIn(BaseModel):
    itemId: str = Field(max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


async def _ripple_price(session: AsyncSession, char: models.Character) -> float:
    """同地世界回声：藏水/囤粮/兵事等会推高或压低市价。"""
    try:
        from sqlalchemy import select

        rows = list(
            (
                await session.execute(
                    select(models.WorldRipple)
                    .where(models.WorldRipple.place_id == char.location_id)
                    .order_by(models.WorldRipple.created_at.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        return round(sum(float((r.effects or {}).get("price", 0.0)) for r in rows), 3)
    except Exception:
        return 0.0


async def _local_factor(session: AsyncSession, char: models.Character, gs: int) -> dict:
    """区域丰歉/治安进入市价：同一件货在不同都邑不同价。"""
    try:
        from .. import openworld
        era = openworld.era_context(char, gs)
        region = openworld.current_region(char, gs)
        season_id = await openworld.active_season_id(session)
        state = await openworld._region_state(session, season_id, era, region["regionId"])
        prosperity = float(state.prosperity or 0.5)
        security = float(state.security or 0.5)
        factor = 1.0 + (0.5 - prosperity) * 0.35 + (0.5 - security) * 0.2
        factor = round(max(0.7, min(1.4, factor)), 3)
        return {"localFactor": factor, "regionId": region["regionId"], "regionName": region["nameZh"],
                "prosperity": round(prosperity, 2), "security": round(security, 2)}
    except Exception:
        return {"localFactor": 1.0, "regionId": char.location_id, "regionName": "", "prosperity": 0.5, "security": 0.5}


def _module_id(char: models.Character, gs: int) -> str:
    try:
        return str(openworld.era_context(char, gs).get("moduleId") or "")
    except Exception:
        return ""


def _region_id(char: models.Character, gs: int) -> str:
    try:
        return str(openworld.current_region(char, gs).get("regionId") or "")
    except Exception:
        return ""


async def _era(gs: int) -> str:
    from jiazu_kernel.calendar import era_tag_of

    return era_tag_of(gs)


@router.get("/v1/market")
async def market(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canMarket"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("market", "年幼，不能独自入市。"))
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    fest = festival_effects.current(gs, locale)
    if fest and not fest.get("marketOpen"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="今日{}，市集闭市。".format(fest.get("label") or "腊祭"))
    era = await _era(gs)
    module_id = _module_id(char, gs)
    region_id = _region_id(char, gs)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    ripple_price = await _ripple_price(session, char)
    local = await _local_factor(session, char, gs)
    return {
        "eraTag": era,
        "moduleId": module_id,
        "regionId": region_id,
        "wealthBei": round(float(household.wealth_bei or 0.0), 2) if household else 0.0,
        "priceFactor": round(market_mod.price_factor(gs) * (1.0 + ripple_price) * local["localFactor"], 3),
        "ripplePrice": ripple_price,
        "localFactor": local["localFactor"],
        "region": local,
        "marketState": market_mod.harvest_label(gs),
        "festival": fest,
        "goods": [
            {
                **g,
                "price": round(float(g["price"]) * local["localFactor"], 2),
                "name": market_mod.good_name(g, locale),
                "nameEn": market_mod.good_name(g, "en"),
            }
            for g in market_mod.priced_goods(era, gs, module_id, region_id)
        ],
    }


@router.post("/v1/market/buy")
async def buy(
    body: BuyIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canMarket"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("market", "年幼，不能独自入市。"))
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    fest = festival_effects.current(gs, body.locale)
    if fest and not fest.get("marketOpen"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="今日{}，市集闭市。".format(fest.get("label") or "腊祭"))
    era = await _era(gs)
    goods = market_mod.find_goods(era, body.goodsId, _module_id(char, gs), _region_id(char, gs))
    if goods is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="市中无此货")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无户可支钱")
    local = await _local_factor(session, char, gs)
    factor = round(market_mod.price_factor(gs) * (1.0 + await _ripple_price(session, char)) * local["localFactor"], 3)
    price = round(float(goods["price"]) * factor, 2)
    if float(household.wealth_bei or 0.0) < price:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="钱不够")
    household.wealth_bei = round(float(household.wealth_bei or 0.0) - price, 2)
    item = models.Item(
        id=new_id("it"),
        character_id=char.id,
        name_zh=str(goods["name"]),
        name_en=str(goods.get("name", "")),
        kind=str(goods.get("kind", "misc")),
        qty=1,
        era_tag=era,
        source="market",
    )
    session.add(item)
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="market.bought",
            payload={"goodsId": body.goodsId, "name": goods["name"], "price": price},
            game_seconds=gs,
        )
    )
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="market", source_id=body.goodsId, code="market.buy", domain="wealth", zh="你在市上花{}贝买下{}。这次买卖会改变家里的用度。".format(price, goods["name"]), en="You bought {} for {} bei.".format(goods["name"], price), severity=0.25, due_in_days=5, effects={"memory": "你在市上买过{}。".format(goods["name"])}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {
        "itemId": item.id,
        "name": goods["name"],
        "price": price,
        "priceFactor": factor,
        "localFactor": local["localFactor"],
        "region": local,
        "wealthBei": household.wealth_bei,
        "message": (
            "You paid {} bei for {}.".format(price, market_mod.good_name(goods, "en"))
            if body.locale == "en"
            else "你花了 {} 贝，买下{}。".format(price, goods["name"])
        ),
        "worldClock": clock_labels(gs),
    }


@router.post("/v1/market/sell")
async def sell(
    body: SellIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canMarket"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("market", "年幼，不能独自入市。"))
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    fest = festival_effects.current(gs, body.locale)
    if fest and not fest.get("marketOpen"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="今日{}，市集闭市。".format(fest.get("label") or "腊祭"))
    item = await session.get(models.Item, body.itemId)
    if item is None or item.character_id != char.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此物不在你行囊中")
    goods = market_mod.find_goods_any(item.name_zh)
    if goods is None:
        goods = market_mod.find_goods(item.era_tag or "pre_qin", item.name_zh)
    local = await _local_factor(session, char, gs)
    factor = round(market_mod.price_factor(gs) * (1.0 + await _ripple_price(session, char)) * local["localFactor"], 3)
    price = round(float(goods["price"]) * factor, 2) if goods else 1.0
    payout = round(price * 0.5, 2)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is not None:
        household.wealth_bei = round(float(household.wealth_bei or 0.0) + payout, 2)
    await session.delete(item)
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="market.sold",
            payload={"itemName": item.name_zh, "payout": payout},
            game_seconds=gs,
        )
    )
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="market", source_id=body.itemId, code="market.sell", domain="wealth", zh="你卖掉{}，得{}贝。家里少了这件东西。".format(item.name_zh, payout), en="You sold {} for {} bei.".format(item.name_zh, payout), severity=0.2, due_in_days=4, effects={"memory": "你卖过{}。".format(item.name_zh)}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {
        "payout": payout,
        "message": (
            "You sold {} for {} bei.".format(item.name_en or item.name_zh, payout)
            if body.locale == "en"
            else "你卖了{}，得 {} 贝。".format(item.name_zh, payout)
        ),
        "worldClock": clock_labels(gs),
    }
