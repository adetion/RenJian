"""学校/书院：本朝学制、课业与读书。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_school, models, openworld
from .repositories import new_id

GS_DAY = 86_400
PERIOD_DAYS = 30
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
    system = era_school.for_module(await _module_id(char, gs))
    soc = _soc(char)
    period = int(int(gs) // (PERIOD_DAYS * GS_DAY))
    last = int(soc.get("studyPeriod") or -1)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    reason = ""
    if float(char.age_gy or 0) < 7:
        reason = "年幼，尚不能入学。" if locale != "en" else "Too young to study."
    elif last >= period:
        reason = "本期已读书，须待下一期。" if locale != "en" else "Already studied this period."
    return {
        "known": bool(system.get("known")),
        "system": system,
        "points": int(soc.get("studyPoints") or 0),
        "costBei": COST_BEI,
        "can": not reason and bool(system.get("known")),
        "reason": reason,
        "wealthBei": round(float(getattr(household, "wealth_bei", 0) or 0), 2) if household is not None else 0.0,
        "locale": locale,
    }


async def study(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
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
    soc["studyPoints"] = int(soc.get("studyPoints") or 0) + 1
    soc["studyPeriod"] = int(int(gs) // (PERIOD_DAYS * GS_DAY))
    _save(char, soc)
    attrs = dict(char.attributes or {})
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 5)
    attrs["activity"] = act
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="school.study", payload={"points": soc["studyPoints"]}, game_seconds=int(gs)))
    label = str((data.get("system") or {}).get("label") or "")
    return {
        "text": ("You studied at {}; your learning deepened.".format(label) if en else "你在{}读了一期书，学问又长进了一点。".format(label)),
        "state": await current(session, char, gs, locale),
    }
