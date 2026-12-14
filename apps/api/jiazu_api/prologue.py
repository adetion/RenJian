"""序卷·第一日：把第一次看、第一次认人、第一件小事串成可完成的开场。"""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society
from .repositories import new_id

STEPS = {
    "infant": [
        {"id": "look", "label": "先看看你出生的屋子", "actions": ["look", "look_closer"]},
        {"id": "listen", "label": "听一听院里的声音", "actions": ["listen", "smell", "watch_sky"]},
        {"id": "sleep", "label": "睡一觉，把这一天记住", "actions": ["sleep", "wait"]},
    ],
    "child": [
        {"id": "look", "label": "看看你长大的地方", "actions": ["look", "look_closer"]},
        {"id": "greet", "label": "向家里长辈问一声", "actions": ["greet", "salute", "ask"]},
        {"id": "play", "label": "做一件孩子会做的事", "actions": ["play", "help", "look"]},
    ],
    "student": [
        {"id": "look", "label": "看看此刻的院子", "actions": ["look", "look_closer"]},
        {"id": "greet", "label": "与家人说一句话", "actions": ["greet", "ask", "salute"]},
        {"id": "work", "label": "做一件力所能及的事", "actions": ["read", "practice", "fetch_water", "help", "cook"]},
    ],
    "adult": [
        {"id": "look", "label": "看看你此刻所在的地方", "actions": ["look", "look_closer"]},
        {"id": "greet", "label": "与家人或邻人说一句话", "actions": ["greet", "ask", "salute", "comfort"]},
        {"id": "work", "label": "完成一件今日生计", "actions": ["farm", "fetch_water", "cook", "read", "practice", "market_go"]},
    ],
}


def _stage(char: models.Character) -> str:
    age = float(char.age_gy or 0)
    if age < 3:
        return "infant"
    if age < 7:
        return "child"
    if age < 15:
        return "student"
    return "adult"


def _attrs(char: models.Character) -> Dict[str, Any]:
    return dict(char.attributes or {})


def ensure(char: models.Character) -> Dict[str, Any]:
    attrs = _attrs(char)
    p = dict(attrs.get("prologue") or {})
    if not p:
        p = {"stage": _stage(char), "step": 0, "completed": False}
        attrs["prologue"] = p
        char.attributes = attrs
    return p


def state(char: models.Character) -> Dict[str, Any]:
    p = ensure(char)
    steps = STEPS.get(str(p.get("stage") or _stage(char)), STEPS["adult"])
    step = int(p.get("step") or 0)
    return {
        "steps": [{"id": s["id"], "label": s["label"], "done": i < step} for i, s in enumerate(steps)],
        "step": min(step, len(steps)),
        "completed": bool(p.get("completed")),
        "title": "序卷 · 第一日",
        "note": "做完这三件小事，这一生才算真正开始。",
    }


async def record_action(session: AsyncSession, char: models.Character, action_id: str, gs: int) -> Dict[str, Any]:
    p = ensure(char)
    if p.get("completed"):
        return state(char)
    steps = STEPS.get(str(p.get("stage") or _stage(char)), STEPS["adult"])
    step = int(p.get("step") or 0)
    if step >= len(steps):
        p["completed"] = True
    elif action_id in (steps[step].get("actions") or []):
        p["step"] = step + 1
        if p["step"] >= len(steps):
            p["completed"] = True
            try:
                await society.add_reputation(session, char, local=1, honor=1)
            except Exception:
                pass
            attrs = _attrs(char)
            attrs["insight"] = float(attrs.get("insight") or 0) + 1
            char.attributes = attrs
            from .repositories import CharacterRepo

            await CharacterRepo(session).add_memory(
                character_id=char.id, soul_id=char.soul_id,
                summary="序卷第一日已了：你看过、听过、也做过一件小事。",
                kind="this_life", game_seconds=int(gs), clarity=0.9,
            )
            session.add(models.Event(id=new_id("ev"), character_id=char.id, type="prologue.complete",
                                     payload={"stage": p.get("stage")}, game_seconds=int(gs)))
    attrs = _attrs(char)
    attrs["prologue"] = p
    char.attributes = attrs
    await session.flush()
    return state(char)
