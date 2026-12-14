"""地方诉讼：告官/调处的小型司法场景。

不做“审判模拟器”；只让玩家遇到田土、债务、失窃、家事四类纠纷，
按乡评、信用与一点案卷运气决定结果。结果会写进因果/史册事件。
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_law, models, openworld
from .repositories import new_id

CASES = {
    "land": {"zh": "田土之争", "en": "land boundary dispute"},
    "debt": {"zh": "债务纠纷", "en": "debt dispute"},
    "theft": {"zh": "失窃告官", "en": "theft report"},
    "family": {"zh": "家事争讼", "en": "family dispute"},
}


async def _module_id(char: models.Character, gs: int) -> str:
    try:
        return str((openworld.era_context(char, int(gs)) or {}).get("moduleId") or "")
    except Exception:
        return ""


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    system = era_law.for_module(await _module_id(char, gs))
    return {"known": bool(system.get("known")), "system": system, "cases": [{"id": k, **v} for k, v in CASES.items()], "locale": locale}


def _score(char: models.Character, soc: Dict[str, Any], kind: str, gs: int) -> float:
    rep = dict(soc.get("reputation") or {})
    local = int(rep.get("local", 50) or 50)
    raw = "{}:{}:{}".format(char.id, kind, int(gs) // 3600)
    noise = int(hashlib.sha256(raw.encode()).hexdigest()[:4], 16) / 65535.0
    return round(0.45 + (local - 50) * 0.006 + noise * 0.18 - (0.05 if kind == "family" else 0.0), 3)


async def file_case(
    session: AsyncSession,
    char: models.Character,
    gs: int,
    kind: str,
    strategy: str,
    locale: str = "zh",
) -> Dict[str, Any]:
    if kind not in CASES:
        raise ValueError("BAD_CASE")
    strategy = "mediate" if strategy == "mediate" else "file"
    en = locale == "en"
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    attrs = dict(char.attributes or {})
    soc = dict(attrs.get("society") or {})
    rep = dict(soc.get("reputation") or {})
    local = int(rep.get("local", 50) or 50)
    score = _score(char, soc, kind, gs)
    if strategy == "mediate":
        rep["local"] = min(100, local + 1)
        soc["reputation"] = rep
        attrs["society"] = soc
        char.attributes = attrs
        text_zh = "你没有击鼓，请了里中长者与两家乡邻，在社树下把话说开。{}的事，最后各让一步。".format(CASES[kind]["zh"])
        text_en = "You asked village elders to mediate the {}. Both sides conceded a step.".format(CASES[kind]["en"])
        result = {"outcome": "mediated", "score": score, "wealthDelta": 0.0, "localDelta": 1}
    else:
        won = score >= 0.55
        wealth_delta = 0.0
        if household is not None:
            if won and kind == "debt":
                wealth_delta = 2.0
                household.wealth_bei = round(float(household.wealth_bei or 0) + 2.0, 2)
            elif won and kind == "theft":
                wealth_delta = 1.0
                household.wealth_bei = round(float(household.wealth_bei or 0) + 1.0, 2)
            elif not won:
                wealth_delta = -1.0
                household.wealth_bei = round(max(0.0, float(household.wealth_bei or 0) - 1.0), 2)
        rep["local"] = max(0, min(100, local + (2 if won else -2)))
        soc["reputation"] = rep
        attrs["society"] = soc
        act = dict(attrs.get("activity") or {})
        act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 8)
        attrs["activity"] = act
        char.attributes = attrs
        if won:
            text_zh = "你递了状纸。{}的案，官问过两造与邻证，判你占了理。".format(CASES[kind]["zh"])
            text_en = "You filed the complaint. In the {} case, the magistrate found for you.".format(CASES[kind]["en"])
        else:
            text_zh = "你递了状纸。{}的案，官说证据不足，反责你多事；里中议论了几句。".format(CASES[kind]["zh"])
            text_en = "You filed the complaint. The magistrate found the {} evidence insufficient and reproved you.".format(CASES[kind]["en"])
        result = {"outcome": "won" if won else "lost", "score": score, "wealthDelta": wealth_delta, "localDelta": 2 if won else -2}
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="law.case",
        payload={"kind": kind, "strategy": strategy, **result}, game_seconds=int(gs),
    ))
    return {
        "case": {"id": kind, **CASES[kind]},
        "strategy": strategy,
        "text": text_en if en else text_zh,
        "result": result,
        "system": era_law.for_module(await _module_id(char, gs)),
    }
