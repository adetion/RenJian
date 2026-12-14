"""本世生平：从已发生的事件、选择、因果与未了之事中抽出“起承转合”。

只使用真实发生的数据，不编造；用于游戏内「生平」面板与叙事事实注入。
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import life_archive, models

GS_YEAR = 31_556_952

PHASES = [
    ("dawn", "起 · 少年", "Dawn · youth", 0, 18),
    ("rise", "承 · 而立", "Rise · prime", 18, 35),
    ("turn", "转 · 不惑", "Turn · middle", 35, 55),
    ("close", "合 · 暮年", "Close · late", 55, 200),
]

SIGNIFICANCE = {
    "exam.attempt": 3, "career.appointed": 3, "battle.join": 3,
    "law.case": 2, "disaster.relief": 2, "public_event.contribute": 2,
    "family.married": 3, "family.child": 3, "family.inheritance": 3,
    "clan.buy_land": 2, "clan.contribute": 1, "clan.scholarship": 2,
    "military.pay": 1, "military.patrol": 2, "frontier.patrol": 2,
    "fiscal.pay": 1, "fiscal.corvee": 2, "school.study": 1,
    "ritual.perform": 1, "banquet.hold": 1, "censor.remonstrate": 3,
    "caravan.return": 2, "shipping.return": 2, "festival.join": 1,
    "achievement.claim": 2, "society.finance": 1,
    "family.marry": 3, "family.adopt": 3, "family.heir": 2,
    "family.teach": 1, "family.coming_of_age": 2, "family.child_independent": 3,
    "world_event.contribute": 2, "world.district_visit": 1, "clan.apply_relief": 1,
    "clan.relief_approved": 2, "clan.rules_updated": 2,
}


def _sig(event_type: str) -> int:
    if event_type in SIGNIFICANCE:
        return SIGNIFICANCE[event_type]
    if event_type.startswith(("family.", "career.", "drama.", "honor.")):
        return 2
    return 1


def _summarize(event: models.Event) -> str:
    payload = event.payload or {}
    et = str(event.type or "")
    if et == "exam.attempt":
        return "应举{}：{}".format("中" if payload.get("outcome") == "pass" else "落", payload.get("degree") or "")
    if et == "career.appointed":
        return "除为{}".format(payload.get("label") or payload.get("office") or "官")
    if et == "battle.join":
        return "随军出战，{}".format("得胜" if payload.get("won") else "失利")
    if et == "law.case":
        return "涉讼：{}".format(payload.get("outcome") or "")
    if et == "disaster.relief":
        return "出赀赈济"
    if et == "public_event.contribute":
        kind = str(payload.get("kind") or "money")
        return "为地方公共事件{}".format({"money": "出资", "grain": "出粮", "labor": "出工"}.get(kind, "出力"))
    if et == "world_event.contribute":
        return "为天下大事出力{}".format(payload.get("fund") or "")
    if et == "world.district_visit":
        return "初到{}".format(payload.get("district") or "此地")
    if et in ("family.married", "family.marry", "family.player_married", "family.festival_wedding", "family.six_rites_married"):
        return "成婚"
    if et in ("family.child", "family.child_born", "family.player_child_born", "family.birth"):
        return "得子女"
    if et == "family.child_grown":
        return "子女长大"
    if et == "family.child_milestone":
        return "子女学业：{}".format(payload.get("label") or "")
    if et == "family.split":
        return "分家"
    if et in ("family.zong_meeting", "family.meeting"):
        return "族会：{}".format(payload.get("topic") or payload.get("decision") or "")
    if et in ("family.adopted",):
        return "过继子女"
    if et == "family.proposed":
        return "议婚"
    if et == "family.proposal_declined":
        return "婚事未成"
    if et == "family.pregnancy_started":
        return "有孕"
    if et == "family.pregnancy_responded":
        return "议定生育"
    if et == "family.inheritance":
        return "承继家业"
    if et == "family.adopt":
        return "过继子女"
    if et == "family.heir":
        return "立嗣"
    if et == "family.teach":
        return "教子"
    if et == "family.coming_of_age":
        return "子女行成年礼"
    if et == "family.child_independent":
        return "子女分家另过"
    if et == "clan.apply_relief":
        return "向义庄申请支领"
    if et == "clan.relief_approved":
        return "义庄支领获准"
    if et == "clan.rules_updated":
        return "修订族规"
    if et == "clan.contribute":
        return "向宗族义庄捐输 {}".format(payload.get("amount") or "")
    if et == "clan.buy_land":
        return "义庄置族田 {} 亩".format(payload.get("mu") or "")
    if et == "clan.scholarship":
        return "领义庄助学"
    if et == "fiscal.pay":
        return "纳赋税 {}".format(payload.get("due") or "")
    if et == "fiscal.corvee":
        return "应役"
    if et == "censor.remonstrate":
        return "上疏，{}".format(payload.get("outcome") or "")
    if et == "caravan.return":
        return "商队归来，货值 {}".format(payload.get("returned") or "")
    if et == "shipping.return":
        return "船运归来，货值 {}".format(payload.get("returned") or "")
    if et == "school.study":
        return "读书进学"
    if et == "ritual.perform":
        return "行礼：{}".format(payload.get("rite") or "")
    if et == "banquet.hold":
        return "设宴待客"
    if et == "military.patrol":
        return "随军巡防"
    if et == "frontier.patrol":
        return "巡边"
    if et == "festival.join":
        return "赴节"
    if et == "achievement.claim":
        return "得称号「{}」".format(payload.get("title") or "")
    if et == "society.finance":
        return "办理钱法：{}".format(payload.get("action") or "")
    text = life_archive._event_text(event)
    return str(text or et)[:160]


async def _events(session: AsyncSession, char: models.Character, limit: int = 160) -> List[models.Event]:
    rows = list((await session.execute(
        select(models.Event)
        .where(models.Event.character_id == char.id)
        .where(models.Event.type.not_in(("llm.call", "action.effect", "action")))
        .order_by(models.Event.game_seconds.asc(), models.Event.created_at.asc())
        .limit(limit)
    )).scalars().all())
    return rows


def _phase_of(age: int) -> Tuple[str, str, str]:
    for key, zh, en, lo, hi in PHASES:
        if lo <= age < hi:
            return key, zh, en
    return "unknown", "未分期", "Unstaged"


async def overview(session: AsyncSession, char: models.Character, locale: str = "zh", gs: int = 0) -> Dict[str, Any]:
    en = locale == "en"
    mainline: Dict[str, Any] = {}
    try:
        from . import story_engine
        mainline = await story_engine.state(session, char, int(gs or 0))
    except Exception:
        mainline = {}
    rows = await _events(session, char)
    birth = int(char.birth_gy or 0)
    beats: List[Dict[str, Any]] = []
    for e in rows:
        age = max(0, int(int(e.game_seconds or 0) // GS_YEAR) - birth)
        key, zh, en_phase = _phase_of(age)
        beats.append({
            "phase": key, "phaseZh": zh, "phaseEn": en_phase,
            "age": age, "year": int(int(e.game_seconds or 0) // GS_YEAR),
            "type": e.type, "text": _summarize(e), "significance": _sig(str(e.type)),
        })
    # 选择：命途契约的结果也进入生平
    try:
        choices = list((await session.execute(select(models.ChoiceRecord).where(models.ChoiceRecord.character_id == char.id))).scalars().all())
        for c in choices:
            beats.append({
                "phase": "choice", "phaseZh": "抉择", "phaseEn": "Choice",
                "age": None, "year": None, "type": "choice",
                "text": "你选择了「{}」".format(c.choice_label or c.choice_id),
                "significance": 3,
            })
    except Exception:
        pass
    # 章：每阶段取最重要的 3 件
    chapters: List[Dict[str, Any]] = []
    for key, zh, en_phase, lo, hi in PHASES:
        stage = [b for b in beats if b["phase"] == key]
        stage.sort(key=lambda b: (-b["significance"], b["year"] or 0))
        picked = sorted(stage[:3], key=lambda b: b["year"] or 0)
        chapters.append({"key": key, "titleZh": zh, "titleEn": en_phase, "beats": picked})
    # 若少年/暮年不足，用最近的普通事件补一手，避免空章太多
    ordinary = [b for b in beats if b["phase"] not in [p[0] for p in PHASES]]
    for ch in chapters:
        if not ch["beats"] and ordinary:
            ch["beats"] = [ordinary.pop(0)]
    # 转点：全局最重要的五件
    top = sorted(beats, key=lambda b: (-b["significance"], b["year"] or 0))[:5]
    # 未了之事
    threads = list((await session.execute(select(models.DramaThread).where(models.DramaThread.character_id == char.id, models.DramaThread.status == "active"))).scalars().all())
    pending = list((await session.execute(select(models.LifeConsequence).where(models.LifeConsequence.character_id == char.id, models.LifeConsequence.status == "pending").limit(6))).scalars().all())
    dna = (await session.execute(select(models.CharacterDNA).where(models.CharacterDNA.character_id == char.id))).scalar_one_or_none()
    theme = ""
    if dna is not None and isinstance(dna.secret, dict):
        theme = str(dna.secret.get("text") or "")[:120]
    thread_titles = [str(t.title or "") for t in threads if t.title]
    if thread_titles:
        theme = "；".join(thread_titles[:2])
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    places: List[Dict[str, Any]] = []
    try:
        scene_rows = list((await session.execute(
            select(models.Scene.place_label)
            .where(models.Scene.character_id == char.id)
            .where(models.Scene.place_label != "")
            .order_by(models.Scene.game_seconds.asc())
            .limit(600)
        )).scalars().all())
        counts: Dict[str, int] = {}
        first: Dict[str, int] = {}
        for idx, label in enumerate(scene_rows):
            name = str(label or "").strip()
            if not name:
                continue
            counts[name] = counts.get(name, 0) + 1
            first.setdefault(name, idx)
        for name, n in sorted(counts.items(), key=lambda kv: (-kv[1], first[kv[0]]))[:8]:
            places.append({"label": name, "visits": n, "age": None})
    except Exception:
        places = []
    return {
        "theme": theme,
        "ageGy": round(float(char.age_gy or 0), 1),
        "phase": next((zh if not en else en_phase for key, zh, en_phase, lo, hi in PHASES if lo <= float(char.age_gy or 0) < hi), ""),
        "chapters": chapters,
        "turningPoints": [
            {"age": b["age"], "year": b["year"], "text": b["text"], "type": b["type"]}
            for b in top
        ],
        "unresolved": {
            "threads": [{"title": t.title, "stakes": t.stakes, "step": t.step} for t in threads],
            "consequences": [{"summary": (c.summary_zh if not en else c.summary_en) or c.code} for c in pending],
            "debtBei": round(float(getattr(household, "debt_bei", 0) or 0), 2) if household is not None else 0.0,
        },
        "mainline": mainline,
        "places": places,
        "beatCount": len(beats),
        "locale": locale,
    }


async def recent_beats(session: AsyncSession, char: models.Character, limit: int = 4) -> List[str]:
    rows = await _events(session, char, limit=limit * 3)
    rows = rows[-limit * 2:]
    picked = sorted(rows, key=lambda e: (int(e.game_seconds or 0), str(e.id)))
    return [_summarize(e) for e in picked[-limit:]]


async def pending_threads(session: AsyncSession, char: models.Character, limit: int = 4) -> List[str]:
    """当前未了之事：活跃命途线 + 待兑现后果，供场景生成做连续性。"""
    out: List[str] = []
    try:
        rows = list((await session.execute(
            select(models.DramaThread)
            .where(models.DramaThread.character_id == char.id)
            .where(models.DramaThread.status == "active")
            .order_by(models.DramaThread.updated_at.desc())
            .limit(limit)
        )).scalars().all())
        for t in rows:
            out.append(str(t.title or ""))
    except Exception:
        pass
    try:
        rows = list((await session.execute(
            select(models.LifeConsequence)
            .where(models.LifeConsequence.character_id == char.id)
            .where(models.LifeConsequence.status == "pending")
            .order_by(models.LifeConsequence.created_at.desc())
            .limit(limit)
        )).scalars().all())
        for c in rows:
            out.append(str(c.summary_zh or c.code or ""))
    except Exception:
        pass
    seen = set()
    unique = []
    for x in out:
        if x and x not in seen:
            seen.add(x)
            unique.append(x)
    return unique[:limit]
