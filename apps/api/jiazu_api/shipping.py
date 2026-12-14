"""水运：只在临水/沿海之地可用，向邻地派船，五日后结算。"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_shipping, locations, models, openworld, openworld_map
from .repositories import new_id

GS_DAY = 86_400
TRAVEL_DAYS = 5
MIN_AMOUNT = 5.0
WATER_TERRAINS = {"water", "coast"}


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


def _terrain(region: Dict[str, Any]) -> str:
    try:
        return str(openworld_map.region_profile(region).get("terrain") or "")
    except Exception:
        return ""


async def _route_info(session: AsyncSession, char: models.Character, gs: int, target_id: str) -> Dict[str, Any]:
    era = openworld.era_context(char, int(gs))
    season_id = await openworld.active_season_id(session)
    node = openworld_map.get_region(target_id)
    if node is None:
        return {}
    prof = openworld_map.region_profile(node)
    if prof.get("terrain") not in WATER_TERRAINS:
        return {}
    try:
        state = await openworld._region_state(session, season_id, era, target_id)
        prosperity = float(state.prosperity or 0.5)
        security = float(state.security or 0.5)
    except Exception:
        prosperity, security = 0.5, 0.5
    return {"regionId": target_id, "name": node.get("nameZh"), "terrain": prof.get("terrainZh"), "prosperity": round(prosperity, 2), "security": round(security, 2), "risk": round(max(0.04, min(0.4, 0.4 - security * 0.35)), 2)}


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    system = era_shipping.for_module(await _module_id(char, gs))
    soc = _soc(char)
    pending = dict(soc.get("shipping") or {}) if isinstance(soc.get("shipping"), dict) else {}
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    wealth = round(float(getattr(household, "wealth_bei", 0) or 0), 2) if household is not None else 0.0
    region = openworld.current_region(char, int(gs))
    terrain = _terrain(region)
    routes: List[Dict[str, Any]] = []
    if terrain in WATER_TERRAINS:
        for nid in locations.neighbors_of(str(region.get("regionId") or "")):
            info = await _route_info(session, char, gs, nid)
            if info:
                routes.append(info)
    ready = int(pending.get("readyGs") or 0)
    return {
        "known": bool(system.get("known")),
        "system": system,
        "region": region.get("nameZh"),
        "terrain": terrain,
        "routes": routes,
        "wealthBei": wealth,
        "minAmount": MIN_AMOUNT,
        "pending": ({**pending, "readyInDays": max(0, (ready - int(gs)) // GS_DAY)} if pending else None),
        "canSend": terrain in WATER_TERRAINS and not pending and wealth >= MIN_AMOUNT and bool(routes),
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
    soc["shipping"] = {"target": target_id, "targetName": route["name"], "amount": amount, "startGs": int(gs), "readyGs": int(gs) + TRAVEL_DAYS * GS_DAY}
    _save(char, soc)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="shipping.send", payload={"target": target_id, "amount": amount}, game_seconds=int(gs)))
    return {"text": "船已解缆，往{}去了；五日后方回。".format(route["name"]), "state": await current(session, char, gs, locale)}


async def collect(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    data = await current(session, char, gs, locale)
    if not data["pending"]:
        raise ValueError("NO_SHIP")
    if int(gs) < int(data["pending"].get("readyGs") or 0):
        raise ValueError("NOT_READY")
    pending = dict(data["pending"])
    soc = _soc(char)
    soc.pop("shipping", None)
    _save(char, soc)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    route = next((r for r in data["routes"] if r["regionId"] == pending.get("target")), None)
    prosperity = float(route["prosperity"]) if route else 0.5
    security = float(route["security"]) if route else 0.5
    raw = "{}:{}:{}".format(char.id, pending.get("target"), int(gs) // 3600)
    noise = int(hashlib.sha256(raw.encode()).hexdigest()[:4], 16) / 65535.0
    factor = 1.0 + (prosperity - 0.5) * 0.7 - (1.0 - security) * 0.2 + (noise - 0.5) * 0.3
    factor = max(0.5, min(1.9, factor))
    returned = round(float(pending.get("amount") or 0) * factor, 2)
    household.wealth_bei = round(float(household.wealth_bei or 0) + returned, 2)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="shipping.return", payload={"returned": returned, "factor": round(factor, 3)}, game_seconds=int(gs)))
    return {"text": "船从{}回来了；货值 {} 贝。".format(pending.get("targetName"), returned), "returned": returned, "profit": round(returned - float(pending.get("amount") or 0), 2), "state": await current(session, char, gs, locale)}
