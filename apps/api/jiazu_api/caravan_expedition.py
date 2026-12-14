"""商队：把贝换成货，走到邻地，数日后回来。风险与收益并存。"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_trade, locations, openworld, openworld_map, models
from .repositories import new_id

GS_DAY = 86_400
TRAVEL_DAYS = 3
MIN_AMOUNT = 3.0


async def _module_id(char: models.Character, gs: int) -> str:
    try:
        return str((openworld.era_context(char, int(gs)) or {}).get("moduleId") or "")
    except Exception:
        return ""


def _soc(char: models.Character) -> Dict[str, Any]:
    return dict((char.attributes or {}).get("society") or {})


def _save(char: models.Character, soc: Dict[str, Any]) -> None:
    attrs = dict(char.attributes or {})
    attrs["society"] = soc
    char.attributes = attrs


async def _route_info(session: AsyncSession, char: models.Character, gs: int, target_id: str) -> Dict[str, Any]:
    era = openworld.era_context(char, int(gs))
    season_id = await openworld.active_season_id(session)
    node = openworld_map.get_region(target_id)
    if node is None:
        return {}
    profile = openworld_map.region_profile(node)
    try:
        state = await openworld._region_state(session, season_id, era, target_id)
        prosperity = float(state.prosperity or 0.5)
        security = float(state.security or 0.5)
    except Exception:
        prosperity, security = 0.5, 0.5
    return {
        "regionId": target_id,
        "name": node.get("nameZh"),
        "terrain": profile["terrainZh"],
        "prosperity": round(prosperity, 2),
        "security": round(security, 2),
        "risk": round(max(0.05, min(0.45, 0.45 - security * 0.4)), 2),
    }


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    system = era_trade.for_module(await _module_id(char, gs))
    soc = _soc(char)
    pending = dict(soc.get("caravan") or {}) if isinstance(soc.get("caravan"), dict) else {}
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    wealth = round(float(getattr(household, "wealth_bei", 0) or 0), 2) if household is not None else 0.0
    region = openworld.current_region(char, int(gs))
    routes: List[Dict[str, Any]] = []
    for nid in locations.neighbors_of(str(region.get("regionId") or "")):
        info = await _route_info(session, char, gs, nid)
        if info:
            routes.append(info)
    ready = int(pending.get("readyGs") or 0)
    return {
        "known": bool(system.get("known")),
        "system": system,
        "region": region.get("nameZh"),
        "routes": routes,
        "wealthBei": wealth,
        "minAmount": MIN_AMOUNT,
        "pending": ({**pending, "readyInDays": max(0, (ready - int(gs)) // GS_DAY)} if pending else None),
        "canSend": not pending and wealth >= MIN_AMOUNT and bool(routes),
        "canCollect": bool(pending) and int(gs) >= ready,
        "locale": locale,
    }


async def send(session: AsyncSession, char: models.Character, gs: int, target_id: str, amount: float, locale: str = "zh") -> Dict[str, Any]:
    data = await current(session, char, gs, locale)
    if data["pending"]:
        raise ValueError("BUSY")
    route = next((r for r in data["routes"] if r["regionId"] == target_id), None)
    if route is None:
        raise ValueError("BAD_ROUTE")
    amount = round(float(amount), 2)
    if amount < MIN_AMOUNT or amount > data["wealthBei"]:
        raise ValueError("BAD_AMOUNT")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    household.wealth_bei = round(float(household.wealth_bei or 0) - amount, 2)
    soc = _soc(char)
    soc["caravan"] = {"target": target_id, "targetName": route["name"], "amount": amount, "startGs": int(gs), "readyGs": int(gs) + TRAVEL_DAYS * GS_DAY}
    _save(char, soc)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="caravan.send", payload={"target": target_id, "amount": amount}, game_seconds=int(gs)))
    return {"text": "商队已出发，往{}去了；三日后方回。".format(route["name"]), "state": await current(session, char, gs, locale)}


async def collect(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    data = await current(session, char, gs, locale)
    if not data["pending"]:
        raise ValueError("NO_CARAVAN")
    if int(gs) < int(data["pending"].get("readyGs") or 0):
        raise ValueError("NOT_READY")
    pending = dict(data["pending"])
    soc = _soc(char)
    soc.pop("caravan", None)
    _save(char, soc)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    route = next((r for r in data["routes"] if r["regionId"] == pending.get("target")), None)
    prosperity = float(route["prosperity"]) if route else 0.5
    security = float(route["security"]) if route else 0.5
    raw = "{}:{}:{}".format(char.id, pending.get("target"), int(gs) // 3600)
    noise = int(hashlib.sha256(raw.encode()).hexdigest()[:4], 16) / 65535.0
    factor = 1.0 + (prosperity - 0.5) * 0.6 - (1.0 - security) * 0.25 + (noise - 0.5) * 0.35
    factor = max(0.55, min(1.75, factor))
    returned = round(float(pending.get("amount") or 0) * factor, 2)
    household.wealth_bei = round(float(household.wealth_bei or 0) + returned, 2)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="caravan.return", payload={"returned": returned, "factor": round(factor, 3)}, game_seconds=int(gs)))
    return {
        "text": "商队从{}回来了；带回来的货值 {} 贝。".format(pending.get("targetName"), returned),
        "returned": returned,
        "profit": round(returned - float(pending.get("amount") or 0), 2),
        "state": await current(session, char, gs, locale),
    }
