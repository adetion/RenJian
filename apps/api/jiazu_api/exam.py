"""选官/科举：应举、干谒与功名。

不是“考试小游戏”：只按年岁、性别、乡评、族望、军功与一点时运判定。
各朝名目不同，但门槛与冷却统一，方便跨代游玩。
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import era_exam, era_fiscal, models, openworld, protocol
from .repositories import new_id

COST_BEI = 2.0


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
    system = era_exam.for_module(await _module_id(char, gs))
    social = await protocol.social_state(session, char)
    rank = social.get("rank") or "commoner"
    soc = _soc(char)
    exam = dict(soc.get("exam") or {})
    period = era_fiscal.current_period(gs)
    last = int(exam.get("lastPeriod") or -1)
    on_cooldown = last >= period
    reason = ""
    if float(char.age_gy or 0) < 15:
        reason = "尚未成人，不能应举。" if locale != "en" else "Too young."
    elif char.gender != "male":
        reason = "此代选官不入女子。" if locale != "en" else "This era's examinations are not open to women."
    elif rank == "servant":
        reason = "臣役之身，不能应举。" if locale != "en" else "Servants may not sit examinations."
    elif on_cooldown:
        reason = "本期已应过，须待下一期。" if locale != "en" else "Already attempted this period."
    return {
        "known": bool(system.get("known")),
        "system": system,
        "degrees": list(system.get("degrees") or []),
        "degree": str(exam.get("degree") or ""),
        "attempts": int(exam.get("attempts") or 0),
        "best": str(exam.get("best") or ""),
        "period": period,
        "costBei": COST_BEI,
        "can": not reason,
        "reason": reason,
        "locale": locale,
    }


async def attempt(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    state = await current(session, char, gs, locale)
    if not state["can"]:
        raise ValueError("NOT_ELIGIBLE")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    if float(household.wealth_bei or 0) < COST_BEI:
        raise ValueError("NOT_ENOUGH")
    soc = _soc(char)
    rep = dict(soc.get("reputation") or {})
    local = int(rep.get("local", 50) or 50)
    clan = int(rep.get("clan", 50) or 50)
    merit = int(soc.get("merit") or 0)
    study = min(10, int(soc.get("studyPoints") or 0))
    raw = "{}:{}:{}".format(char.id, int(gs) // 3600, len(state["degrees"]))
    noise = int(hashlib.sha256(raw.encode()).hexdigest()[:4], 16) / 65535.0
    score = round(0.42 + (local - 50) * 0.004 + (clan - 50) * 0.002 + merit * 0.008 + study * 0.006 + noise * 0.20, 3)
    degrees = state["degrees"]
    idx = 0 if score >= 0.55 else -1
    if score >= 0.70:
        idx = 1
    if score >= 0.82:
        idx = 2
    if idx >= len(degrees):
        idx = len(degrees) - 1
    household.wealth_bei = round(float(household.wealth_bei or 0) - COST_BEI, 2)
    exam = dict(soc.get("exam") or {})
    exam["attempts"] = int(exam.get("attempts") or 0) + 1
    exam["lastPeriod"] = era_fiscal.current_period(gs)
    outcome = "pass" if idx >= 0 else "fail"
    if idx >= 0:
        degree = degrees[idx]
        exam["degree"] = degree
        exam["best"] = degrees[max(idx, degrees.index(exam["best"]) if exam.get("best") in degrees else 0)]
        rep["local"] = min(100, local + 2)
        rep["clan"] = min(100, clan + 1)
        soc["merit"] = merit + 1
        # 科名入功业：登第会被记住，并在后续叙事里被回读（P1-7 功业进 prompt）。
        try:
            from . import honor as honor_mod

            await honor_mod.inscribe(
                session, char, code="exam.pass.{}".format(degree), title="科名·" + degree,
                text="应举得中{}。".format(degree), source_kind="exam",
                source_id="{}:{}".format(char.id, int(exam.get("attempts") or 0)),
                game_seconds=int(gs),
            )
        except Exception:
            pass
        # 登第之后，门楣与乡评都在等下一步：留一条可追踪、可回收的未了后果。
        session.add(models.LifeConsequence(
            id=new_id("lc"), character_id=char.id, source_kind="exam",
            source_id="{}:{}".format(char.id, int(exam.get("attempts") or 0)), code="exam.pass",
            domain="society",
            summary_zh="你登第{}，门楣与乡评都在等你的下一步。".format(degree),
            summary_en="You passed the examination ({}); your house and neighbours now await your next step.".format(degree),
            severity=0.4, status="pending", due_game_seconds=int(gs) + 10 * 86_400,
            effects={"memory": "登第{}。".format(degree)},
        ))
    else:
        degree = ""
        rep["local"] = max(0, local - 1)
    soc["reputation"] = rep
    soc["exam"] = exam
    _save(char, soc)
    attrs = dict(char.attributes or {})
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 10)
    attrs["activity"] = act
    char.attributes = attrs
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="exam.attempt",
        payload={"outcome": outcome, "score": score, "degree": degree, "module": state["system"].get("moduleId")},
        game_seconds=int(gs),
    ))
    if en:
        text = ("You submitted to the examination. Result: {}. The degree is {}.".format(outcome, degree) if outcome == "pass" else "You submitted to the examination. Result: fail. The examiners did not take your paper.")
    else:
        text = ("你递了名帖，入了考场。放榜时，你中了{}。".format(degree) if outcome == "pass" else "你递了名帖，入了考场。放榜时，没有你的名字。")
    return {"outcome": outcome, "score": score, "degree": degree, "text": text, "state": await current(session, char, gs, locale)}
