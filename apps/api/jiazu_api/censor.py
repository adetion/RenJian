"""监察/言路：风闻奏事、弹劾与风险。"""

from __future__ import annotations

import hashlib
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_censor, era_fiscal, models, openworld
from .repositories import new_id

GS_DAY = 86_400
PERIOD_DAYS = 90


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


def _office_tier(char: models.Character) -> int:
    key = str(_soc(char).get("office") or "none")
    if key.startswith("tier"):
        try:
            return int(key[4:])
        except Exception:
            return 0
    return 0


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    system = era_censor.for_module(await _module_id(char, gs))
    soc = _soc(char)
    period = int(int(gs) // (PERIOD_DAYS * GS_DAY))
    last = int(soc.get("censorPeriod") or -1)
    tier = _office_tier(char)
    reason = ""
    if tier < 1:
        reason = "尚无官身，不能上疏弹劾。" if locale != "en" else "You hold no office and cannot memorialize."
    elif last >= period:
        reason = "本期已上过疏，须待下一期。" if locale != "en" else "Already memorialized this period."
    return {
        "known": bool(system.get("known")),
        "system": system,
        "officeTier": tier,
        "can": not reason and bool(system.get("known")),
        "reason": reason,
        "costFatigue": 8,
        "period": period,
        "locale": locale,
    }


async def remonstrate(session: AsyncSession, char: models.Character, gs: int, kind: str, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    data = await current(session, char, gs, locale)
    if not data["can"]:
        raise ValueError("NOT_ELIGIBLE")
    if kind not in ("corruption", "local_abuse", "policy"):
        raise ValueError("BAD_KIND")
    soc = _soc(char)
    rep = dict(soc.get("reputation") or {})
    honor = int(rep.get("honor", 50) or 50)
    local = int(rep.get("local", 50) or 50)
    raw = "{}:{}:{}".format(char.id, kind, int(gs) // 3600)
    noise = int(hashlib.sha256(raw.encode()).hexdigest()[:4], 16) / 65535.0
    risk = 0.30 + (0.10 if kind == "policy" else 0.0) - min(0.15, data["officeTier"] * 0.04)
    backfire = noise < risk
    if backfire:
        rep["honor"] = max(0, honor - 2)
        rep["local"] = max(0, local - 1)
        text = "你上了疏。奏疏留中不发，反有人记下你的名字；乡里替你捏了把汗。" if not en else "You memorialized. The memorial was shelved, and your name was noted; the village held its breath."
        outcome = "backfire"
    else:
        rep["honor"] = min(100, honor + 3)
        rep["local"] = min(100, local + 1)
        text = "你上了疏。台谏传阅，朝中有人点头；乡里也听见了你的名字。" if not en else "You memorialized. The censorate circulated it and some at court nodded; the village heard your name."
        outcome = "accepted"
    soc["reputation"] = rep
    soc["censorPeriod"] = data["period"]
    _save(char, soc)
    attrs = dict(char.attributes or {})
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 8)
    attrs["activity"] = act
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="censor.remonstrate", payload={"kind": kind, "outcome": outcome}, game_seconds=int(gs)))
    return {"outcome": outcome, "text": text, "state": await current(session, char, gs, locale)}
