"""史册提要：把散落的因果、事件、礼制、关系归纳成可读的一生。

不是正史，也不虚构；只从已发生的 LifeMark / Event / ChronicleEntry /
LifeConsequence / Ritual / LifeArchive / Memory 中提炼。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models

GS_YEAR = 31_556_952

DOMAIN_LABELS = {
    "family": ("家", "Family"),
    "relationship": ("缘", "Ties"),
    "health": ("身", "Body"),
    "wealth": ("财", "Wealth"),
    "reputation": ("名", "Name"),
    "inner": ("心", "Inner"),
    "knowledge": ("识", "Knowledge"),
    "office": ("仕", "Office"),
    "military": ("武", "Arms"),
    "world": ("世", "World"),
    "livelihood": ("业", "Livelihood"),
    "status": ("位", "Standing"),
    "memory": ("忆", "Memory"),
}

CHAPTERS = (
    (0, 12, "幼年", "Childhood"),
    (12, 18, "少年", "Youth"),
    (18, 35, "成家立业", "Marriage & Work"),
    (35, 120, "中年之后", "Later Life"),
)

# 这些事件比普通动作更值得进“一生节点”

EVENT_LABELS = {
    "family.player_married": ("成婚", "Marriage"),
    "family.married": ("成婚", "Marriage"),
    "family.child_born": ("添丁", "A child is born"),
    "character.incarnated": ("降生", "Life begins"),
    "world.drought": ("大旱", "Drought"),
    "world.flood": ("大水", "Flood"),
    "world.locust": ("蝗灾", "Locusts"),
    "world.cold": ("严寒", "Cold"),
    "world.snow": ("大雪", "Snow"),
    "family.child_born": ("孩子出生", "A child is born"),
    "family.proposal": ("提亲", "A proposal"),
    "family.proposal_declined": ("回绝亲事", "A proposal declined"),
    "family.pregnancy_started": ("有孕", "With child"),
    "family.pregnancy_responded": ("答复求子", "Answered a proposal for a child"),
    "family.birth": ("生产", "Birth"),
    "family.split": ("分家", "Household split"),
    "family.meeting": ("族议", "Clan meeting"),
    "family.adopt": ("过继", "Adoption"),
    "family.item_gift": ("赠物", "A gift"),
    "ritual.completed": ("行礼", "A rite completed"),
    "ritual.start": ("起礼", "A rite begun"),
    "history.impact": ("世变及身", "The world reached you"),
    "life.born": ("降生", "Birth"),
    "life.death": ("身死", "Death"),
    "chapter": ("卷", "Chapter"),
    "culture.market": ("市井", "Market"),
    "trade.buy": ("行商买入", "Bought goods"),
    "trade.sell": ("行商卖出", "Sold goods"),
    "career.practice": ("习艺", "Practice"),
    "drama.choice": ("抉择", "A choice"),
}
TITLE_LABELS = {
    "history.impact": ("世变及身", "The world reached you"),
    "encounter.approach": ("一次相遇", "An encounter"),
    "religion.taboo": ("守戒", "A taboo kept"),
    "religion.join": ("入社", "Joined a cult"),
    "community.contribute": ("里中出力", "Served the community"),
    "drama.choose": ("命途抉择", "A fateful choice"),
    "trade.buy": ("行商进货", "Bought goods"),
    "trade.sell": ("行商出货", "Sold goods"),
    "family.pregnancy": ("有孕", "With child"),
    "family.birth": ("生子", "Birth"),
    "family.child": ("添丁", "A child"),
    "family.propose": ("提亲", "A proposal"),
    "family.wedding": ("成婚", "Marriage"),
    "family.married": ("成婚", "Marriage"),
    "family.child_born": ("添丁", "A child is born"),
    "character.incarnated": ("降生", "Life begins"),
    "world.drought": ("大旱", "Drought"),
    "world.locust": ("蝗灾", "Locusts"),
    "family.marry": ("成婚", "Marriage"),
    "ritual.completed": ("行礼", "A rite"),
    "life.born": ("降生", "Born"),
    "life.death": ("入史", "Death"),
    "career.practice": ("习艺", "Practice"),
    "society.finance": ("借贷", "A loan"),
    "market.trade": ("市井", "Market"),
}

LOW_SIGNAL_TYPES = {
    "daily.letter", "monthly.review", "command.executed", "life.consequence.resolved",
    "character.years_passed", "narration", "action.effect", "world.simulation",
    "ritual.completed",
}

STATUS_LABELS = {
    "first_life_grace": ("首世之护", "first-life grace"),
    "history_wounded": ("为世所伤", "wounded by history"),
    "expecting": ("有孕", "with child"),
    "has_child": ("有子女", "has children"),
    "has_heir": ("有后", "has an heir"),
    "married": ("已婚", "married"),
    "widowed": ("丧偶", "widowed"),
}

ACTION_LABELS = {
    "look": ("看", "look"), "listen": ("听", "listen"), "ask": ("问", "ask"),
    "wait": ("等", "wait"), "sit": ("坐", "sit"), "greet": ("招呼", "greet"),
    "salute": ("请安", "salute"), "help": ("帮", "help"), "walk": ("走", "walk"),
    "sleep": ("睡", "sleep"), "eat": ("吃", "eat"), "drink": ("喝", "drink"),
    "farm": ("下田", "farm"), "read": ("读", "read"), "practice": ("习字", "practice"),
    "market_go": ("入市", "go to market"), "cook": ("做饭", "cook"),
    "continue": ("续做", "continue"), "wait_dawn": ("候晨", "wait for dawn"),
    "rest": ("歇息", "rest"), "study": ("读书", "study"), "sweep": ("洒扫", "sweep"),
    "fetch_water": ("汲水", "fetch water"), "chop_wood": ("劈柴", "chop wood"),
    "feed": ("喂养", "feed"), "market_buy": ("买物", "buy"), "market_sell": ("卖物", "sell"),
    "practice": ("习练", "practice"), "read": ("读书", "read"), "wash": ("洗濯", "wash"),
}

KIND_WEIGHT = {
    "family": 1.0, "ritual": 1.0, "world": 0.9, "life": 0.9,
    "encounter": 0.65, "trade": 0.55, "market": 0.55, "community": 0.6,
    "religion": 0.6, "drama": 0.6, "career": 0.65, "society": 0.6,
    "memory": 0.6, "omen": 0.55, "contract": 0.55, "sync": 0.5,
    "item": 0.45, "action": 0.18, "letter": 0.3,
}


def _age_of(char: models.Character, gs: int) -> float:
    try:
        age = float(char.age_gy or 0.0)
    except Exception:
        age = 0.0
    # age_gy 是生活时钟维护的权威年龄；只有在尚未写入年龄时，才用出生时刻兜底。
    if age <= 0.05 and char.birth_game_seconds:
        age = max(0.0, (int(gs) - int(char.birth_game_seconds)) / GS_YEAR)
    return max(0.0, min(age, 120.0))


def _event_age(char: models.Character, gs: int, event_gs: int, now_age: float) -> float:
    # 旧存档的 birth_game_seconds 可能不完整；以当前年龄为锚，按事件先后偏移并夹在本世内。
    base = now_age + (int(event_gs or 0) - int(gs)) / GS_YEAR
    return round(max(0.0, min(base, now_age)), 1)


def _chapter(age: float) -> tuple:
    for lo, hi, zh, en in CHAPTERS:
        if lo <= age < hi:
            return zh, en
    return CHAPTERS[-1][2], CHAPTERS[-1][3]


def _domain_label(domain: Optional[str], locale: str) -> str:
    zh, en = DOMAIN_LABELS.get(domain or "", (domain or "", domain or ""))
    return en if locale == "en" else zh


def _clean(text: Any, limit: int = 180) -> str:
    return " ".join(str(text or "").split())[:limit]



def _event_text(e: models.Event, locale: str) -> str:
    payload = dict(e.payload or {})
    et = str(e.type or "")
    if et in ("family.married", "family.player_married"):
        name = payload.get("spouseName") or payload.get("name") or payload.get("brideName") or payload.get("groomName") or ""
        return ("与{}成婚".format(name) if not locale == "en" else "Married {}".format(name)) if name else ("成婚" if locale != "en" else "Marriage")
    if et == "family.child_born":
        name = payload.get("childName") or payload.get("name") or ""
        return ("孩子{}出生".format(name) if not locale == "en" else "A child was born: {}".format(name)) if name else ("添丁" if locale != "en" else "A child")
    if et == "character.incarnated":
        return "此生降生" if locale != "en" else "This life began"
    if et.startswith("world."):
        for key in ("text", "summary", "message"):
            val = payload.get(key)
            if isinstance(val, str) and val.strip():
                return _clean(val, 220)
        zh, en = EVENT_LABELS.get(et, (et, et))
        return en if locale == "en" else zh
    for key in ("text", "summary", "message", "result", "topic", "action", "choice"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return _clean(val, 220)
    for key in ("childName", "spouseName", "targetName", "fromName", "name"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return _clean(val, 120)
    zh, en = EVENT_LABELS.get(str(e.type), (str(e.type), str(e.type)))
    return en if locale == "en" else zh


def _title_label(title: str, locale: str) -> str:
    raw = str(title or "")
    zh, en = TITLE_LABELS.get(raw, (raw, raw))
    return en if locale == "en" else zh


def _action_label(title: str, locale: str) -> str:
    raw = str(title or "")
    key = raw.split(".", 1)[1] if raw.startswith("action.") else raw
    zh, en = ACTION_LABELS.get(key, ("行事", "something"))
    return en if locale == "en" else zh

def _title_age(title: str, age: float) -> float:
    if str(title or "") in ("character.incarnated", "life.born", "降生"):
        return 0.0
    return age


def _importance(mark: models.LifeMark) -> float:
    meta = mark.meta or {}
    try:
        severity = float(meta.get("severity") or 0.0)
    except Exception:
        severity = 0.0
    base = KIND_WEIGHT.get(str(mark.kind or ""), 0.3)
    bonus = 0.2 if str(mark.kind or "") in ("family", "ritual", "life", "world") else 0.0
    return severity + base + bonus


async def build_digest(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    now_age = _age_of(char, gs)
    # 1) 人生痕迹：每个动作都有，但这里只取有余波的。
    marks = list(
        (
            await session.execute(
                select(models.LifeMark)
                .where(models.LifeMark.character_id == char.id)
                .order_by(models.LifeMark.game_seconds.asc())
                .limit(600)
            )
        )
        .scalars()
        .all()
    )
    # 2) 重大世界/家族事件
    events = list(
        (
            await session.execute(
                select(models.Event)
                .where(models.Event.character_id == char.id)
                .order_by(models.Event.game_seconds.asc())
                .limit(300)
            )
        )
        .scalars()
        .all()
    )
    # 3) 礼制
    rituals = list(
        (
            await session.execute(
                select(models.RitualInstance)
                .where(
                    (models.RitualInstance.subject_character_id == char.id)
                    | (models.RitualInstance.host_character_id == char.id)
                )
                .where(models.RitualInstance.state.in_(("completed", "degraded")))
                .order_by(models.RitualInstance.completed_game_seconds.asc())
                .limit(60)
            )
        )
        .scalars()
        .all()
    )
    # 4) 未了后果
    pending = list(
        (
            await session.execute(
                select(models.LifeConsequence)
                .where(models.LifeConsequence.character_id == char.id)
                .where(models.LifeConsequence.status == "pending")
                .where(models.LifeConsequence.severity >= 0.2)
                .order_by(models.LifeConsequence.due_game_seconds.asc())
                .limit(8)
            )
        )
        .scalars()
        .all()
    )
    # 5) 亲缘
    spouse = await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
    children = list(
        (
            await session.execute(
                select(models.Character)
                .join(models.LineageEdge, models.LineageEdge.child_identity_id == models.Character.identity_id)
                .where(models.LineageEdge.parent_identity_id == char.identity_id)
                .where(models.Character.life_state.in_(("alive", "dying", "dead")))
                .limit(12)
            )
        )
        .scalars()
        .all()
    )
    # 6) 前世残忆
    past = list(
        (
            await session.execute(
                select(models.Memory)
                .where(models.Memory.character_id == char.id, models.Memory.kind == "past_life")
                .order_by(models.Memory.game_seconds.desc())
                .limit(6)
            )
        )
        .scalars()
        .all()
    )
    archive = (
        await session.execute(select(models.LifeArchive).where(models.LifeArchive.character_id == char.id))
    ).scalar_one_or_none()
    life_memories = list(
        (
            await session.execute(
                select(models.Memory)
                .where(models.Memory.character_id == char.id, models.Memory.kind == "this_life")
                .order_by(models.Memory.game_seconds.asc())
                .limit(120)
            )
        )
        .scalars()
        .all()
    )
    volume = (
        await session.execute(
            select(models.LifeVolume)
            .where(models.LifeVolume.character_id == char.id)
            .order_by(models.LifeVolume.volume_index.desc()).limit(1)
        )
    ).scalar_one_or_none()

    candidates: List[Dict[str, Any]] = []
    seen: set = set()

    def add(item: Dict[str, Any], key: str) -> None:
        if not key or key in seen:
            return
        item["age"] = _title_age(str(item.get("title") or ""), float(item.get("age") or 0))
        seen.add(key)
        candidates.append(item)

    for m in marks:
        title = str(m.title or "")
        if m.kind == "action":
            continue
        if title.startswith("world.simulation"):
            continue
        if title in ("ritual.start", "ritual.step", "ritual.completed") or title.endswith(".start"):
            continue
        if _importance(m) < 0.55:
            continue
        domain = str((m.meta or {}).get("domain") or m.kind or "")
        add(
            {
                "gameSeconds": int(m.game_seconds or 0),
                "gameYear": int(m.game_seconds or 0) // GS_YEAR,
                "age": _event_age(char, gs, int(m.game_seconds or 0), now_age),
                "domain": domain,
                "domainLabel": _domain_label(domain, locale),
                "importance": round(_importance(m), 2),
                "title": _title_label(m.title, locale),
                "text": _clean(m.text, 220),
                "source": "mark",
            },
            _clean(m.text, 220),
        )
    for e in events:
        if e.type in LOW_SIGNAL_TYPES:
            continue
        text = _event_text(e, locale)
        if not text:
            continue
        add(
            {
                "gameSeconds": int(e.game_seconds or 0),
                "gameYear": int(e.game_seconds or 0) // GS_YEAR,
                "age": 0.0 if e.type == "character.incarnated" else _event_age(char, gs, int(e.game_seconds or 0), now_age),
                "domain": "world" if e.type.startswith("history.") else "family",
                "domainLabel": _domain_label("world" if e.type.startswith("history.") else "family", locale),
                "importance": 0.8 if e.type.startswith("history.") else 0.62,
                "title": _title_label(e.type, locale),
                "text": text,
                "source": "event",
            },
            text,
        )
    for m in life_memories:
        text = _clean(m.summary, 220)
        if not text:
            continue
        add(
            {
                "gameSeconds": int(m.game_seconds or 0),
                "gameYear": int(m.game_seconds or 0) // GS_YEAR,
                "age": _event_age(char, gs, int(m.game_seconds or 0), now_age),
                "domain": "inner",
                "domainLabel": _domain_label("inner", locale),
                "importance": 0.58 * float(m.clarity or 0.7),
                "title": "忆",
                "text": text,
                "source": "memory",
            },
            text,
        )
    for r in rituals:
        text = ("你行完了{}。".format(r.title_zh) if not en else "You completed {}.".format(r.title_en or r.title_zh))
        add(
            {
                "gameSeconds": int(r.completed_game_seconds or r.started_game_seconds or 0),
                "gameYear": int(r.completed_game_seconds or r.started_game_seconds or 0) // GS_YEAR,
                "age": round(now_age, 1),
                "domain": "family",
                "domainLabel": _domain_label("family", locale),
                "importance": 0.85,
                "title": r.title_en if en else r.title_zh,
                "text": text,
                "source": "ritual",
            },
            r.id,
        )
    if archive is not None:
        for e in archive.key_events or []:
            text = _clean(e.get("text"), 220)
            if text:
                add(
                    {
                        "gameSeconds": int((e.get("gameYear") or 0) * GS_YEAR),
                        "gameYear": int(e.get("gameYear") or 0),
                        "age": 0.0,
                        "domain": "life",
                        "domainLabel": _domain_label("life", locale),
                        "importance": 1.0,
                        "title": e.get("kind") or "life",
                        "text": text,
                        "source": "archive",
                    },
                    text,
                )

    # 同年的天下大事合并成一条，避免“春旱/夏蝗/冬雪”占满人生节点。
    history_rows = [
        x for x in candidates
        if x.get("domain") == "world" and (
            x.get("source") in ("mark", "event") or x.get("title") in ("世变及身", "history.impact")
        )
    ]
    if history_rows:
        by_year: Dict[int, List[Dict[str, Any]]] = {}
        for x in history_rows:
            by_year.setdefault(int(x.get("gameYear") or 0), []).append(x)
        drop = {id(x) for x in history_rows}
        candidates = [x for x in candidates if id(x) not in drop]
        for year, rows in by_year.items():
            texts: List[str] = []
            for x in sorted(rows, key=lambda z: z.get("gameSeconds", 0)):
                text = str(x.get("text") or "").strip()
                if text and text not in texts:
                    texts.append(text)
            candidates.append({
                "gameSeconds": min(int(x.get("gameSeconds") or 0) for x in rows),
                "gameYear": year,
                "age": min(float(x.get("age") or 0) for x in rows),
                "domain": "world",
                "domainLabel": _domain_label("world", locale),
                "importance": 0.9,
                "title": "世变及身",
                "text": "；".join(texts[:4])[:220],
                "source": "history",
            })

    candidates.sort(key=lambda x: (x["importance"], x["gameSeconds"]), reverse=True)
    selected = sorted(candidates[:16], key=lambda x: x["gameSeconds"])
    # 按人生阶段归并
    chapters: Dict[str, Dict[str, Any]] = {}
    for e in selected:
        age = float(e.get("age") or 0)
        zh, en_name = _chapter(age)
        key = zh
        chapters.setdefault(key, {"zh": zh, "en": en_name, "events": []})
        chapters[key]["events"].append(e)
    for ch in chapters.values():
        ch["events"] = sorted(ch["events"], key=lambda x: x.get("importance", 0), reverse=True)[:5]
        ch["events"].sort(key=lambda x: x.get("gameSeconds", 0))
    chapter_list = [chapters[k] for k in [c[2] for c in CHAPTERS] if k in chapters]

    action_counts: Dict[str, int] = {}
    for m in marks:
        t = str(m.title or "")
        if t.startswith("action."):
            action_counts[t] = action_counts.get(t, 0) + 1
    top_actions = sorted(action_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    habits = [{"label": _action_label(k, locale), "count": v} for k, v in top_actions]
    # 家族与人事
    family = {
        "spouse": spouse.name if spouse else "",
        "children": [{"name": c.name, "lifeState": c.life_state} for c in children],
        "household": bool(char.household_id),
    }
    # 志向/称号
    attrs = dict(char.attributes or {})
    titles = [str(x) for x in (attrs.get("titles") or [])]
    status_labels = []
    for flag in (char.status_flags or []):
        zh, en = STATUS_LABELS.get(str(flag), (str(flag), str(flag)))
        status_labels.append(en if locale == "en" else zh)
    titles = list(dict.fromkeys(titles + status_labels))[:8]

    # 一句话提要
    origin = ""
    try:
        from . import locations as locations_mod
        origin = locations_mod.location_label(char.location_id, "zh") or ""
    except Exception:
        origin = ""
    if not origin:
        try:
            ident = await session.get(models.Identity, char.identity_id)
            origin = ident.home_town if ident is not None else ""
        except Exception:
            origin = ""
    top_texts = [e["text"] for e in candidates[:4] if e.get("text")] if candidates else []
    family_bits: List[str] = []
    if spouse:
        family_bits.append(("与{}结为夫妻".format(spouse.name)) if not en else "married {}".format(spouse.name))
    if children:
        family_bits.append(("有子女{}人".format(len(children))) if not en else "raised {} children".format(len(children)))
    habit_text = ("最常做的是{}".format("、".join("{}（{}次）".format(h["label"], h["count"]) for h in habits[:3])) if not en else "Most often: " + ", ".join("{} ({})".format(h["label"], h["count"]) for h in habits[:3])) if habits else ""
    volume_text = _clean(volume.summary, 160) if volume is not None and volume.summary else ""
    # 来世记忆只取有分量的节点：生养、婚姻、礼制、世变、抉择；不取日常动作。
    memory_pool = [
        e for e in selected
        if e.get("source") in ("ritual", "archive")
        or e.get("domain") in ("family", "relationship", "reputation", "knowledge", "office", "military")
    ]
    memory_pool = sorted(memory_pool, key=lambda x: (x.get("importance", 0), x.get("gameSeconds", 0)), reverse=True)[:6]
    memory_pool = sorted(memory_pool, key=lambda x: x.get("gameSeconds", 0))
    if en:
        headline = "{} · age {} · {} · {}".format(char.name, int(now_age), origin or "the mortal world", "a life still being written")
        summary = "{}, now {} years old, lives in {}. {} So far this life holds {} turning points.{}".format(
            char.name, int(now_age), origin or "the mortal world", ("; ".join(family_bits) + ".") if family_bits else "", len(selected), (" " + volume_text) if volume_text else ""
        )
        rebirth = "If this life ends now, the next dream will remember: " + "; ".join(e["text"] for e in memory_pool) if memory_pool else "No deed has yet hardened into memory."
    else:
        headline = "{} · {}岁 · {} · 此生未竟".format(char.name, int(now_age), origin or "人间")
        summary = "{}，今年{}岁，居于{}。{}{}迄今可记者{}事。{}".format(
            char.name, int(now_age), origin or "人间",
            "；".join(family_bits) + "。" if family_bits else "",
            "所守者：{}。".format("、".join(titles[:4])) if titles else "",
            len(selected),
            "；".join(x for x in (habit_text, volume_text) if x) + "。" if (habit_text or volume_text) else "",
        )
        rebirth = "若此生此刻终了，来世梦里会记得：" + "；".join(e["text"] for e in memory_pool) if memory_pool else "尚无足以入梦的旧事。"
    # 家产/所守
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    estate = {
        "wealthBei": round(float(household.wealth_bei or 0.0), 2) if household else 0.0,
        "landMu": round(float(household.land_mu or 0.0), 2) if household else 0.0,
        "debtBei": round(float(household.debt_bei or 0.0), 2) if household else 0.0,
    }
    unresolved = [
        {
            "id": p.id,
            "summary": _clean(p.summary_zh if not en else (p.summary_en or p.summary_zh), 180),
            "domain": p.domain,
            "domainLabel": _domain_label(p.domain, locale),
            "dueGameSeconds": p.due_game_seconds,
            "daysLeft": max(0, int(((p.due_game_seconds or 0) - gs) // 86_400)),
        }
        for p in pending
        if not str(p.code or "").startswith("action.")
        and not str(p.code or "").startswith("world.simulation")
    ]
    domains: Dict[str, Dict[str, Any]] = {}
    for m in marks:
        if m.kind == "action" or str(m.title or "").startswith("world.simulation"):
            continue
        d = str((m.meta or {}).get("domain") or m.kind or "inner")
        if d not in domains:
            domains[d] = {"domain": d, "label": _domain_label(d, locale), "count": 0, "weight": 0.0}
        domains[d]["count"] += 1
        domains[d]["weight"] = round(float(domains[d]["weight"]) + _importance(m), 2)
    domain_rows = sorted(domains.values(), key=lambda x: x["weight"], reverse=True)[:6]

    return {
        "headline": headline,
        "summary": summary,
        "chapters": chapter_list,
        "keyEvents": selected,
        "domains": domain_rows,
        "habits": habits,
        "volumeSummary": volume_text,
        "family": family,
        "estate": estate,
        "titles": titles,
        "unresolved": unresolved,
        "pastLives": [{"summary": _clean(m.summary, 220), "clarity": round(float(m.clarity or 0), 2)} for m in past],
        "rebirth": rebirth,
        "archive": archive.id if archive is not None else None,
        "note": "这是此生提要，不新增事实；入史后由史官列传接管。" if not en else "A digest of this life, built only from what has happened.",
    }
