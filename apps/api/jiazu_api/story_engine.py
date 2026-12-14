"""主线引擎：把各系统事件收束为一条「起念→受阻→反转→收束」的人生主线。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id

GS_DAY = 86_400

STAGE_LABELS = [
    (0, "起念", "Inciting", "一件事被摆到面前"),
    (1, "受阻", "Obstacle", "旧路被堵，代价出现"),
    (2, "反转", "Reversal", "局势被一次胜负、秘密或人情翻过来"),
    (3, "收束", "Closure", "做出选择，承担后果"),
]

DOMAIN_MAP = (
    ("exam", "politics"), ("career", "politics"), ("censor", "politics"),
    ("law", "suspense"),
    ("battle", "military"), ("military", "military"), ("frontier", "military"),
    ("caravan", "society"), ("shipping", "society"), ("trade", "society"),
    ("disaster", "family"), ("clan", "family"), ("public_event", "family"),
    ("family", "family"),
    ("fiscal", "society"),
    ("ritual", "culture"), ("banquet", "culture"), ("festival", "culture"),
    ("school", "culture"), ("achievement", "culture"),
)

NEGATIVE = {"fail", "lost", "backfire", "rejected", "refused"}
POSITIVE = {"pass", "won", "accepted", "resolved", "mediated", "committed"}

# 只有“会改变一生走向”的事件才推动主线；日常怀孕/缴费/读书不单独当主线起点。
MAJOR_TYPES = {
    "exam.attempt", "career.appointed", "battle.join", "law.case",
    "disaster.relief", "public_event.contribute", "censor.remonstrate",
    "caravan.return", "shipping.return", "clan.buy_land", "clan.scholarship",
    "family.married", "family.child", "family.inheritance",
    "fiscal.corvee", "achievement.claim",
}


def _domain_for(event_type: str) -> Optional[str]:
    for prefix, domain in DOMAIN_MAP:
        if event_type.startswith(prefix):
            return domain
    return None


def _summary(event: models.Event) -> str:
    payload = event.payload or {}
    et = str(event.type or "")
    if et == "family.married":
        return "成婚"
    if et == "family.child":
        return "得子女"
    if et == "family.inheritance":
        return "承继家业"
    if et == "world_event.contribute":
        return "为天下大事出力"
    if et == "public_event.contribute":
        return "为地方公共事件出力"
    if et == "clan.relief_approved":
        return "义庄支领获准"
    if et == "exam.attempt":
        return "应举{}".format("中" if payload.get("outcome") == "pass" else "落")
    if et == "career.appointed":
        return "除为{}".format(payload.get("label") or "官")
    if et == "battle.join":
        return "出战，{}".format("得胜" if payload.get("won") else "失利")
    if et == "law.case":
        return "涉讼，{}".format(payload.get("outcome") or "")
    if et == "disaster.relief":
        return "出资赈济"
    if et == "public_event.contribute":
        return "为公共事件出资"
    if et == "censor.remonstrate":
        return "上疏，{}".format(payload.get("outcome") or "")
    if et in ("caravan.return", "shipping.return"):
        return "商旅归来，货值 {}".format(payload.get("returned") or "")
    if et == "clan.buy_land":
        return "义庄置族田"
    if et == "clan.contribute":
        return "向义庄捐输"
    if et == "fiscal.pay":
        return "纳赋税"
    if et == "fiscal.corvee":
        return "应役"
    if et == "achievement.claim":
        return "得称号「{}」".format(payload.get("title") or "")
    if et == "ritual.perform":
        return "行礼"
    if et == "banquet.hold":
        return "设宴"
    if et == "school.study":
        return "读书"
    return et.split(".")[-1]


def _is_positive(event: models.Event) -> bool:
    payload = event.payload or {}
    out = str(payload.get("outcome") or "")
    if out in POSITIVE:
        return True
    if payload.get("won") is True or payload.get("resolved") is True:
        return True
    if str(event.type or "") in ("career.appointed", "exam.attempt") and out == "pass":
        return True
    return False


def _is_negative(event: models.Event) -> bool:
    payload = event.payload or {}
    out = str(payload.get("outcome") or "")
    if out in NEGATIVE or payload.get("won") is False:
        return True
    if str(event.type or "") == "exam.attempt" and out == "fail":
        return True
    return False


def _stage(step: int) -> Dict[str, Any]:
    for s, zh, en, meaning in STAGE_LABELS:
        if s == int(step):
            return {"step": s, "zh": zh, "en": en, "meaning": meaning}
    return {"step": 0, "zh": "起念", "en": "Inciting", "meaning": ""}


def _soc(char: models.Character) -> Dict[str, Any]:
    return dict((char.attributes or {}).get("society") or {})


def _save_soc(char: models.Character, soc: Dict[str, Any]) -> None:
    attrs = dict(char.attributes or {})
    attrs["society"] = soc
    char.attributes = attrs


async def _mainline(session: AsyncSession, char: models.Character) -> Optional[models.DramaThread]:
    rows = list((await session.execute(
        select(models.DramaThread)
        .where(models.DramaThread.character_id == char.id)
        .where(models.DramaThread.title.like("主线·%"))
        .order_by(models.DramaThread.created_at.desc())
        .limit(1)
    )).scalars().all())
    return rows[0] if rows else None


async def _create(session: AsyncSession, char: models.Character, event: models.Event, domain: str) -> models.DramaThread:
    thread = models.DramaThread(
        id=new_id("dt"), character_id=char.id, domain=domain,
        title="主线·{}".format(_summary(event)),
        stakes="这件事已经落到你身上；你怎样走，会改变往后的日子。",
        actors=[], clock=_stage(0)["zh"], clues=[], outcomes=[], status="active", step=0,
    )
    session.add(thread)
    await session.flush()
    return thread


STAGE_EFFECTS = {
    ("obstacle", "politics"): {"reputation": {"local": -1}, "memory": "仕途上碰了壁，旧路不像原先那样好走。"},
    ("obstacle", "suspense"): {"reputation": {"local": -2}, "memory": "官司或纠纷没有按你想的走，暗处还有人看着。"},
    ("obstacle", "military"): {"attributes": {"body": {"health": -2}}, "memory": "兵事留下伤，也留下一个不甘。"},
    ("obstacle", "society"): {"wealth": -1.0, "memory": "钱与路都紧了，往后要重新算账。"},
    ("obstacle", "family"): {"reputation": {"clan": -1}, "memory": "家里的事压下来，亲情被摆上了秤。"},
    ("obstacle", "culture"): {"memory": "礼数与学问没有替你解围，反而照见了短处。"},
    ("reversal", "politics"): {"reputation": {"local": 2, "honor": 1}, "memory": "一次机会翻了盘，旁人重新看你。"},
    ("reversal", "suspense"): {"attributes": {"insight": 2}, "memory": "你摸到了秘密的边，局势忽然不同。"},
    ("reversal", "military"): {"reputation": {"honor": 2}, "wealth": 2.0, "memory": "一场胜负把你推到人前。"},
    ("reversal", "society"): {"wealth": 2.0, "memory": "商旅/人情带来一次转机，账上有了活钱。"},
    ("reversal", "family"): {"reputation": {"clan": 2}, "memory": "家里的人重新站到你这边。"},
    ("reversal", "culture"): {"attributes": {"insight": 2}, "memory": "一句礼法或一本书，替你把局面说开了。"},
}


def _consequence_for(event: models.Event, step: int) -> Dict[str, Any]:
    et = str(event.type or "")
    domain = _domain_for(et) or "society"
    stage = "obstacle" if step == 1 else "reversal"
    base = dict(STAGE_EFFECTS.get((stage, domain)) or {})
    base.setdefault("memory", "主线{}：{}".format(_stage(step)["zh"], _summary(event)))
    effect = {"memory": str(base.pop("memory"))}
    effect.update(base)
    return {
        "code": "story.{}.{}".format(stage, domain),
        "severity": 0.45 if stage == "obstacle" else 0.6,
        "effects": effect,
        "summaryZh": "主线{}：{}".format(_stage(step)["zh"], _summary(event)),
        "summaryEn": "Mainline {}: {}".format(_stage(step)["en"], _summary(event)),
    }


async def sync(session: AsyncSession, char: models.Character, gs: int) -> Dict[str, Any]:
    """扫描未处理的系统事件，推进主线；幂等，可反复调用。"""
    soc = _soc(char)
    seen = [str(x) for x in (soc.get("storyEvents") or [])][-40:]
    rows = list((await session.execute(
        select(models.Event)
        .where(models.Event.character_id == char.id)
        .where(models.Event.type.not_in(("llm.call", "action.effect", "action")))
        .order_by(models.Event.game_seconds.asc(), models.Event.created_at.asc())
        .limit(80)
    )).scalars().all())
    processed: List[str] = []
    for event in rows:
        et = str(event.type or "")
        if not _domain_for(et) or et not in MAJOR_TYPES:
            continue
        if event.id in seen or event.id in processed:
            continue
        domain = _domain_for(et) or "society"
        thread = await _mainline(session, char)
        if thread is not None and any(bad in str(thread.title or "") for bad in ("pregnancy", "society.finance", "fiscal.pay")):
            thread.status = "resolved"
            thread = None
        if thread is None or thread.status != "active":
            thread = await _create(session, char, event, domain)
            processed.append(event.id)
            continue
        step = int(thread.step or 0)
        used = False
        if step == 0:
            step = 1
            used = True
        elif step == 1:
            if _is_positive(event):
                step = 2
                used = True
            elif _is_negative(event):
                # 连续受阻：记一条线索，仍停在受阻
                clues = list(thread.clues or [])
                clues.append("又一层阻力：{}".format(_summary(event)))
                thread.clues = clues[-6:]
                used = True
        elif step == 2:
            if _is_positive(event):
                step = 3
                used = True
        if used:
            thread.step = step
            thread.clock = _stage(step)["zh"]
            outcomes = list(thread.outcomes or [])
            outcomes.append({"stage": _stage(step)["zh"], "event": _summary(event), "eventType": et})
            thread.outcomes = outcomes[-10:]
            if step in (1, 2):
                c = _consequence_for(event, step)
                session.add(models.LifeConsequence(
                    id=new_id("lc"), character_id=char.id, source_kind="story",
                    source_id=event.id, code=c["code"], domain="drama",
                    summary_zh=c["summaryZh"], summary_en=c["summaryEn"],
                    severity=c["severity"], status="pending",
                    due_game_seconds=int(gs) + (7 if step == 1 else 3) * GS_DAY,
                    effects=c["effects"],
                ))
            if step >= 3:
                thread.status = "resolved"
                session.add(models.Event(
                    id=new_id("ev"), character_id=char.id, type="story.closure",
                    payload={"title": thread.title, "outcomes": thread.outcomes},
                    game_seconds=int(gs),
                ))
        processed.append(event.id)
    if processed:
        soc["storyEvents"] = (seen + processed)[-40:]
        _save_soc(char, soc)
    thread = await _mainline(session, char)
    if thread is not None:
        st = _stage(int(thread.step or 0))
        return {
            "active": thread.status == "active",
            "threadId": thread.id, "title": thread.title, "domain": thread.domain,
            "step": int(thread.step or 0), "stage": st,
            "stakes": thread.stakes, "outcomes": list(thread.outcomes or [])[-4:],
            "conflict": {0: 2, 1: 3, 2: 5, 3: 1}.get(int(thread.step or 0), 2),
            "nextHint": {
                0: "让这件事变成真正的难题。", 1: "必须付出代价；旧路走不通了。",
                2: "局势已翻过来；做一次选择，承受它。", 3: "收束这条线，留下余波。",
            }.get(int(thread.step or 0), ""),
            "epilogue": "；".join(str(o.get("event") or "") for o in (thread.outcomes or [])[-3:] if isinstance(o, dict)),
        }
    return {"active": False, "step": 0, "stage": _stage(0), "title": "", "conflict": 2, "epilogue": ""}


async def state(session: AsyncSession, char: models.Character, gs: int) -> Dict[str, Any]:
    return await sync(session, char, gs)
