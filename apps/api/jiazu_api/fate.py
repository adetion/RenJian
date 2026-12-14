"""命途抉择：每天一个需要承担后果的小选择，制造“明天还想看看”的牵引。"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society
from .repositories import new_id

TEMPLATES: List[Dict[str, Any]] = [
    {
        "id": "beggar",
        "title": "门外的乞儿",
        "text": "一个瘦得只剩眼睛的孩子站在门外，手里捧着一只破碗。",
        "min_age": 7,
        "options": [
            {"id": "give", "label": "分他半碗粥", "effects": {"wealth": -1, "local": 2, "honor": 1}, "memory": "你把半碗粥分给门外的乞儿，他走得很快，没有回头。"},
            {"id": "ask", "label": "先问他是哪里人", "effects": {"local": 1, "insight": 1}, "memory": "你问了乞儿的来处，他说的地名你没听过。"},
            {"id": "refuse", "label": "关上门", "effects": {"local": -1}, "memory": "你关上门，门外很久没有声音。"},
        ],
    },
    {
        "id": "levy",
        "title": "里正的摊派",
        "text": "里正站在门口，说上头要加一笔军赋，家家都得出。",
        "min_age": 15,
        "options": [
            {"id": "pay", "label": "如数交贝", "effects": {"wealth": -2, "local": 1}, "memory": "你交了军赋，里正把名字记在木牍上。"},
            {"id": "serve", "label": "以役代赋", "effects": {"health": -2, "merit": 1, "local": 1}, "memory": "你以役代赋，肩上多了一道绳印。"},
            {"id": "hide", "label": "推说家中无贝", "effects": {"local": -2}, "memory": "你推说家中无贝，里正看了你一眼，走了。"},
        ],
    },
    {
        "id": "quarrel",
        "title": "邻里的争执",
        "text": "两家为一道田埂吵起来，锄头已经举到半空。",
        "min_age": 10,
        "options": [
            {"id": "mediate", "label": "上前劝开", "effects": {"local": 1, "honor": 1, "health": -1}, "memory": "你挡在两家中间，田埂最后各让了一步。"},
            {"id": "watch", "label": "站在旁边看", "effects": {"insight": 1}, "memory": "你站在旁边看，记住了人急起来是什么样子。"},
            {"id": "side", "label": "帮其中一家说话", "effects": {"local": 2, "honor": -1}, "memory": "你帮一家说了话，另一家从此不与你招呼。"},
        ],
    },
    {
        "id": "caravan",
        "title": "行商的邀约",
        "text": "一个外乡商人在井边歇脚，说往东走一趟能翻倍，只差本钱。",
        "min_age": 15,
        "options": [
            {"id": "invest", "label": "拿出一点本钱", "effects": {"wealth": -3, "insight": 1}, "memory": "你把贝交给外乡商人，他说秋后回来。"},
            {"id": "listen", "label": "只听他说说", "effects": {"insight": 1}, "memory": "你听外乡商人说了半日远方的物价。"},
            {"id": "decline", "label": "不趟这浑水", "effects": {}, "memory": "你没有接外乡商人的话，他挑起担子走了。"},
        ],
    },
]


def _attrs(char: models.Character) -> Dict[str, Any]:
    return dict(char.attributes or {})


def _save(char: models.Character, fate: Dict[str, Any]) -> None:
    attrs = _attrs(char)
    attrs["fate"] = fate
    char.attributes = attrs


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _pick(char: models.Character, today: str) -> Optional[Dict[str, Any]]:
    age = float(char.age_gy or 0)
    avail = [t for t in TEMPLATES if age >= t["min_age"]]
    if not avail:
        return None
    digest = hashlib.sha256("{}:{}:{}".format(char.id, today, age).encode()).hexdigest()
    return avail[int(digest[:8], 16) % len(avail)]


def state(char: models.Character) -> Dict[str, Any]:
    fate = dict(_attrs(char).get("fate") or {})
    today = _today()
    if fate.get("date") != today and not fate.get("pending"):
        chosen = _pick(char, today)
        if chosen is None:
            return {"pending": None, "note": "尚在襁褓，命途由长辈替你走。"}
        fate = {
            "date": today,
            "pending": {
                "id": chosen["id"], "title": chosen["title"], "text": chosen["text"],
                "options": [{"id": o["id"], "label": o["label"]} for o in chosen["options"]],
            },
        }
        _save(char, fate)
    pending = fate.get("pending")
    return {
        "pending": pending,
        "note": "今日一个抉择；不是抽卡，也不会每天都有大事。" if pending else "今日暂无大事。",
    }


async def choose(session: AsyncSession, char: models.Character, option_id: str, gs: int) -> Dict[str, Any]:
    fate = dict(_attrs(char).get("fate") or {})
    pending = fate.get("pending")
    if not pending:
        raise ValueError("NO_CHOICE")
    template = next((t for t in TEMPLATES if t["id"] == pending.get("id")), None)
    option = next((o for o in (template or {}).get("options", []) if o["id"] == option_id), None)
    if template is None or option is None:
        raise ValueError("BAD_OPTION")
    effects = dict(option.get("effects") or {})
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is not None and effects.get("wealth"):
        household.wealth_bei = round(max(0.0, float(household.wealth_bei or 0) + float(effects["wealth"])), 2)
    if effects.get("health"):
        attrs = _attrs(char)
        body = dict(attrs.get("body") or {})
        body["health"] = round(max(1.0, min(100.0, float(body.get("health", 70)) + float(effects["health"]))), 1)
        attrs["body"] = body
        char.attributes = attrs
    if effects.get("insight"):
        attrs = _attrs(char)
        attrs["insight"] = float(attrs.get("insight") or 0) + float(effects["insight"])
        char.attributes = attrs
    if effects.get("local") or effects.get("honor"):
        await society.add_reputation(session, char, local=int(effects.get("local") or 0), honor=int(effects.get("honor") or 0))
    if effects.get("merit"):
        soc = dict(_attrs(char).get("society") or {})
        soc["merit"] = int(soc.get("merit") or 0) + int(effects["merit"])
        attrs = _attrs(char)
        attrs["society"] = soc
        char.attributes = attrs
    if option.get("memory"):
        from .repositories import CharacterRepo

        await CharacterRepo(session).add_memory(
            character_id=char.id, soul_id=char.soul_id, summary=str(option["memory"]),
            kind="this_life", game_seconds=int(gs), clarity=0.95,
        )
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="fate.choice",
                             payload={"template": template["id"], "option": option_id, "effects": effects},
                             game_seconds=int(gs)))
    fate["pending"] = None
    fate["lastChoice"] = {"date": _today(), "template": template["id"], "option": option_id}
    _save(char, fate)
    await session.flush()
    return {"message": option.get("memory") or "你做了这个选择。", "effects": effects, "state": state(char)}
