"""商队跨地贸易：低买高卖、行路风险、货品承载。"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import activity, festival_effects, locations, models, market, stages
from .repositories import new_id

CAPACITY = 20
GS_DAY = 86_400
GS_YEAR = 31_556_952

# 各地擅产与收购价；价格不做精密均衡，只保证“产地贱、外地贵”的方向。
GOODS: Dict[str, Dict[str, Any]] = {
    "millet": {"zh": "粟", "en": "millet", "kind": "food", "base": 1.0},
    "hemp": {"zh": "麻布", "en": "hemp cloth", "kind": "cloth", "base": 3.0},
    "pottery": {"zh": "陶罐", "en": "pottery", "kind": "tool", "base": 2.0},
    "salt": {"zh": "盐", "en": "salt", "kind": "food", "base": 2.0},
    "bronze": {"zh": "青铜", "en": "bronze", "kind": "tool", "base": 6.0},
    "silk": {"zh": "丝", "en": "silk", "kind": "cloth", "base": 8.0},
    "lacquer": {"zh": "漆", "en": "lacquer", "kind": "tool", "base": 4.0},
    "fish": {"zh": "鱼", "en": "fish", "kind": "food", "base": 2.0},
    "horse": {"zh": "马", "en": "horse", "kind": "horse", "base": 12.0},
    "weapon": {"zh": "戎器", "en": "weapon", "kind": "weapon", "base": 7.0},
}

LOCAL_GOODS = {
    "li_feng": ["millet", "hemp", "pottery"],
    "hao_jing": ["bronze", "silk", "salt"],
    "luo_yi": ["lacquer", "millet", "pottery"],
    "qi_yingqiu": ["salt", "fish", "hemp"],
    "lu_qufu": ["silk", "millet"],
    "jin_tang": ["horse", "weapon", "salt"],
}

# 地区偏好：某地对外来货的需求越高，卖价越高
DEMAND = {
    "li_feng": {"salt": 1.25, "bronze": 1.2, "fish": 1.1},
    "hao_jing": {"millet": 1.25, "hemp": 1.15, "horse": 1.3},
    "luo_yi": {"salt": 1.15, "silk": 1.2, "bronze": 1.15},
    "qi_yingqiu": {"silk": 1.3, "millet": 1.2, "bronze": 1.2},
    "lu_qufu": {"salt": 1.2, "horse": 1.25, "bronze": 1.15},
    "jin_tang": {"silk": 1.3, "millet": 1.15, "salt": 1.2},
}


def _price(location_id: str, gid: str, side: str) -> float:
    base = float(GOODS[gid]["base"])
    local = gid in LOCAL_GOODS.get(location_id, [])
    demand = float(DEMAND.get(location_id, {}).get(gid, 1.0))
    if side == "buy":
        factor = 0.9 if local else 1.0
    else:
        factor = 0.8 if local else 1.0
    return round(base * factor * demand, 2)


def goods_at(location_id: str) -> List[Dict[str, Any]]:
    ids = list(dict.fromkeys(LOCAL_GOODS.get(location_id, []) + list(GOODS.keys())))
    return [
        {
            "goodsId": gid,
            "name": GOODS[gid]["zh"],
            "nameEn": GOODS[gid]["en"],
            "kind": GOODS[gid]["kind"],
            "buy": _price(location_id, gid, "buy"),
            "sell": _price(location_id, gid, "sell"),
        }
        for gid in ids
    ]


async def state(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    items = list(
        (
            await session.execute(
                select(models.Item).where(models.Item.character_id == char.id).where(models.Item.source == "caravan")
            )
        )
        .scalars()
        .all()
    )
    carried = sum(int(i.qty or 1) for i in items)
    fest = festival_effects.current(gs, locale)
    return {
        "locationId": char.location_id,
        "location": locations.location_label(char.location_id, locale),
        "capitalBei": round(float(getattr(household, "wealth_bei", 0) or 0), 2),
        "capacity": CAPACITY,
        "carried": carried,
        "goods": goods_at(char.location_id),
        "neighbors": [
            {"locationId": n, "name": locations.location_label(n, locale), "risk": 0.12, "days": 1}
            for n in locations.neighbors_of(char.location_id)
        ],
        "items": [
            {"itemId": i.id, "name": i.name_zh if not en else i.name_en, "qty": int(i.qty or 1), "goodsId": (i.meta or {}).get("goodsId")}
            for i in items
        ],
        "festival": fest,
        "marketOpen": (fest or {}).get("marketOpen", True),
        "note": "商队只做可验证的买卖；行路有风险，货会损耗。" if not en else "The caravan only buys and sells; roads carry risk and goods can be damaged.",
    }


async def buy(session: AsyncSession, char: models.Character, goods_id: str, qty: int, gs: int, locale: str = "zh") -> Dict[str, Any]:
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    fest = festival_effects.current(gs)
    if fest and not fest.get("marketOpen"):
        raise ValueError("MARKET_CLOSED")
    if goods_id not in GOODS or qty <= 0 or qty > 20:
        raise ValueError("BAD_ORDER")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    items = list((await session.execute(select(models.Item).where(models.Item.character_id == char.id).where(models.Item.source == "caravan"))).scalars().all())
    if sum(int(i.qty or 1) for i in items) + qty > CAPACITY:
        raise ValueError("CAPACITY")
    price = round(_price(char.location_id, goods_id, "buy") * qty, 2)
    if float(household.wealth_bei or 0) < price:
        raise ValueError("NOT_ENOUGH")
    household.wealth_bei = round(float(household.wealth_bei or 0) - price, 2)
    item = next((i for i in items if (i.meta or {}).get("goodsId") == goods_id), None)
    if item is not None:
        item.qty = int(item.qty or 1) + qty
    else:
        item = models.Item(
            id=new_id("it"), character_id=char.id,
            name_zh=GOODS[goods_id]["zh"], name_en=GOODS[goods_id]["en"], kind=GOODS[goods_id]["kind"],
            qty=qty, era_tag=stages.era_tag_for_year(int(gs) // GS_YEAR), source="caravan", provenance="{}商队购入".format(locations.location_label(char.location_id, "zh")),
            story="你从{}的市上收来这批货，准备往别处卖。".format(locations.location_label(char.location_id, "zh")),
            condition=1.0, meta={"goodsId": goods_id, "boughtAt": char.location_id, "buyPrice": price / qty},
        )
        session.add(item)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="trade.bought", payload={"goodsId": goods_id, "qty": qty, "price": price}, game_seconds=int(gs)))
    return {"goodsId": goods_id, "qty": qty, "price": price, "message": "你收下{}件{}，付贝{}。".format(qty, GOODS[goods_id]["zh"], price)}


async def travel(session: AsyncSession, char: models.Character, to_id: str, gs: int, locale: str = "zh") -> Dict[str, Any]:
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    if to_id not in locations.neighbors_of(char.location_id):
        raise ValueError("NOT_ADJACENT")
    old = char.location_id
    char.location_id = to_id
    activity.advance(char, {"id": "caravan_travel", "timeCost": 6 * 3600}, gs)
    # 行路风险：确定性，按角色+时间；最多损一成货
    seed = hashlib.sha256("{}:{}:{}".format(char.id, gs, to_id).encode()).hexdigest()
    risk = int(seed[:8], 16) % 100
    goods = list((await session.execute(select(models.Item).where(models.Item.character_id == char.id).where(models.Item.source == "caravan"))).scalars().all())
    lost = 0
    if risk < 18 and goods:
        damaged = goods[risk % len(goods)]
        lost = max(0, int(damaged.qty or 1) // 4)
        if lost:
            damaged.qty = int(damaged.qty or 1) - lost
            damaged.story = (damaged.story or "") + " 路上受了潮，损了{}件。".format(lost)
            if damaged.qty <= 0:
                await session.delete(damaged)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="trade.travel",
                             payload={"from": old, "to": to_id, "lost": lost, "risk": risk}, game_seconds=int(gs)))
    return {
        "from": old, "locationId": to_id,
        "location": locations.location_label(to_id, locale),
        "lost": lost,
        "message": "你押着货往{}去。{}".format(locations.location_label(to_id, locale), "路上损失了{}件货。".format(lost) if lost else "一路无大事。"),
    }


async def sell(session: AsyncSession, char: models.Character, item_id: str, qty: int, gs: int, locale: str = "zh") -> Dict[str, Any]:
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    fest = festival_effects.current(gs)
    if fest and not fest.get("marketOpen"):
        raise ValueError("MARKET_CLOSED")
    item = await session.get(models.Item, item_id)
    if item is None or item.character_id != char.id or item.source != "caravan":
        raise ValueError("NO_ITEM")
    qty = max(1, min(int(qty), int(item.qty or 1)))
    gid = str((item.meta or {}).get("goodsId") or "")
    if gid not in GOODS:
        raise ValueError("NO_ITEM")
    price = round(_price(char.location_id, gid, "sell") * qty, 2)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is not None:
        household.wealth_bei = round(float(household.wealth_bei or 0) + price, 2)
    item.qty = int(item.qty or 1) - qty
    if item.qty <= 0:
        await session.delete(item)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="trade.sold",
                             payload={"goodsId": gid, "qty": qty, "price": price, "at": char.location_id}, game_seconds=int(gs)))
    return {"goodsId": gid, "qty": qty, "price": price, "message": "你卖出{}件{}，得贝{}。".format(qty, GOODS[gid]["zh"], price)}
