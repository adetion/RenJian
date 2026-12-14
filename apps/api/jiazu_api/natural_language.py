"""自然语言动作解析：玩家直接说「去市集看看」「给母亲请安」也能命中动作盘。

规则解析优先，保证离线/测试稳定；不把任意文本误判成收费动作。
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import actions as actions_mod, models
from . import timeline as timeline_mod

# 别名越长越优先，避免「看」吃掉「细看」「观天色」
ALIASES: Dict[str, Tuple[str, ...]] = {
    "look": ("环顾四周", "四下看看", "四处看看", "看看周围", "看", "瞧", "望", "观察", "打量", "look", "look around", "observe"),
    "look_closer": ("仔细看", "凑近看", "端详", "细看", "查看", "look closer", "examine"),
    "listen": ("侧耳听", "倾听", "听听", "听", "listen"),
    "smell": ("闻一闻", "嗅", "闻", "smell"),
    "watch_sky": ("观天色", "看天色", "看看天", "看天", "观天", "watch the sky"),
    "ask": ("询问", "打听", "问一问", "问", "ask"),
    "greet": ("打招呼", "说说话", "聊聊天", "交谈", "聊天", "说话", "寒暄", "问候", "招呼", "greet", "talk"),
    "salute": ("请安", "见礼", "行礼", "拜见", "salute", "pay respects"),
    "consult": ("请教", "求教", "consult", "ask advice"),
    "comfort": ("劝慰", "安慰", "宽慰", "comfort"),
    "walk": ("出门走走", "出去走走", "走一走", "散步", "走走", "逛逛", "逛", "走", "出门", "walk", "stroll"),
    "enter": ("进屋", "进门", "回家", "进家", "enter", "go inside"),
    "sit": ("坐下", "坐一会", "坐", "sit"),
    "help": ("搭把手", "帮忙", "帮一把", "帮", "lend a hand", "help"),
    "play": ("玩耍", "玩一会", "玩", "play"),
    "farm": ("去田里", "到田里", "下田", "种地", "耕田", "务农", "干农活", "农活", "翻土", "锄地", "播种", "收割", "farm", "work the field", "field work"),
    "fetch_water": ("挑水", "打水", "汲水", "喝水", "fetch water"),
    "cut_wood": ("砍柴", "劈柴", "拾柴", "cut wood"),
    "cook": ("做饭", "煮饭", "烧饭", "做饭吃", "吃饭", "吃东西", "吃", "cook", "eat"),
    "mend": ("缝补", "补衣服", "补衣", "mend"),
    "read": ("读书", "看书", "念书", "read"),
    "practice": ("习字", "练字", "写字", "practise writing", "practice writing"),
    "market_go": ("赶集", "去市集", "上街", "去市上", "买东西", "入市", "market", "go to market"),
    "visit": ("拜访", "探访", "看亲戚", "走亲戚", "去看望", "visit"),
    "ritual_ancestors": ("祭祖", "上坟", "拜祖先", "祭祀", "rite for ancestors"),
    "ritual_elder": ("见长辈", "拜见长辈", "向长辈行礼", "salute an elder"),
    "matchmaker": ("请媒", "找媒人", "托媒", "call a matchmaker"),
    "sleep": ("睡觉", "就寝", "睡下", "睡了", "睡", "sleep"),
    "rest": ("歇息", "休息", "歇一会", "歇", "rest"),
    "wait": ("等一等", "稍等", "等待", "等", "wait"),
    "wait_dawn": ("等到清晨", "等天亮", "等黎明", "wait for dawn"),
    "wait_dusk": ("等到黄昏", "等天黑", "等到傍晚", "wait for dusk"),
}

SOCIAL_VERBS = {"greet", "ask", "comfort", "help", "salute", "consult"}


def _norm(text: str) -> str:
    t = (text or "").strip().lower()
    t = re.sub(r"[\s，。！？、；：,.!?;:…·「」『』\"'“”‘’（）()]+", "", t)
    return t


def _find_alias(text: str) -> Optional[Tuple[str, str]]:
    n = _norm(text)
    best: Optional[Tuple[str, str]] = None
    best_len = 0
    for aid, aliases in ALIASES.items():
        for alias in aliases:
            a = _norm(alias)
            if not a:
                continue
            if a in n:
                # 英文按词边界避免 "he" 误中；中文按子串
                if re.search(r"[a-z]", a) and not re.search(r"(?<![a-z])" + re.escape(a) + r"(?![a-z])", n):
                    continue
                if len(a) > best_len:
                    best_len = len(a)
                    best = (aid, alias)
    return best


async def _targets(session: AsyncSession, char: models.Character) -> List[str]:
    names: List[str] = []
    if char.household_id:
        rows = list(
            (
                await session.execute(
                    select(models.Character)
                    .where(models.Character.household_id == char.household_id)
                    .where(models.Character.id != char.id)
                    .where(models.Character.life_state == "alive")
                )
            )
            .scalars()
            .all()
        )
        names += [c.name for c in rows]
    rows = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.location_id == char.location_id)
                .where(models.Character.id != char.id)
                .where(models.Character.life_state == "alive")
                .where(models.Character.is_npc.is_(False))
                .limit(8)
            )
        )
        .scalars()
        .all()
    )
    names += [c.name for c in rows]
    return list(dict.fromkeys([n for n in names if n]))


async def _role_target(session: AsyncSession, char: models.Character, text: str) -> str:
    """把「母亲/父亲/妻子/儿子」换成实际在场家人姓名；换不到就不硬指。"""
    role_words = (
        ("母亲", ("mother",)), ("娘", ("mother",)), ("妈", ("mother",)),
        ("父亲", ("father",)), ("爹", ("father",)), ("父", ("father",)),
        ("妻子", ("spouse",)), ("老婆", ("spouse",)), ("丈夫", ("spouse",)), ("夫君", ("spouse",)),
        ("儿子", ("child",)), ("女儿", ("child",)), ("孩子", ("child",)),
    )
    if not char.identity_id:
        return ""
    for word, roles in role_words:
        if word not in text:
            continue
        if roles == ("spouse",):
            sp = await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
            if sp is not None and sp.life_state == "alive":
                return sp.name
            continue
        if roles == ("child",):
            edges = list((await session.execute(
                select(models.LineageEdge).where(models.LineageEdge.parent_identity_id == char.identity_id)
            )).scalars().all())
            ids = [e.child_identity_id for e in edges]
            if ids:
                kids = list((await session.execute(
                    select(models.Character).where(models.Character.identity_id.in_(ids), models.Character.life_state == "alive")
                )).scalars().all())
                if kids:
                    return kids[0].name
            continue
        edges = list((await session.execute(
            select(models.LineageEdge)
            .where(models.LineageEdge.child_identity_id == char.identity_id)
            .where(models.LineageEdge.role == roles[0])
        )).scalars().all())
        for e in edges:
            parent = (await session.execute(
                select(models.Character).where(models.Character.identity_id == e.parent_identity_id, models.Character.life_state == "alive").limit(1)
            )).scalar_one_or_none()
            if parent is not None:
                return parent.name
    return ""


async def analyze(session: AsyncSession, char: models.Character, text: str, locale: str = "zh") -> Dict[str, Any]:
    matched = _find_alias(text)
    targets = await _targets(session, char)
    target_name = await _role_target(session, char, text)
    if not target_name:
        for name in sorted(targets, key=len, reverse=True):
            if name and _norm(name) and _norm(name) in _norm(text):
                target_name = name
                break
    # 可用动作从动作盘读取（避免直接猜可用性）
    try:
        from .routes import game_seconds_now

        ctx = await actions_mod.context(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)
    except Exception:
        ctx = None
    available = {}
    if ctx:
        for group in ctx.get("groups") or []:
            for a in group.get("actions") or []:
                if a.get("available"):
                    available[a["id"]] = a
    interpretation = ""
    if matched:
        aid, alias = matched
        act = available.get(aid)
        if act is not None:
            interpretation = "{}「{}」".format(act.get("label", ""), alias)
            return {
                "actionId": aid,
                "actionLabel": act.get("label", ""),
                "matchedAlias": alias,
                "targetName": target_name,
                "confidence": 0.9 if len(alias) >= 2 else 0.7,
                "available": True,
                "reason": "",
                "interpretation": interpretation,
                "source": "rule",
            }
        return {
            "actionId": None,
            "matchedActionId": aid,
            "actionLabel": "",
            "matchedAlias": alias,
            "targetName": target_name,
            "confidence": 0.6,
            "available": False,
            "reason": "此刻不能这样做。" if locale != "en" else "That cannot be done now.",
            "interpretation": "「{}」暂不可行".format(alias),
            "source": "rule",
        }
    # 没有命中动作：保留自然文本给叙事，不瞎收费
    return {
        "actionId": None,
        "matchedActionId": None,
        "actionLabel": "",
        "targetName": target_name,
        "confidence": 0.0,
        "available": False,
        "reason": "",
        "interpretation": "",
        "source": "free_text",
    }
