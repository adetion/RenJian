"""玩家市帖：同地挂出随身物，成交后移物、贝入卖家户。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, openworld
from .repositories import new_id


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def payload(row: models.WorldTradeListing, locale: str = "zh") -> Dict[str, Any]:
    meta = dict(row.meta or {})
    return {
        "listingId": row.id,
        "itemId": row.item_id,
        "itemName": row.item_name,
        "kind": meta.get("kind", "misc"),
        "condition": meta.get("condition", 1.0),
        "sellerCharacterId": row.seller_character_id,
        "sellerName": meta.get("sellerName", ""),
        "targetCharacterId": row.target_character_id,
        "targetName": meta.get("targetName", ""),
        "priceBei": round(float(row.price_bei or 0), 2),
        "state": row.state,
        "createdAt": _aware(row.created_at).isoformat() if _aware(row.created_at) else None,
    }


async def listings(
    session: AsyncSession, char: models.Character, game_seconds: int, *, include_mine: bool = False, limit: int = 40
) -> List[models.WorldTradeListing]:
    era = openworld.era_context(char, game_seconds)
    current = openworld.current_region(char, game_seconds)
    q = select(models.WorldTradeListing).where(
        models.WorldTradeListing.module_id == era["moduleId"],
        models.WorldTradeListing.region_id == current["regionId"],
        models.WorldTradeListing.state == "open",
    )
    if include_mine:
        q = q.where(models.WorldTradeListing.seller_character_id == char.id)
    else:
        q = q.where(models.WorldTradeListing.seller_character_id != char.id)
        q = q.where(or_(models.WorldTradeListing.target_character_id.is_(None), models.WorldTradeListing.target_character_id == char.id))
    return list((await session.execute(q.order_by(models.WorldTradeListing.created_at.desc()).limit(limit))).scalars().all())


async def my_listings(session: AsyncSession, char: models.Character) -> List[models.WorldTradeListing]:
    return list(
        (
            await session.execute(
                select(models.WorldTradeListing)
                .where(models.WorldTradeListing.seller_character_id == char.id)
                .order_by(models.WorldTradeListing.created_at.desc()).limit(40)
            )
        ).scalars().all()
    )


async def create_listing(
    session: AsyncSession,
    char: models.Character,
    *,
    item_id: str,
    price: float,
    game_seconds: int,
    target_character_id: Optional[str] = None,
) -> models.WorldTradeListing:
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    if float(char.age_gy or 0.0) < 16.0:
        raise ValueError("TOO_YOUNG")
    item = await session.get(models.Item, item_id)
    if item is None or item.character_id != char.id:
        raise ValueError("NO_ITEM")
    if str(item.kind or "") in ("money",):
        raise ValueError("MONEY_NOT_LISTED")
    existing = (
        await session.execute(
            select(models.WorldTradeListing).where(
                models.WorldTradeListing.item_id == item.id,
                models.WorldTradeListing.state == "open",
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ValueError("ALREADY_LISTED")
    target = None
    if target_character_id:
        target = await session.get(models.Character, target_character_id)
        if target is None or target.is_npc or target.id == char.id or target.life_state not in ("alive", "dying"):
            raise ValueError("BAD_TARGET")
        region_t = openworld.current_region(char, game_seconds)
        target_region = openworld.current_region(target, game_seconds)
        if target_region["regionId"] != region_t["regionId"]:
            raise ValueError("TARGET_REMOTE")
    price = round(max(0.1, min(1000.0, float(price))), 2)
    era = openworld.era_context(char, game_seconds)
    current = openworld.current_region(char, game_seconds)
    row = models.WorldTradeListing(
        id=new_id("wt"), module_id=era["moduleId"], region_id=current["regionId"],
        seller_character_id=char.id, item_id=item.id,
        item_name=item.name_zh or item.name_en or "旧物",
        price_bei=price, state="open", target_character_id=(target.id if target else None),
        meta={"kind": item.kind, "condition": float(item.condition or 1.0), "sellerName": char.name,
              "itemNameEn": item.name_en or "", "targetName": (target.name if target else "")},
    )
    session.add(row)
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="world.market.list",
        payload={"listingId": row.id, "itemId": item.id, "itemName": row.item_name, "priceBei": price},
        game_seconds=int(game_seconds),
    ))
    await session.flush()
    return row


async def buy_listing(
    session: AsyncSession, buyer: models.Character, listing_id: str, game_seconds: int
) -> Dict[str, Any]:
    if buyer.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    if float(buyer.age_gy or 0.0) < 16.0:
        raise ValueError("TOO_YOUNG")
    row = await session.get(models.WorldTradeListing, listing_id)
    if row is None or row.state != "open":
        raise ValueError("NO_LISTING")
    if row.seller_character_id == buyer.id:
        raise ValueError("OWN_LISTING")
    if row.target_character_id and row.target_character_id != buyer.id:
        raise ValueError("NOT_TARGET")
    seller = await session.get(models.Character, row.seller_character_id)
    item = await session.get(models.Item, row.item_id)
    if seller is None or seller.life_state not in ("alive", "dying") or item is None or item.character_id != seller.id:
        raise ValueError("LISTING_STALE")
    era = openworld.era_context(buyer, game_seconds)
    current = openworld.current_region(buyer, game_seconds)
    if row.module_id != era["moduleId"] or row.region_id != current["regionId"]:
        raise ValueError("REMOTE")
    buyer_house = await session.get(models.Household, buyer.household_id) if buyer.household_id else None
    seller_house = await session.get(models.Household, seller.household_id) if seller.household_id else None
    if buyer_house is None or seller_house is None:
        raise ValueError("NO_HOUSEHOLD")
    price = round(float(row.price_bei or 0), 2)
    if float(buyer_house.wealth_bei or 0.0) < price:
        raise ValueError("NO_MONEY")
    buyer_house.wealth_bei = round(float(buyer_house.wealth_bei or 0.0) - price, 2)
    seller_house.wealth_bei = round(float(seller_house.wealth_bei or 0.0) + price, 2)
    item.character_id = buyer.id
    item.provenance = "{}所售".format(seller.name)
    item.story = "{}在市上从{}手里买下{}。".format(buyer.name, seller.name, item.name_zh)
    meta = dict(item.meta or {})
    meta.setdefault("tradeHistory", []).append({
        "from": seller.id, "fromName": seller.name, "to": buyer.id, "toName": buyer.name,
        "priceBei": price, "gameSeconds": int(game_seconds),
    })
    item.meta = meta
    row.state = "sold"
    row.buyer_character_id = buyer.id
    row.sold_at = models.utcnow()
    session.add(models.Event(id=new_id("ev"), character_id=buyer.id, type="world.market.buy",
                             payload={"listingId": row.id, "itemId": item.id, "itemName": item.name_zh, "priceBei": price, "sellerId": seller.id},
                             game_seconds=int(game_seconds)))
    session.add(models.Event(id=new_id("ev"), character_id=seller.id, type="world.market.sold",
                             payload={"listingId": row.id, "itemId": item.id, "itemName": item.name_zh, "priceBei": price, "buyerId": buyer.id},
                             game_seconds=int(game_seconds)))
    await session.flush()
    return {
        "listingId": row.id, "itemId": item.id, "itemName": item.name_zh, "priceBei": price,
        "sellerName": seller.name, "buyerName": buyer.name,
        "message": "你以 {:.2f} 贝从{}手里买下{}。".format(price, seller.name, item.name_zh),
    }


async def cancel_listing(session: AsyncSession, char: models.Character, listing_id: str) -> models.WorldTradeListing:
    row = await session.get(models.WorldTradeListing, listing_id)
    if row is None or row.state != "open":
        raise ValueError("NO_LISTING")
    if row.seller_character_id != char.id:
        raise ValueError("NOT_OWNER")
    row.state = "cancelled"
    await session.flush()
    return row
