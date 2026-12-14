"""礼制/节庆：本朝礼目、行礼与乡里认可。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_fiscal, era_ritual, models, openworld
from .repositories import new_id

COST_BEI = 1.0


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


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    system = era_ritual.for_module(await _module_id(char, gs))
    soc = _soc(char)
    period = era_fiscal.current_period(gs)
    last = int(soc.get("ritualPeriod") or -1)
    festival = None
    try:
        from . import society as society_mod
        festival = society_mod.festival(gs, locale)
    except Exception:
        festival = None
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    reason = ""
    if float(char.age_gy or 0) < 7:
        reason = "年幼，尚不能独立行礼。" if locale != "en" else "Too young."
    elif last >= period:
        reason = "本期已行过礼，须待下一期。" if locale != "en" else "Already performed a rite this period."
    return {
        "known": bool(system.get("known")),
        "system": system,
        "period": period,
        "performed": last >= period,
        "costBei": COST_BEI,
        "can": not reason and bool(system.get("known")),
        "reason": reason,
        "wealthBei": round(float(getattr(household, "wealth_bei", 0) or 0), 2) if household is not None else 0.0,
        "festival": festival,
        "festivalLabel": (festival or {}).get("label") or "",
        "locale": locale,
    }


async def perform(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    data = await current(session, char, gs, locale)
    if not data["can"]:
        raise ValueError("NOT_ELIGIBLE")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    if float(household.wealth_bei or 0) < COST_BEI:
        raise ValueError("NOT_ENOUGH")
    system = data["system"]
    rite = (system.get("rites") or ["祭祖"])[0]
    if data.get("festivalLabel"):
        rite = "{}{}".format(data["festivalLabel"], rite)
    household.wealth_bei = round(float(household.wealth_bei or 0) - COST_BEI, 2)
    soc = _soc(char)
    soc["ritualPeriod"] = data["period"]
    rep = dict(soc.get("reputation") or {})
    fest = data.get("festival") or {}
    bonus = 1 if fest else 0
    rep["honor"] = min(100, int(rep.get("honor", 50) or 50) + 2 + bonus)
    rep["local"] = min(100, int(rep.get("local", 50) or 50) + 1 + bonus)
    soc["reputation"] = rep
    _save(char, soc)
    attrs = dict(char.attributes or {})
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 5)
    attrs["activity"] = act
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="ritual.perform", payload={"rite": rite, "period": data["period"]}, game_seconds=int(gs)))
    return {
        "text": ("You performed the rite of {}. The village took note.".format(rite) if en else "你依礼行了{}。乡里看在眼里。".format(rite)),
        "rite": rite,
        "state": await current(session, char, gs, locale),
    }
