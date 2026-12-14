"""宗族义庄/族田：族内公产，可捐资、赈济、助学。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id


async def _estate(session: AsyncSession, char: models.Character) -> Any:
    if not char.zong_id:
        return None
    row = (await session.execute(select(models.ClanEstate).where(models.ClanEstate.zong_id == char.zong_id))).scalar_one_or_none()
    if row is None:
        row = models.ClanEstate(
            id=new_id("ce"), zong_id=char.zong_id, name_zh="义庄",
            land_mu=2.0, fund_bei=2.0,
            rules={"contribution": "族内按户量力捐输", "relief": "孤寡、婚丧、急难可支", "school": "族中子弟读书可助"},
        )
        session.add(row)
        await session.flush()
    return row


DEFAULT_RULES = {
    "contribution": "族内按户量力捐输",
    "relief": "孤寡、婚丧、急难可支",
    "school": "族中子弟读书可助",
    "reliefPolicy": {"max": 3, "supportNeeded": 2, "purposes": ["孤寡", "婚丧", "急难", "读书"]},
}


def _rules(estate: Any) -> Dict[str, Any]:
    rules = dict(getattr(estate, "rules", {}) or {})
    for k, v in DEFAULT_RULES.items():
        rules.setdefault(k, v)
    policy = dict(rules.get("reliefPolicy") or {})
    policy.setdefault("max", 3)
    policy.setdefault("supportNeeded", 2)
    policy.setdefault("purposes", ["孤寡", "婚丧", "急难", "读书"])
    rules["reliefPolicy"] = policy
    rules.setdefault("applications", [])
    estate.rules = rules
    return rules


def _append_ledger(estate: Any, kind: str, text: str, gs: int, amount: float = 0) -> None:
    rules = _rules(estate)
    ledger = list(rules.get("ledger") or [])
    ledger.append({"kind": kind, "text": str(text)[:80], "amount": round(float(amount or 0), 2), "gs": int(gs)})
    rules["ledger"] = ledger[-30:]
    estate.rules = rules


async def current(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    estate = await _estate(session, char)
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    if estate is None:
        return {"active": False}
    rules = _rules(estate)
    if float(estate.fund_bei or 0) == 0 and float(estate.land_mu or 0) == 0 and not (rules.get("ledger") or []):
        # 一次性祖上遗泽：让新/空义庄至少能开一次赈济，不凭空反复生钱。
        estate.fund_bei = 2.0
        estate.land_mu = 2.0
        _append_ledger(estate, "seed", "祖上遗泽：公账 2 贝、族田 2 亩", 0, 2.0)
        rules = _rules(estate)
    apps = [a for a in (rules.get("applications") or []) if isinstance(a, dict) and a.get("status") == "pending"]
    return {
        "active": True,
        "zong": zong.name_zh if zong is not None else "",
        "name": estate.name_zh,
        "landMu": round(float(estate.land_mu or 0), 2),
        "fundBei": round(float(estate.fund_bei or 0), 2),
        "rules": rules,
        "ruleTexts": [rules.get("contribution"), rules.get("relief"), rules.get("school")],
        "ledger": list(reversed((rules.get("ledger") or [])[-8:])),
        "applications": [
            {"id": a.get("id"), "applicantName": a.get("applicantName"), "amount": a.get("amount"),
             "reason": a.get("reason"), "supporters": len(a.get("supporters") or []),
             "supportNeeded": rules["reliefPolicy"]["supportNeeded"]}
            for a in apps
        ],
    }


async def contribute(session: AsyncSession, char: models.Character, amount: float, gs: int) -> Dict[str, Any]:
    estate = await _estate(session, char)
    if estate is None:
        raise ValueError("NO_ZONG")
    amount = round(float(amount), 2)
    if amount <= 0:
        raise ValueError("BAD_AMOUNT")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None or float(household.wealth_bei or 0) < amount:
        raise ValueError("NOT_ENOUGH")
    household.wealth_bei = round(float(household.wealth_bei or 0) - amount, 2)
    estate.fund_bei = round(float(estate.fund_bei or 0) + amount, 2)
    _append_ledger(estate, "contribute", "{} 捐输 {} 贝".format(char.name, amount), gs, amount)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="clan.contribute", payload={"amount": amount, "fund": estate.fund_bei}, game_seconds=int(gs)))
    return await current(session, char)


async def relief(session: AsyncSession, char: models.Character, gs: int) -> Dict[str, Any]:
    estate = await _estate(session, char)
    if estate is None:
        raise ValueError("NO_ZONG")
    if float(estate.fund_bei or 0) < 2.0:
        raise ValueError("EMPTY")
    estate.fund_bei = round(float(estate.fund_bei or 0) - 2.0, 2)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    household.wealth_bei = round(float(household.wealth_bei or 0) + 2.0, 2)
    _append_ledger(estate, "relief", "{} 支领 2 贝".format(char.name), gs, 2.0)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="clan.relief", payload={"amount": 2.0, "fund": estate.fund_bei}, game_seconds=int(gs)))
    return await current(session, char)


async def apply_relief(session: AsyncSession, char: models.Character, reason: str, amount: float, gs: int) -> Dict[str, Any]:
    estate = await _estate(session, char)
    if estate is None:
        raise ValueError("NO_ZONG")
    rules = _rules(estate)
    policy = rules["reliefPolicy"]
    amount = round(float(amount), 2)
    if amount <= 0 or amount > float(policy["max"]):
        raise ValueError("BAD_AMOUNT")
    reason = str(reason or "急难")[:40]
    if reason not in policy["purposes"]:
        raise ValueError("BAD_REASON")
    apps = list(rules.get("applications") or [])
    if any(a.get("applicantCharacterId") == char.id and a.get("status") == "pending" for a in apps if isinstance(a, dict)):
        raise ValueError("ALREADY")
    apps.append({
        "id": new_id("ca"), "applicantCharacterId": char.id, "applicantName": char.name,
        "amount": amount, "reason": reason, "supporters": ["npc_elder"], "status": "pending",
        "createdGs": int(gs),
    })
    rules["applications"] = apps[-30:]
    estate.rules = rules
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="clan.apply_relief", payload={"amount": amount, "reason": reason}, game_seconds=int(gs)))
    return await current(session, char)


async def support_relief(session: AsyncSession, char: models.Character, application_id: str, gs: int) -> Dict[str, Any]:
    estate = await _estate(session, char)
    if estate is None:
        raise ValueError("NO_ZONG")
    rules = _rules(estate)
    apps = list(rules.get("applications") or [])
    target = None
    for a in apps:
        if isinstance(a, dict) and a.get("id") == application_id and a.get("status") == "pending":
            target = a
            break
    if target is None:
        raise ValueError("NO_APPLICATION")
    supporters = list(target.get("supporters") or [])
    if char.id in supporters:
        raise ValueError("ALREADY_SUPPORTED")
    supporters.append(char.id)
    target["supporters"] = supporters
    need = int(rules["reliefPolicy"]["supportNeeded"])
    if len(supporters) >= need:
        amount = float(target.get("amount") or 0)
        if float(estate.fund_bei or 0) < amount:
            target["status"] = "insufficient"
            raise ValueError("EMPTY")
        estate.fund_bei = round(float(estate.fund_bei or 0) - amount, 2)
        applicant = await session.get(models.Character, str(target.get("applicantCharacterId") or ""))
        if applicant is not None and applicant.household_id:
            house = await session.get(models.Household, applicant.household_id)
            if house is not None:
                house.wealth_bei = round(float(house.wealth_bei or 0) + amount, 2)
        target["status"] = "approved"
        target["approvedGs"] = int(gs)
        _append_ledger(estate, "approved", "{} 的{}支领 {} 贝获准".format(target.get("applicantName"), target.get("reason"), amount), gs, -amount)
        session.add(models.Event(id=new_id("ev"), character_id=char.id, type="clan.relief_approved", payload={"amount": amount, "applicationId": application_id}, game_seconds=int(gs)))
    rules["applications"] = apps[-30:]
    estate.rules = rules
    return await current(session, char)


async def buy_land(session: AsyncSession, char: models.Character, mu: float, gs: int) -> Dict[str, Any]:
    estate = await _estate(session, char)
    if estate is None:
        raise ValueError("NO_ZONG")
    mu = round(float(mu), 2)
    if mu <= 0:
        raise ValueError("BAD_AMOUNT")
    cost = round(mu * 8.0, 2)
    if float(estate.fund_bei or 0) < cost:
        raise ValueError("NOT_ENOUGH")
    estate.fund_bei = round(float(estate.fund_bei or 0) - cost, 2)
    estate.land_mu = round(float(estate.land_mu or 0) + mu, 2)
    _append_ledger(estate, "land", "置族田 {} 亩，费 {} 贝".format(mu, cost), gs, -cost)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="clan.buy_land", payload={"mu": mu, "cost": cost}, game_seconds=int(gs)))
    return await current(session, char)


async def scholarship(session: AsyncSession, char: models.Character, gs: int) -> Dict[str, Any]:
    estate = await _estate(session, char)
    if estate is None:
        raise ValueError("NO_ZONG")
    if float(estate.fund_bei or 0) < 1.0:
        raise ValueError("EMPTY")
    soc = dict((char.attributes or {}).get("society") or {})
    last = int(soc.get("clanScholarshipPeriod") or -1)
    period = int(int(gs) // (90 * 86_400))
    if last >= period:
        raise ValueError("ALREADY")
    estate.fund_bei = round(float(estate.fund_bei or 0) - 1.0, 2)
    soc["studyPoints"] = int(soc.get("studyPoints") or 0) + 1
    soc["clanScholarshipPeriod"] = period
    attrs = dict(char.attributes or {})
    attrs["society"] = soc
    char.attributes = attrs
    _append_ledger(estate, "school", "{} 领助学 1 贝".format(char.name), gs, 1.0)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="clan.scholarship", payload={"cost": 1.0}, game_seconds=int(gs)))
    return await current(session, char)


async def update_rules(session: AsyncSession, char: models.Character, texts: Dict[str, str], gs: int) -> Dict[str, Any]:
    """族中长辈修订族规；不动 reliefPolicy/applications。"""
    estate = await _estate(session, char)
    if estate is None:
        raise ValueError("NO_ZONG")
    if float(char.age_gy or 0) < 18:
        raise ValueError("TOO_YOUNG")
    rules = _rules(estate)
    changed = []
    for key in ("contribution", "relief", "school"):
        value = str(texts.get(key) or "").strip()
        if value:
            rules[key] = value[:120]
            changed.append(key)
    if not changed:
        raise ValueError("EMPTY")
    estate.rules = rules
    _append_ledger(estate, "rules", "{} 修订族规".format(char.name), gs)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="clan.rules_updated", payload={"changed": changed}, game_seconds=int(gs)))
    return await current(session, char)
