"""灾情与赈济：按区域丰歉/治安显示灾情，可出资赈济。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_disaster, models, openworld
from .repositories import new_id

COST_BEI = 2.0


async def _module_id(char: models.Character, gs: int) -> str:
    try:
        return str((openworld.era_context(char, int(gs)) or {}).get("moduleId") or "")
    except Exception:
        return ""


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    system = era_disaster.for_module(await _module_id(char, gs))
    en = locale == "en"
    try:
        region = openworld.current_region(char, int(gs))
        season_id = await openworld.active_season_id(session)
        era = openworld.era_context(char, int(gs))
        state = await openworld._region_state(session, season_id, era, region["regionId"])
        prosperity = float(state.prosperity or 0.5)
        security = float(state.security or 0.5)
        region_name = region.get("nameZh") or region.get("name") or ""
    except Exception:
        prosperity, security, region_name = 0.5, 0.5, ""
    # 简化的灾情：低丰歉/低治安视为灾情重；高丰歉为轻。
    severity = "heavy" if prosperity < 0.45 else ("moderate" if prosperity < 0.55 else "light")
    labels = {"heavy": ("重", "heavy"), "moderate": ("中", "moderate"), "light": ("轻", "light")}
    hazards = list(system.get("hazards") or [])
    return {
        "known": bool(system.get("known")),
        "system": system,
        "region": region_name,
        "prosperity": round(prosperity, 2),
        "security": round(security, 2),
        "severity": severity,
        "severityLabel": labels[severity][0 if not en else 1],
        "hazard": hazards[0] if hazards else ("灾" if not en else "disaster"),
        "costBei": COST_BEI,
        "canRelief": severity != "light",
        "locale": locale,
    }


async def relief(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    data = await current(session, char, gs, locale)
    if not data["canRelief"]:
        raise ValueError("NO_NEED")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    if float(household.wealth_bei or 0) < COST_BEI:
        raise ValueError("NOT_ENOUGH")
    try:
        region = openworld.current_region(char, int(gs))
        season_id = await openworld.active_season_id(session)
        era = openworld.era_context(char, int(gs))
        state = await openworld._region_state(session, season_id, era, region["regionId"])
        state.prosperity = min(1.0, float(state.prosperity or 0.5) + 0.06)
        state.security = min(1.0, float(state.security or 0.5) + 0.03)
    except Exception:
        pass
    household.wealth_bei = round(float(household.wealth_bei or 0) - COST_BEI, 2)
    attrs = dict(char.attributes or {})
    soc = dict(attrs.get("society") or {})
    rep = dict(soc.get("reputation") or {})
    rep["local"] = min(100, int(rep.get("local", 50) or 50) + 2)
    soc["reputation"] = rep
    attrs["society"] = soc
    char.attributes = attrs
    region_name = str(data.get("region") or "")
    try:
        from . import honor as honor_mod

        await honor_mod.inscribe(
            session, char, code="disaster.relief", title="义民·赈济",
            text="出资赈济{}。".format(region_name or "乡里"),
            scope="locality", place_id=char.location_id,
            source_kind="disaster", source_id="{}:{}".format(char.id, int(gs)),
            game_seconds=int(gs),
        )
        session.add(models.LifeConsequence(
            id=new_id("lc"), character_id=char.id, source_kind="disaster",
            source_id="{}:{}".format(char.id, int(gs)), code="disaster.relief",
            domain="society",
            summary_zh="你出了赈济，义仓与乡里都在等你继续。",
            summary_en="You gave to disaster relief; the granary and neighbours now expect you to keep it up.",
            severity=0.35, status="pending", due_game_seconds=int(gs) + 10 * 86_400,
            effects={"memory": "你出了赈济。"},
        ))
    except Exception:
        pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="disaster.relief", payload={"cost": COST_BEI, "severity": data["severity"]}, game_seconds=int(gs)))
    return {
        "text": ("You contributed to disaster relief; the local granary and neighbors remember it." if en else "你出了赈济；义仓与邻里都记下了这一笔。"),
        "state": await current(session, char, gs, locale),
    }
