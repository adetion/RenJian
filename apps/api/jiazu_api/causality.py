"""因果账本：每一次动作、互动、事件都留下可追溯的人生后果。

设计目标：
1. 任何玩家行为至少留下一条 ``LifeMark``；
2. 重要行为可安排一条 ``LifeConsequence``，在未来的游戏时刻兑现；
3. AI 场景生成必须读取「近因 / 未了后果 / 人生技能」，据此续写；
4. 后果兑现会改变属性、关系、家产、书信、异兆或记忆，而不只是加一行日志。
"""

from __future__ import annotations

import re

import logging
from typing import Any, Dict, Iterable, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, stages
from .repositories import new_id

logger = logging.getLogger("jiazu_api.causality")

GS_DAY = 86400
GS_YEAR = 31_556_952

# 动作 → 技能；反复做会积累，后续叙事与判定可引用。
SKILL_OF_ACTION = {
    "farm": "farming",
    "fetch_water": "farming",
    "cut_wood": "woodcraft",
    "cook": "household",
    "mend": "household",
    "read": "literacy",
    "practice": "writing",
    "market_go": "trade",
    "ritual_ancestors": "ritual",
    "ritual_elder": "ritual",
    "greet": "social",
    "salute": "ritual",
    "consult": "social",
    "comfort": "social",
    "ask": "social",
    "help": "social",
    "walk": "travel",
    "wait": "patience",
    "sleep": "health",
    "rest": "health",
    "play": "social",
    "matchmaker": "social",
    "enter": "household",
}

SKILL_LABELS = {
    "farming": ("农事", "farming"),
    "woodcraft": ("樵采", "woodcraft"),
    "household": ("家计", "household"),
    "literacy": ("文墨", "literacy"),
    "writing": ("书法", "writing"),
    "trade": ("市易", "trade"),
    "ritual": ("礼法", "ritual"),
    "social": ("人情", "social"),
    "travel": ("行路", "travel"),
    "patience": ("心性", "patience"),
    "health": ("养生", "health"),
}

DELAYED_BY_ACTION: Dict[str, Dict[str, Any]] = {
    "farm": {
        "code": "farm.harvest_followup",
        "domain": "wealth",
        "due": 20 * GS_DAY,
        "severity": 0.35,
        "zh": "你这一轮田里的活计会在二十日后显现结果；水、草、虫都可能改变收成。",
        "en": "The field work will show its result in twenty days; water, weeds and insects may change the harvest.",
        "effects": {"attributes": {"body": {"fatigue": 2.0}}, "memory": "田里的活计在身上留下酸痛。"},
    },
    "read": {
        "code": "study.insight",
        "domain": "inner",
        "due": 15 * GS_DAY,
        "severity": 0.3,
        "zh": "你读过的简文会在十五日后的某个时刻忽然被想起，改变你对一件事的判断。",
        "en": "What you read will return to you in fifteen days and change a judgement.",
        "effects": {"attributes": {"study": 1.0}, "memory": "简上的句子一直留在心里。"},
    },
    "practice": {
        "code": "study.hand",
        "domain": "inner",
        "due": 15 * GS_DAY,
        "severity": 0.25,
        "zh": "你写坏的字会在十五日后变成手上的习惯，也可能被谁看见。",
        "en": "The characters you practiced will become a habit in fifteen days, and someone may see them.",
        "effects": {"attributes": {"writing": 1.0}, "memory": "笔尖在简上留下的涩感还在。"},
    },
    "market_go": {
        "code": "market.price_memory",
        "domain": "wealth",
        "due": 5 * GS_DAY,
        "severity": 0.25,
        "zh": "你在市上听见的价钱会在五日后影响你买或卖的决定。",
        "en": "The prices you heard will shape a decision in five days.",
        "effects": {"memory": "市声与价钱在耳边盘桓。"},
    },
    "greet": {
        "code": "social.echo",
        "domain": "relationship",
        "due": 3 * GS_DAY,
        "severity": 0.25,
        "zh": "你打过招呼的人会在三日后记得你的态度，态度可能变成一句回话。",
        "en": "The person you greeted will remember your manner in three days, and it may become a reply.",
        "effects": {"letter": "旧日招呼的回声"},
    },
    "salute": {
        "code": "social.echo",
        "domain": "relationship",
        "due": 3 * GS_DAY,
        "severity": 0.25,
        "zh": "你行过的礼会被长辈或旁人记下，三日后可能有人提起。",
        "en": "Your salute will be remembered, and might be mentioned in three days.",
        "effects": {"letter": "礼数留下的回声"},
    },
    "help": {
        "code": "social.obligation",
        "domain": "relationship",
        "due": 4 * GS_DAY,
        "severity": 0.35,
        "zh": "你帮过的人欠下一份人情；数日后，这份人情可能被还，也可能被回避。",
        "en": "The one you helped owes a favor; in a few days it may be returned or avoided.",
        "effects": {"letter": "一份人情的回声"},
    },
    "ask": {
        "code": "social.rumor",
        "domain": "knowledge",
        "due": 4 * GS_DAY,
        "severity": 0.2,
        "zh": "你问过的事会在四日后有新的说法，真假未定。",
        "en": "What you asked about will have a new version in four days, true or not.",
        "effects": {"memory": "你问过的话还悬着。"},
    },
    "risk": {
        "code": "life.risk",
        "domain": "health",
        "due": 7 * GS_DAY,
        "severity": 0.4,
        "zh": "这次冒险会在七日后显出代价。",
        "en": "This risk will show its price in seven days.",
        "effects": {"attributes": {"fatigue": 4.0}},
    },
}


async def _season_id(session: AsyncSession, char: models.Character) -> Optional[str]:
    row = (
        await session.execute(
            select(models.SeasonCharacter.season_id)
            .where(models.SeasonCharacter.character_id == char.id)
            .limit(1)
        )
    ).scalar_one_or_none()
    return str(row) if row else None


def _mark(
    session: AsyncSession,
    char: models.Character,
    *,
    kind: str,
    title: str,
    text: str,
    gs: int,
    consequence_id: Optional[str] = None,
    meta: Optional[Dict[str, Any]] = None,
) -> models.LifeMark:
    mark = models.LifeMark(
        id=new_id("lm"),
        character_id=char.id,
        consequence_id=consequence_id,
        kind=kind,
        title=title[:120],
        text=text[:1000],
        game_seconds=int(gs),
        meta=meta or {},
    )
    session.add(mark)
    return mark


async def record(
    session: AsyncSession,
    char: models.Character,
    *,
    source_kind: str,
    source_id: Optional[str],
    code: str,
    domain: str,
    summary_zh: str,
    summary_en: str = "",
    severity: float = 0.2,
    due_game_seconds: Optional[int] = None,
    effects: Optional[Dict[str, Any]] = None,
    parent_id: Optional[str] = None,
    meta: Optional[Dict[str, Any]] = None,
    game_seconds: Optional[int] = None,
) -> Dict[str, Any]:
    """记下一条人生后果；due 为空表示只留下痕迹，不延迟兑现。"""
    if game_seconds is not None:
        gs = int(game_seconds)
    else:
        # 漏传 game_seconds 时按角色私有时间线取当下，而非写死年 0（西周）。
        try:
            from . import timeline as timeline_mod
            from .routes import game_seconds_now

            gs = int(timeline_mod.scene_gs(char, game_seconds_now()))
        except Exception:
            gs = 0
    season_id = await _season_id(session, char)
    due = int(due_game_seconds) if due_game_seconds is not None else None
    consequence = models.LifeConsequence(
        id=new_id("lc"),
        character_id=char.id,
        season_id=season_id,
        source_kind=source_kind[:32],
        source_id=(str(source_id)[:64] if source_id else None),
        code=code[:48],
        domain=domain[:24],
        summary_zh=summary_zh[:320],
        summary_en=(summary_en or summary_zh)[:360],
        severity=max(0.0, min(1.0, float(severity))),
        status="pending" if due is not None else "resolved",
        due_game_seconds=due,
        resolved_game_seconds=None if due is not None else gs,
        effects=effects or {},
        parent_id=parent_id,
        meta=meta or {},
    )
    session.add(consequence)
    mark = _mark(
        session,
        char,
        kind=source_kind,
        title=code,
        text=summary_zh,
        gs=gs,
        consequence_id=consequence.id,
        meta={"domain": domain, "severity": severity, "due": due, "summaryEn": summary_en},
    )
    # 重大人生/家族/地方事件进入地方志，成为后来者可读的历史。
    if float(severity) >= 0.55 and source_kind in (
        "family", "contract", "sync", "market", "community", "world",
        "religion", "life", "drama", "career", "society", "trade", "encounter",
    ):
        session.add(models.ChronicleEntry(
            id=new_id("ce"), scope="locality", place_id=char.location_id,
            character_id=char.id, title=(summary_zh or code)[:120],
            body=(summary_zh or "")[:2000], game_year=int(gs // GS_YEAR),
        ))
    await session.flush()
    return {
        "consequenceId": consequence.id,
        "markId": mark.id,
        "code": code,
        "domain": domain,
        "status": consequence.status,
        "dueGameSeconds": due,
        "summary": summary_zh,
    }


async def record_action(
    session: AsyncSession,
    char: models.Character,
    action_result: Dict[str, Any],
    game_seconds: int,
) -> Dict[str, Any]:
    aid = str(action_result.get("actionId") or "")
    label = str(action_result.get("actionLabel") or aid)
    effects = [str(e.get("label") or "") for e in (action_result.get("effects") or []) if isinstance(e, dict)]
    gs = int(game_seconds)
    skill = SKILL_OF_ACTION.get(aid)
    attrs = dict(char.attributes or {})
    skills = dict(attrs.get("skills") or {})
    if skill:
        skills[skill] = round(min(100.0, float(skills.get(skill) or 0.0) + 0.6), 2)
        attrs["skills"] = skills
        char.attributes = attrs
    text = "你做了「{}」。{}".format(label, "；".join([x for x in effects if x][:3]))
    if not effects:
        text = "你做了「{}」，这一刻留在身上。".format(label)
    delayed = DELAYED_BY_ACTION.get(aid)
    due = gs + int(delayed["due"]) if delayed else None
    effects_json: Dict[str, Any] = dict((delayed or {}).get("effects") or {})
    # 没有专门延迟表的动作，也必须在未来留下回声：由此保证「任何动作都影响后续」。
    if delayed is None:
        due = gs + 3 * GS_DAY
        effects_json.setdefault("memory", "你做过「{}」；这件事会在日后以某种方式回来。".format(label))
        effects_json.setdefault("attributes", {"body": {"fatigue": 0.5}})
    if "skills" in attrs:
        effects_json.setdefault("skills", dict(attrs["skills"]))
    # 每条动作都留下可检索的痕迹；重要动作再排一条未来后果。
    return await record(
        session,
        char,
        source_kind="action",
        source_id=aid,
        code="action.{}".format(aid or "unknown"),
        domain=str((delayed or {}).get("domain") or "inner"),
        summary_zh=text,
        summary_en="You performed: {}. {}".format(label, "; ".join(effects[:3])),
        severity=float((delayed or {}).get("severity") or 0.12),
        due_game_seconds=due,
        effects=effects_json,
        meta={"actionLabel": label, "effects": effects, "skill": skill},
        game_seconds=gs,
    )


async def record_interaction(
    session: AsyncSession,
    char: models.Character,
    *,
    target: Optional[models.Character],
    action_id: str,
    label: str,
    text: str,
    game_seconds: int,
    positive: bool = True,
) -> Dict[str, Any]:
    gs = int(game_seconds)
    target_name = target.name if target is not None else ""
    domain = "relationship"
    due = gs + 3 * GS_DAY
    effects: Dict[str, Any] = {"memory": "与{}的往来还留在心里。".format(target_name) if target_name else ""}
    if target is not None:
        effects["relation"] = {
            "targetId": target.id,
            "strength": 0.01 if positive else -0.01,
            "trust": 0.01 if positive else -0.02,
            "enmity": 0.0 if positive else 0.03,
            "note": label,
        }
    return await record(
        session,
        char,
        source_kind="interaction",
        source_id=action_id,
        code="interaction.{}".format(action_id),
        domain=domain,
        summary_zh="你与{}{}{}".format(target_name, "：" if target_name else "", text or label),
        summary_en="You {} {}.".format(label, target_name or "someone"),
        severity=0.18,
        due_game_seconds=due,
        effects=effects,
        meta={"targetId": target.id if target else None, "label": label, "text": text},
        game_seconds=gs,
    )


async def record_major(
    session: AsyncSession,
    char: models.Character,
    *,
    source_kind: str,
    source_id: str,
    code: str,
    domain: str,
    zh: str,
    en: str = "",
    severity: float = 0.5,
    due_in_days: Optional[int] = None,
    effects: Optional[Dict[str, Any]] = None,
    game_seconds: int,
) -> Dict[str, Any]:
    return await record(
        session,
        char,
        source_kind=source_kind,
        source_id=source_id,
        code=code,
        domain=domain,
        summary_zh=zh,
        summary_en=en,
        severity=severity,
        due_game_seconds=(int(game_seconds) + int(due_in_days) * GS_DAY) if due_in_days else None,
        effects=effects or {},
        meta={"major": True},
        game_seconds=int(game_seconds),
    )


async def _apply_effects(session: AsyncSession, char: models.Character, c: models.LifeConsequence, gs: int) -> None:
    eff = c.effects or {}
    attrs = dict(char.attributes or {})
    # 属性：允许嵌套 body / study / fatigue 等
    for key, value in dict(eff.get("attributes") or {}).items():
        if isinstance(value, dict):
            current = dict(attrs.get(key) or {}) if isinstance(attrs.get(key), dict) else {}
            current.update(value)
            attrs[key] = current
        else:
            attrs[key] = value
    if eff.get("skills"):
        current = dict(attrs.get("skills") or {})
        current.update(eff["skills"])
        attrs["skills"] = current
    char.attributes = attrs
    # 家产
    if eff.get("wealth") is not None and char.household_id:
        house = await session.get(models.Household, char.household_id)
        if house is not None:
            house.wealth_bei = round(max(0.0, float(house.wealth_bei or 0.0) + float(eff["wealth"])), 2)
    # 关系
    rel = eff.get("relation")
    if isinstance(rel, dict) and rel.get("targetId"):
        target = await session.get(models.Character, rel["targetId"])
        if target is not None:
            row = (
                await session.execute(
                    select(models.Relation).where(
                        models.Relation.from_character_id == char.id,
                        models.Relation.to_character_id == target.id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                row = models.Relation(
                    id=new_id("rl"), from_character_id=char.id, to_character_id=target.id,
                    stage="acquaintance", strength=0.0, trust=0.0, enmity=0.0, obligation=0.0,
                    last_contact_gs=gs, history=[],
                )
                session.add(row)
            row.strength = round(min(1.0, max(0.0, float(row.strength or 0.0) + float(rel.get("strength") or 0))), 3)
            row.trust = round(min(1.0, max(0.0, float(row.trust or 0.0) + float(rel.get("trust") or 0))), 3)
            row.enmity = round(min(1.0, max(0.0, float(row.enmity or 0.0) + float(rel.get("enmity") or 0))), 3)
            row.last_contact_gs = gs
            row.history = list(row.history or [])[-19:] + [{"note": rel.get("note") or c.summary_zh, "gs": gs}]
    # 名望
    rep = eff.get("reputation")
    if isinstance(rep, dict):
        try:
            from . import society

            await society.add_reputation(session, char, local=int(rep.get("local", 0)), clan=int(rep.get("clan", 0)), fame=int(rep.get("fame", 0)), honor=int(rep.get("honor", 0)))
        except Exception:
            pass
    # 记忆
    text = str(eff.get("memory") or "").strip()
    if text:
        session.add(models.Memory(
            id=new_id("me"), character_id=char.id, soul_id=char.soul_id,
            kind="this_life", summary=text[:500], clarity=0.85, game_seconds=gs,
        ))
    # 异兆
    omen_text = str(eff.get("omen") or "").strip()
    if omen_text:
        session.add(models.Omen(id=new_id("om"), character_id=char.id, text=omen_text[:300], source="因果"))
    # 物品
    item = eff.get("item")
    if isinstance(item, dict) and item.get("name"):
        session.add(models.Item(
            id=new_id("it"), character_id=char.id, name_zh=str(item["name"])[:64],
            name_en=str(item.get("nameEn") or item["name"])[:64], kind=str(item.get("kind") or "misc"),
            qty=int(item.get("qty") or 1), era_tag=str(item.get("eraTag") or stages.era_tag_for_year(int(gs) // GS_YEAR)),
            source="consequence", provenance="人生后果", story=str(item.get("story") or "")[:500],
        ))
    # 状态标记
    flag = str(eff.get("status") or "").strip()
    if flag:
        flags = list(char.status_flags or [])
        if flag not in flags:
            flags.append(flag)
            char.status_flags = flags
    # 书信：放在同一字符下的「旧事回声」，不是真实玩家伪装
    letter = eff.get("letter")
    if letter:
        from .repositories import new_id as _new

        session.add(models.Letter(
            id=_new("lt"), from_character_id=None, to_character_id=char.id,
            sender_label="旧事", body=str(letter)[:500], locale="zh",
            game_seconds=gs, read=False,
        ))
    # 延迟后果本身写一条人生痕迹
    session.add(models.LifeMark(
        id=new_id("lm"), character_id=char.id, consequence_id=c.id,
        kind="consequence.due", title=c.code,
        text=c.summary_zh[:1000], game_seconds=gs,
        meta={"domain": c.domain, "severity": c.severity},
    ))


async def apply_due(session: AsyncSession, char: models.Character, game_seconds: int, *, limit: int = 20) -> List[Dict[str, Any]]:
    """兑现已到期的后果；在每次角色读取/生成前调用。"""
    gs = int(game_seconds)
    rows = list(
        (
            await session.execute(
                select(models.LifeConsequence)
                .where(models.LifeConsequence.character_id == char.id)
                .where(models.LifeConsequence.status == "pending")
                .where(models.LifeConsequence.due_game_seconds.is_not(None))
                .where(models.LifeConsequence.due_game_seconds <= gs)
                .order_by(models.LifeConsequence.due_game_seconds, models.LifeConsequence.id)
                .limit(limit)
            )
        ).scalars().all()
    )
    if not rows:
        return []
    resolved: List[Dict[str, Any]] = []
    for c in rows:
        try:
            await _apply_effects(session, char, c, gs)
            c.status = "resolved"
            c.resolved_game_seconds = gs
            session.add(models.Event(
                id=new_id("ev"), character_id=char.id, type="life.consequence.resolved",
                payload={"consequenceId": c.id, "code": c.code, "summary": c.summary_zh},
                game_seconds=gs,
            ))
            resolved.append({"consequenceId": c.id, "code": c.code, "summary": c.summary_zh, "domain": c.domain})
        except Exception:
            logger.exception("consequence_apply_failed id=%s", c.id)
            c.status = "expired"
            c.resolved_game_seconds = gs
    await session.flush()
    return resolved


async def context(session: AsyncSession, char: models.Character, game_seconds: int, *, limit: int = 8) -> Dict[str, Any]:
    gs = int(game_seconds)
    marks = list(
        (
            await session.execute(
                select(models.LifeMark)
                .where(models.LifeMark.character_id == char.id)
                .order_by(models.LifeMark.game_seconds.desc(), models.LifeMark.id.desc())
                .limit(limit)
            )
        ).scalars().all()
    )
    pending = list(
        (
            await session.execute(
                select(models.LifeConsequence)
                .where(models.LifeConsequence.character_id == char.id)
                .where(models.LifeConsequence.status == "pending")
                .order_by(models.LifeConsequence.due_game_seconds, models.LifeConsequence.id)
                .limit(limit)
            )
        ).scalars().all()
    )
    attrs = dict(char.attributes or {})
    return {
        "gameSeconds": gs,
        "marks": [
            {
                "kind": m.kind, "title": m.title, "text": m.text,
                "textEn": str((m.meta or {}).get("summaryEn") or ""),
                "gameSeconds": int(m.game_seconds),
            }
            for m in marks
        ],
        "pending": [
            {
                "consequenceId": c.id,
                "code": c.code,
                "domain": c.domain,
                "summary": c.summary_zh,
                "summaryEn": c.summary_en,
                "severity": c.severity,
                "dueGameSeconds": c.due_game_seconds,
                "daysLeft": max(0, int((int(c.due_game_seconds or gs) - gs) // GS_DAY)),
            }
            for c in pending
        ],
        "skills": dict(attrs.get("skills") or {}),
    }


def prompt_block(ctx: Dict[str, Any], locale: str = "zh") -> str:
    en = locale == "en"
    marks = [
        m for m in (ctx.get("marks") or [])
        if str(m.get("kind") or "") not in ("world", "action", "interaction", "command")
    ]
    # 世界天气/模拟流水不是“人物未了之事”，不要每场都塞进提示词。
    pending = [
        p for p in (ctx.get("pending") or [])
        if str(p.get("domain") or "") != "world"
        and not str(p.get("code") or "").startswith(("world.", "action.", "interaction."))
    ]
    skills = ctx.get("skills") or {}
    if not marks and not pending:
        return ""
    if en:
        lines = ["[CAUSAL LEDGER — this life remembers what you did]"]
        for m in marks[-6:]:
            lines.append("- %s: %s" % (m.get("title", ""), m.get("textEn") or m.get("text", "")))
        for p in pending[:5]:
            lines.append("- Unresolved: %s (due in %s days, severity %.2f)" % (p.get("summary", ""), p.get("daysLeft", 0), float(p.get("severity") or 0)))
        if skills:
            lines.append("Skills: " + ", ".join("%s=%s" % (k, v) for k, v in list(skills.items())[:8]))
        lines.append("若与当前动作自然相关，可承接近因；不要为了账本生硬重复未了后果。不得写出与账本相反的结果。")
        return "\n".join(lines)
    lines = ["【因果账本 · 此身记得自己做过什么】"]
    for m in marks[-6:]:
        lines.append("- {}：{}".format(m.get("title", ""), m.get("text", "")))
    for p in pending[:5]:
        lines.append("- 未了后果：{}（约{}日后兑现，分量{:.2f}）".format(p.get("summary", ""), p.get("daysLeft", 0), float(p.get("severity") or 0)))
    if skills:
        labels = []
        for k, v in list(skills.items())[:8]:
            zh = SKILL_LABELS.get(k, (k, k))[0]
            labels.append("{} {}".format(zh, v))
        lines.append("此生积累：" + "、".join(labels))
    lines.append("若与当前动作自然相关，可承接近因；不要为了账本生硬重复未了后果。不得写出与账本相反的结果，不得凭空新增重大后果。")
    return "\n".join(lines)


__all__ = [
    "SKILL_OF_ACTION",
    "SKILL_LABELS",
    "record",
    "record_action",
    "record_interaction",
    "record_major",
    "apply_due",
    "context",
    "prompt_block",
    "strip_mechanical_echo",
]


CAUSAL_STOP = set("你 我 他 她 的 了 在 是 有 和 与 就 都 也 很 一 个 这 那 不 会 说 去 来 上 下 中 里 为 以 到 把 被 将 着 过 得 地 之 其 而 且 但 却 又 还 如 若 因 所 等 于 从 对 向 自 己 人 事 时 日 年 月 后 前 已 未 无 可 能 要 想 让 给 看 做 有 个 些 么 呢 吧 啊 呀 吗 ／ · 。 ， ； ： 「 」".split())


def _keywords(text: str) -> List[str]:
    text = "".join(ch for ch in str(text or "") if "\u4e00" <= ch <= "\u9fff")
    out: List[str] = []
    for n in (2, 3, 4):
        for i in range(0, max(0, len(text) - n + 1)):
            token = text[i:i + n]
            if token and token not in CAUSAL_STOP:
                out.append(token)
    return out


def scene_text(blocks: List[Dict[str, Any]]) -> str:
    parts: List[str] = []
    for b in blocks or []:
        for p in b.get("body") or []:
            if isinstance(p, dict) and p.get("text"):
                parts.append(str(p["text"]))
        for d in b.get("dialogue") or []:
            if isinstance(d, dict) and d.get("text"):
                parts.append(str(d["text"]))
        if isinstance(b.get("inner"), str):
            parts.append(b["inner"])
    return "".join(parts)


MECHANICAL_ECHO_ZH = re.compile(r"有一件未了的事仍压在心头：[^。！？…\n]*(?:[。！？…]|$)")
MECHANICAL_ECHO_EN = re.compile(r"(?:An unresolved matter presses on you\.|The past is still awake in this body\.)\s*")


def strip_mechanical_echo(text: str) -> str:
    """清掉历史上服务端强插的机械因果复读，避免它进入下一轮 AI 上下文。"""
    out = MECHANICAL_ECHO_ZH.sub("", str(text or ""))
    out = MECHANICAL_ECHO_EN.sub("", out)
    # 旧数据被截断后可能只留下后半句；一并清掉，避免“秋·收”复读尾巴。
    out = re.sub(r"(?:^|\s)(?:上)?：?秋·收：天下有事，你也被卷进了一点。?", "", out)
    return " ".join(out.split()).strip()


def ensure_scene_presence(blocks: List[Dict[str, Any]], ctx: Dict[str, Any], locale: str = "zh", turn: int = 0) -> List[Dict[str, Any]]:
    """有因果可承接时，正文必须出现至少一个近因/未了后果；否则补一句确定性回声。"""
    if not blocks or not ctx:
        return blocks
    marks = list(ctx.get("marks") or [])
    pending = list(ctx.get("pending") or [])
    if not marks and not pending:
        return blocks
    # 只让「个人的、尚未被日常动作淹没的」后果强制回声。
    # 世界天气/季节/模拟流水不进正文；否则每场都会重复同一句“未了的事”。
    def _echo_eligible(p: Dict[str, Any]) -> bool:
        code = str(p.get("code") or "")
        domain = str(p.get("domain") or "")
        if domain == "world" or code.startswith(("world.", "action.", "interaction.", "command.")):
            return False
        if float(p.get("severity") or 0.0) < 0.35:
            return False
        return True

    meaningful = [p for p in pending if _echo_eligible(p)]
    if not meaningful:
        return blocks
    text = scene_text(blocks)
    hay = "".join(_keywords(text))
    for item in (meaningful[:4] + marks[-4:]):
        probe = str(item.get("summary") or item.get("text") or "")
        kws = [k for k in _keywords(probe) if len(k) >= 2]
        if any(k in hay for k in kws[:20]):
            return blocks
    if meaningful:
        latest = meaningful[int(turn) % len(meaningful)]
    else:
        latest = marks[-1] if marks else None
    if not latest:
        return blocks
    if locale == "en":
        line = str(latest.get("summaryEn") or latest.get("textEn") or "").strip()
    else:
        line = str(latest.get("summary") or latest.get("text") or "").strip()
    if not line:
        return blocks
    gap = int(latest.get("daysLeft") or 0)
    if locale == "en":
        import re as _re

        # 英文场景不能因因果摘要夹带中文地名；必要时退成纯英文回声。
        line = _re.sub(r"[\u3400-\u9fff·「」【】（）]+", "", line).strip()
        if not line:
            line = "The past is still awake in this body."
        prefix = ("The past is still awake in this body. " if not pending else "An unresolved matter presses on you. ")
        add = {"text": prefix + line[:220], "style": "body"}
    else:
        if pending:
            variants = (
                "这件事还搁在你心里：{}",
                "你总想起那一桩未了的事：{}",
                "有件事，你一直没能放下：{}",
            )
        else:
            variants = ("你仍记得：{}", "旧事又浮上心头：{}", "那一幕，你还记得：{}")
        add = {"text": variants[int(turn) % len(variants)].format(line[:180]), "style": "body"}
    first = blocks[0]
    first.setdefault("body", [])
    first["body"].insert(0, add)
    return blocks
