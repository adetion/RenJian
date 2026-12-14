"""家户赋役：当前朝代的赋役折算、纳税/应役。

以家户田亩与家产折算一个 90 日周期的税负；金额是游戏内“折算”，
不是对古代税率的精确复原。纳税以家产支付，应役以身体承担。
"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_fiscal, models, openworld
from .repositories import new_id

GS_DAY = 86_400


async def _module_id(char: models.Character, gs: int) -> str:
    try:
        return str((openworld.era_context(char, int(gs)) or {}).get("moduleId") or "")
    except Exception:
        return ""


def _tax_record(household: Any) -> Dict[str, Any]:
    fin = dict(getattr(household, "finance", {}) or {}) if household is not None else {}
    rec = fin.get("tax")
    return dict(rec) if isinstance(rec, dict) else {}


def assessment(household: Any, system: Dict[str, Any], gs: int) -> Dict[str, Any]:
    land = float(getattr(household, "land_mu", 0) or 0) if household is not None else 0.0
    wealth = float(getattr(household, "wealth_bei", 0) or 0) if household is not None else 0.0
    rate = float(system.get("landRate") or 0.1)
    due = round(max(0.5, land * rate * 10.0 + max(0.0, wealth) * 0.008), 2)
    period = era_fiscal.current_period(gs)
    rec = _tax_record(household)
    paid = int(rec.get("period") or 0) >= period and bool(rec.get("paid"))
    return {
        "period": period,
        "due": due,
        "paid": paid,
        "paidPeriod": int(rec.get("period") or 0),
        "method": str(rec.get("method") or ""),
        "corveeDays": int(system.get("corveeDays") or 0),
        "system": system,
    }


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        return {"known": False}
    system = era_fiscal.for_module(await _module_id(char, gs))
    data = assessment(household, system, gs)
    return {
        "known": bool(system.get("known")),
        "system": system,
        **data,
        "wealthBei": round(float(household.wealth_bei or 0), 2),
        "locale": locale,
    }


async def pay(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    system = era_fiscal.for_module(await _module_id(char, gs))
    data = assessment(household, system, gs)
    if data["paid"]:
        raise ValueError("ALREADY_PAID")
    due = float(data["due"])
    if float(household.wealth_bei or 0) < due:
        raise ValueError("NOT_ENOUGH")
    household.wealth_bei = round(float(household.wealth_bei or 0) - due, 2)
    fin = dict(household.finance or {})
    fin["tax"] = {"period": data["period"], "paid": True, "method": "money", "amount": due}
    household.finance = fin
    household.credit_score = round(min(1.0, float(household.credit_score or 0.5) + 0.02), 2)
    try:
        from . import society

        await society.add_reputation(session, char, local=1)
    except Exception:
        pass
    try:
        session.add(models.LifeConsequence(
            id=new_id("lc"), character_id=char.id, source_kind="fiscal",
            source_id="tax:{}".format(data["period"]), code="fiscal.paid",
            domain="society",
            summary_zh="本户如数完纳赋税，本期无欠；乡评与信用都稳了一分。",
            summary_en="The household paid its tax in full; nothing is owed this period.",
            severity=0.3, status="pending", due_game_seconds=int(gs) + 30 * GS_DAY,
            effects={"memory": "本户完纳了赋税。"},
        ))
    except Exception:
        pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="fiscal.pay", payload={"due": due, "period": data["period"]}, game_seconds=int(gs)))
    return await current(session, char, gs, locale)


async def corvee(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    system = era_fiscal.for_module(await _module_id(char, gs))
    data = assessment(household, system, gs)
    if data["paid"]:
        raise ValueError("ALREADY_PAID")
    fin = dict(household.finance or {})
    fin["tax"] = {"period": data["period"], "paid": True, "method": "corvee", "amount": 0}
    household.finance = fin
    attrs = dict(char.attributes or {})
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 18)
    attrs["activity"] = act
    char.attributes = attrs
    try:
        from . import society

        await society.add_reputation(session, char, local=1)
    except Exception:
        pass
    try:
        session.add(models.LifeConsequence(
            id=new_id("lc"), character_id=char.id, source_kind="fiscal",
            source_id="corvee:{}".format(data["period"]), code="fiscal.corvee",
            domain="society",
            summary_zh="你服完了本期力役，乡里记得你出过力；身子还需调养。",
            summary_en="You completed this period's corvee; the village remembers, and your body needs rest.",
            severity=0.4, status="pending", due_game_seconds=int(gs) + 7 * GS_DAY,
            effects={"memory": "你服完了一期力役。"},
        ))
    except Exception:
        pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="fiscal.corvee", payload={"period": data["period"], "days": data["corveeDays"]}, game_seconds=int(gs)))
    return await current(session, char, gs, locale)
