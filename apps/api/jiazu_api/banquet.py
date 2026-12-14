"""宴席/庙会：花钱、花时间，换乡里人情与面子。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_banquet, models, openworld
from .repositories import new_id

GS_DAY = 86_400
PERIOD_DAYS = 30
COST_BEI = 3.0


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
    system = era_banquet.for_module(await _module_id(char, gs))
    soc = _soc(char)
    period = int(int(gs) // (PERIOD_DAYS * GS_DAY))
    last = int(soc.get("banquetPeriod") or -1)
    festival = None
    try:
        from . import society as society_mod
        festival = society_mod.festival(gs, locale)
    except Exception:
        festival = None
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    reason = ""
    if float(char.age_gy or 0) < 7:
        reason = "年幼，不能主宴。" if locale != "en" else "Too young."
    elif last >= period:
        reason = "本期已宴过，须待下一期。" if locale != "en" else "Already held a banquet this period."
    return {
        "known": bool(system.get("known")),
        "system": system,
        "costBei": COST_BEI,
        "rewardLocal": 3 if festival else 2,
        "rewardClan": 2 if festival else 1,
        "festival": festival,
        "festivalLabel": (festival or {}).get("label") or "",
        "can": not reason and bool(system.get("known")),
        "reason": reason,
        "wealthBei": round(float(getattr(household, "wealth_bei", 0) or 0), 2) if household is not None else 0.0,
        "locale": locale,
    }


async def hold(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    data = await current(session, char, gs, locale)
    if not data["can"]:
        raise ValueError("NOT_ELIGIBLE")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    if float(household.wealth_bei or 0) < COST_BEI:
        raise ValueError("NOT_ENOUGH")
    household.wealth_bei = round(float(household.wealth_bei or 0) - COST_BEI, 2)
    soc = _soc(char)
    soc["banquetPeriod"] = int(int(gs) // (PERIOD_DAYS * GS_DAY))
    rep = dict(soc.get("reputation") or {})
    fest = data.get("festival") or {}
    bonus = 1 if fest else 0
    rep["local"] = min(100, int(rep.get("local", 50) or 50) + 2 + bonus)
    rep["clan"] = min(100, int(rep.get("clan", 50) or 50) + 1 + bonus)
    soc["reputation"] = rep
    _save(char, soc)
    attrs = dict(char.attributes or {})
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 6)
    attrs["activity"] = act
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="banquet.hold", payload={"cost": COST_BEI, "period": soc["banquetPeriod"]}, game_seconds=int(gs)))
    custom = (data.get("system", {}).get("customs") or ["宴席"])[0]
    if data.get("festivalLabel"):
        custom = "{}{}".format(data["festivalLabel"], custom)
    return {
        "text": ("You held a {}; neighbors and kin came, and the table did its work.".format(custom) if en else "你办了一场{}；邻人与族人来了，席面替你把话说圆了。".format(custom)),
        "state": await current(session, char, gs, locale),
    }
