"""边塞/关卡：当前地是否边地、威胁、巡边。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_frontier, models, openworld, openworld_map
from .repositories import new_id

FRONTIER_TERRAINS = {"mountain", "desert", "steppe", "coast"}


async def _module_id(char: models.Character, gs: int) -> str:
    try:
        return str((openworld.era_context(char, int(gs)) or {}).get("moduleId") or "")
    except Exception:
        return ""


def _region_of(char: models.Character, gs: int) -> Dict[str, Any]:
    try:
        region = openworld.current_region(char, int(gs))
        profile = openworld_map.region_profile(region)
        return {"regionId": region.get("regionId"), "name": region.get("nameZh") or region.get("name"), **profile}
    except Exception:
        return {"regionId": char.location_id, "name": "", "terrain": "village", "customs": []}


def _serving(char: models.Character) -> bool:
    soc = dict((char.attributes or {}).get("society") or {})
    return str(soc.get("military") or "") in ("服役", "serving", "service")


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    system = era_frontier.for_module(await _module_id(char, gs))
    region = _region_of(char, gs)
    terrain = str(region.get("terrain") or "")
    frontier = terrain in FRONTIER_TERRAINS or str(region.get("regionId") or "").endswith("_pass")
    return {
        "known": bool(system.get("known")),
        "system": system,
        "region": region,
        "terrain": terrain,
        "frontier": frontier,
        "serving": _serving(char),
        "canPatrol": frontier and _serving(char),
        "locale": locale,
    }


async def patrol(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    data = await current(session, char, gs, locale)
    if not data["frontier"]:
        raise ValueError("NOT_FRONTIER")
    if not data["serving"]:
        raise ValueError("NOT_SERVING")
    attrs = dict(char.attributes or {})
    soc = dict(attrs.get("society") or {})
    soc["merit"] = int(soc.get("merit") or 0) + 1
    attrs["society"] = soc
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 10)
    attrs["activity"] = act
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="frontier.patrol", payload={"region": data["region"].get("regionId")}, game_seconds=int(gs)))
    return {
        "text": ("You patrolled the frontier pass; the watch was quiet." if en else "你随队巡了边关；这一趟没有大事，只添了几分风霜。"),
        "state": await current(session, char, gs, locale),
    }
