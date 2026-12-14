"""军制、军饷与巡防。兵源与军饷按朝代折算；不是即时战略。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_fiscal, era_military, models, openworld
from .repositories import new_id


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
    system = era_military.for_module(await _module_id(char, gs))
    soc = _soc(char)
    serving = str(soc.get("military") or "") in ("服役", "serving", "service")
    period = era_fiscal.current_period(gs)
    last_paid = int(soc.get("militaryLastPaidPeriod") or -1)
    stipend = round(float(system.get("stipendBei") or 1.0), 2)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    return {
        "known": bool(system.get("known")),
        "system": system,
        "serving": serving,
        "period": period,
        "stipendBei": stipend,
        "canCollect": serving and last_paid < period,
        "lastPaidPeriod": last_paid,
        "merit": int(soc.get("merit") or 0),
        "wealthBei": round(float(getattr(household, "wealth_bei", 0) or 0), 2) if household is not None else 0.0,
        "locale": locale,
    }


async def collect_pay(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    data = await current(session, char, gs, locale)
    if not data["serving"]:
        raise ValueError("NOT_SERVING")
    if not data["canCollect"]:
        raise ValueError("ALREADY_PAID")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    stipend = float(data["stipendBei"])
    household.wealth_bei = round(float(household.wealth_bei or 0) + stipend, 2)
    soc = _soc(char)
    soc["militaryLastPaidPeriod"] = data["period"]
    _save(char, soc)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="military.pay", payload={"stipend": stipend, "period": data["period"]}, game_seconds=int(gs)))
    return await current(session, char, gs, locale)


async def patrol(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    data = await current(session, char, gs, locale)
    if not data["serving"]:
        raise ValueError("NOT_SERVING")
    soc = _soc(char)
    soc["merit"] = int(soc.get("merit") or 0) + 1
    rep = dict(soc.get("reputation") or {})
    rep["local"] = min(100, int(rep.get("local", 50) or 50) + 1)
    soc["reputation"] = rep
    _save(char, soc)
    attrs = dict(char.attributes or {})
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 8)
    attrs["activity"] = act
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="military.patrol", payload={"merit": soc["merit"]}, game_seconds=int(gs)))
    return {
        "text": ("You patrolled the frontier; the watch was quiet." if en else "你随队巡了防。边地无大事，只添了几分疲惫。"),
        "state": await current(session, char, gs, locale),
    }
