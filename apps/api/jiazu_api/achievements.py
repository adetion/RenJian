"""成就/称号：把玩家做过的事变成乡里记得的名号。"""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id


def _soc(char: models.Character) -> Dict[str, Any]:
    return dict((char.attributes or {}).get("society") or {})


def _save(char: models.Character, soc: Dict[str, Any]) -> None:
    attrs = dict(char.attributes or {})
    attrs["society"] = soc
    char.attributes = attrs


async def _count(session: AsyncSession, char_id: str, event_type: str) -> int:
    try:
        row = await session.execute(select(func.count(models.Event.id)).where(models.Event.character_id == char_id, models.Event.type == event_type))
        return int(row.scalar() or 0)
    except Exception:
        return 0


async def _metrics(session: AsyncSession, char: models.Character) -> Dict[str, int]:
    soc = _soc(char)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    return {
        "officeTier": int(str(soc.get("office") or "none")[4:]) if str(soc.get("office") or "").startswith("tier") else 0,
        "degree": 1 if str((soc.get("exam") or {}).get("degree") or "") else 0,
        "study": int(soc.get("studyPoints") or 0),
        "merit": int(soc.get("merit") or 0),
        "wealth": int(float(getattr(household, "wealth_bei", 0) or 0)) if household is not None else 0,
        "land": int(float(getattr(household, "land_mu", 0) or 0)) if household is not None else 0,
        "charity": await _count(session, char.id, "disaster.relief") + await _count(session, char.id, "banquet.hold") + await _count(session, char.id, "ritual.perform"),
        "caravan": await _count(session, char.id, "caravan.return"),
        "law": await _count(session, char.id, "law.case"),
        "censor": await _count(session, char.id, "censor.remonstrate"),
    }


DEFS: List[Dict[str, Any]] = [
    {"id": "office", "zh": "入仕", "en": "Entered office", "metric": "officeTier", "need": 1, "rewardLocal": 2, "rewardHonor": 1},
    {"id": "degree", "zh": "有功名", "en": "Holder of a degree", "metric": "degree", "need": 1, "rewardLocal": 2, "rewardHonor": 1},
    {"id": "scholar", "zh": "好学", "en": "Studious", "metric": "study", "need": 5, "rewardLocal": 1, "rewardHonor": 1},
    {"id": "merit", "zh": "军功", "en": "Merit in arms", "metric": "merit", "need": 5, "rewardLocal": 1, "rewardHonor": 2},
    {"id": "wealth", "zh": "殷实", "en": "Of means", "metric": "wealth", "need": 100, "rewardLocal": 1, "rewardHonor": 1},
    {"id": "land", "zh": "田产", "en": "Landholder", "metric": "land", "need": 10, "rewardLocal": 1, "rewardHonor": 1},
    {"id": "charity", "zh": "义行", "en": "Charitable", "metric": "charity", "need": 3, "rewardLocal": 3, "rewardHonor": 2},
    {"id": "caravan", "zh": "行商", "en": "Caravan master", "metric": "caravan", "need": 1, "rewardLocal": 1, "rewardHonor": 1},
    {"id": "law", "zh": "涉讼", "en": "Litigant", "metric": "law", "need": 1, "rewardLocal": 1, "rewardHonor": 0},
    {"id": "censor", "zh": "言官", "en": "Remonstrator", "metric": "censor", "need": 1, "rewardLocal": 1, "rewardHonor": 2},
]


async def state(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    soc = _soc(char)
    claimed = set(str(x) for x in (soc.get("achievements") or []))
    metrics = await _metrics(session, char)
    out = []
    for d in DEFS:
        value = int(metrics.get(d["metric"], 0))
        out.append({
            "id": d["id"], "title": d["en"] if en else d["zh"], "need": d["need"],
            "value": min(value, d["need"]), "done": value >= d["need"],
            "claimed": d["id"] in claimed,
            "rewardLocal": d["rewardLocal"], "rewardHonor": d["rewardHonor"],
        })
    return {"achievements": out, "claimed": len(claimed), "total": len(DEFS), "locale": locale}


async def claim(session: AsyncSession, char: models.Character, gs: int, achievement_id: str, locale: str = "zh") -> Dict[str, Any]:
    from . import society as society_mod
    data = await state(session, char, gs, locale)
    item = next((x for x in data["achievements"] if x["id"] == achievement_id), None)
    if item is None:
        raise ValueError("NO_ACHIEVEMENT")
    if not item["done"] or item["claimed"]:
        raise ValueError("NOT_CLAIMABLE")
    soc = _soc(char)
    claimed = list(soc.get("achievements") or [])
    claimed.append(achievement_id)
    soc["achievements"] = claimed
    _save(char, soc)
    await society_mod.add_reputation(session, char, local=int(item["rewardLocal"]), honor=int(item["rewardHonor"]))
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="achievement.claim", payload={"id": achievement_id, "title": item["title"]}, game_seconds=int(gs)))
    return {"title": item["title"], "state": await state(session, char, gs, locale)}
