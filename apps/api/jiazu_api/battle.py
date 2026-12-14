"""边塞战事：在边地且服役者可随军出战；胜败影响军功、家产与区域治安。"""

from __future__ import annotations

import hashlib
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_battle, era_fiscal, models, openworld, openworld_map
from .repositories import new_id

FRONTIER_TERRAINS = {"mountain", "desert", "steppe", "coast"}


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
    system = era_battle.for_module(await _module_id(char, gs))
    region = openworld.current_region(char, int(gs))
    prof = openworld_map.region_profile(region)
    frontier = str(prof.get("terrain") or "") in FRONTIER_TERRAINS
    soc = _soc(char)
    serving = str(soc.get("military") or "") in ("服役", "serving", "service")
    period = era_fiscal.current_period(gs)
    last = int(soc.get("battlePeriod") or -1)
    reason = ""
    if not frontier:
        reason = "此处非边地，无战事。" if locale != "en" else "No frontier war here."
    elif not serving:
        reason = "尚未服役，不能随军出战。" if locale != "en" else "You are not serving."
    elif last >= period:
        reason = "本期已出战，须待下一期。" if locale != "en" else "Already fought this period."
    return {
        "known": bool(system.get("known")),
        "system": system,
        "region": region.get("nameZh"),
        "terrain": prof.get("terrainZh"),
        "frontier": frontier,
        "serving": serving,
        "canFight": not reason,
        "reason": reason,
        "merit": int(soc.get("merit") or 0),
        "locale": locale,
    }


async def join(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    data = await current(session, char, gs, locale)
    if not data["canFight"]:
        raise ValueError("NOT_ELIGIBLE")
    soc = _soc(char)
    merit = int(soc.get("merit") or 0)
    raw = "{}:{}:{}".format(char.id, "battle", int(gs) // 3600)
    noise = int(hashlib.sha256(raw.encode()).hexdigest()[:4], 16) / 65535.0
    score = 0.42 + min(0.2, merit * 0.02) + (noise - 0.5) * 0.30
    won = score >= 0.50
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is not None:
        if won:
            household.wealth_bei = round(float(household.wealth_bei or 0) + 2.0, 2)
        else:
            household.wealth_bei = round(max(0.0, float(household.wealth_bei or 0) - 1.0), 2)
    soc["merit"] = merit + (2 if won else 0)
    soc["battlePeriod"] = era_fiscal.current_period(gs)
    _save(char, soc)
    attrs = dict(char.attributes or {})
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + (12 if won else 20))
    attrs["activity"] = act
    char.attributes = attrs
    try:
        region = openworld.current_region(char, int(gs))
        season_id = await openworld.active_season_id(session)
        era = openworld.era_context(char, int(gs))
        state = await openworld._region_state(session, season_id, era, region["regionId"])
        state.security = min(1.0, max(0.0, float(state.security or 0.5) + (0.04 if won else -0.03)))
    except Exception:
        pass
    period = era_fiscal.current_period(gs)
    region_name = str(data.get("region") or "")
    try:
        if won:
            from . import honor as honor_mod

            await honor_mod.inscribe(
                session, char, code="battle.win.{}".format(await _module_id(char, gs) or "na"),
                title="军功·" + (region_name or "边地"),
                text="随军出战，{}这一仗守住了。".format(region_name or "边地"),
                source_kind="battle", source_id="{}:{}".format(char.id, period),
                game_seconds=int(gs),
            )
        session.add(models.LifeConsequence(
            id=new_id("lc"), character_id=char.id, source_kind="battle",
            source_id="{}:{}".format(char.id, period), code="battle.win" if won else "battle.loss",
            domain="military",
            summary_zh=("此战得功，军中在等你的下一步。" if won else "此战失利，伤与亏空都要慢慢偿还。"),
            summary_en=("You won merit in battle; the army awaits your next step." if won else "The battle went badly; the wounds and losses must be paid back."),
            severity=0.4 if won else 0.45, status="pending",
            due_game_seconds=int(gs) + (15 if won else 10) * 86_400,
            effects={"memory": ("此战得功。" if won else "此战失利。")},
        ))
    except Exception:
        pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="battle.join", payload={"won": won, "score": round(score, 3)}, game_seconds=int(gs)))
    text = ("You joined the frontier battle and returned with merit." if en else "你随军出战；这一仗打胜了，军中记了你的功。") if won else ("You joined the frontier battle; it went badly, and you came back hurt in pride and purse." if en else "你随军出战；这一仗没有打好，你带着伤与空了的钱袋回来。")
    return {"won": won, "score": round(score, 3), "text": text, "state": await current(session, char, gs, locale)}
