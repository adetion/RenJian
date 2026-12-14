"""今日三事：给玩家每天一个清晰、可完成、有后果的小目标。

不是签到领奖，也不是付费任务；完成后给的是名望、省身与记忆。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society
from .repositories import new_id

POOLS = {
    "infant": [
        {"id": "listen", "label": "听一听院里的声音", "actions": ["listen", "look"], "goal": 1},
        {"id": "sleep", "label": "好好睡一觉", "actions": ["sleep", "wait"], "goal": 1},
        {"id": "look", "label": "看看这间屋子", "actions": ["look", "look_closer"], "goal": 1},
    ],
    "child": [
        {"id": "greet", "label": "向长辈问一声好", "actions": ["greet", "salute"], "goal": 1},
        {"id": "play", "label": "玩一会儿，记住一件小事", "actions": ["play", "look", "listen"], "goal": 1},
        {"id": "help", "label": "帮家里搭一把手", "actions": ["help"], "goal": 1},
    ],
    "student": [
        {"id": "read", "label": "读一段书或习一页字", "actions": ["read", "practice"], "goal": 1},
        {"id": "work", "label": "做一件家里的活计", "actions": ["fetch_water", "cut_wood", "cook", "mend", "farm"], "goal": 1},
        {"id": "look", "label": "看看天色与四邻", "actions": ["look", "look_closer", "listen", "watch_sky"], "goal": 1},
    ],
    "adult": [
        {"id": "family", "label": "与家人说一句话", "actions": ["greet", "ask", "salute", "comfort", "help"], "goal": 1},
        {"id": "work", "label": "完成一件生计", "actions": ["farm", "fetch_water", "cut_wood", "cook", "mend", "read", "practice"], "goal": 1},
        {"id": "world", "label": "看一眼外面的世道", "actions": ["look", "look_closer", "listen", "watch_sky", "market_go"], "goal": 1},
    ],
}


def _today(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).strftime("%Y-%m-%d")


def _attrs(char: models.Character) -> Dict[str, Any]:
    return dict(char.attributes or {})


def _save(char: models.Character, daily: Dict[str, Any]) -> None:
    attrs = _attrs(char)
    attrs["daily"] = daily
    char.attributes = attrs


def _stage(char: models.Character) -> str:
    age = float(char.age_gy or 0)
    if age < 3:
        return "infant"
    if age < 7:
        return "child"
    if age < 15:
        return "student"
    return "adult"


def ensure(char: models.Character) -> Dict[str, Any]:
    today = _today()
    daily = dict(_attrs(char).get("daily") or {})
    if daily.get("date") != today:
        daily = {
            "date": today,
            "tasks": [dict(t, progress=0, done=False) for t in POOLS[_stage(char)]],
            "completed": False,
            "streak": int(daily.get("streak") or 0),
            "lastCompleted": daily.get("lastCompleted") or "",
        }
        _save(char, daily)
    return daily


def state(char: models.Character) -> Dict[str, Any]:
    daily = ensure(char)
    return {
        "date": daily["date"],
        "tasks": [
            {"id": t["id"], "label": t["label"], "progress": int(t.get("progress") or 0), "goal": int(t.get("goal") or 1), "done": bool(t.get("done"))}
            for t in daily["tasks"]
        ],
        "completed": bool(daily["completed"]),
        "streak": int(daily.get("streak") or 0),
        "note": "今日三事不是签到：完成它们，会留下名望与一段记忆。",
    }


async def record_action(session: AsyncSession, char: models.Character, action_id: str, gs: int) -> Dict[str, Any]:
    daily = ensure(char)
    if daily.get("completed"):
        return state(char)
    changed = False
    for t in daily["tasks"]:
        if not t.get("done") and action_id in (t.get("actions") or []):
            t["progress"] = int(t.get("progress") or 0) + 1
            if t["progress"] >= int(t.get("goal") or 1):
                t["done"] = True
            changed = True
    if changed and all(t.get("done") for t in daily["tasks"]):
        daily["completed"] = True
        daily["streak"] = int(daily.get("streak") or 0) + 1 if daily.get("lastCompleted") == _yesterday() else 1
        daily["lastCompleted"] = daily["date"]
        _save(char, daily)
        try:
            await society.add_reputation(session, char, local=1, honor=1)
        except Exception:
            pass
        attrs = _attrs(char)
        attrs["insight"] = float(attrs.get("insight") or 0) + 1.0
        char.attributes = attrs
        from .repositories import CharacterRepo

        await CharacterRepo(session).add_memory(
            character_id=char.id, soul_id=char.soul_id,
            summary="今日三事已了。你做过的那些小事，留在身上。",
            kind="this_life", game_seconds=int(gs), clarity=0.8,
        )
        session.add(models.Event(id=new_id("ev"), character_id=char.id, type="daily.complete",
                                 payload={"date": daily["date"], "streak": daily["streak"]}, game_seconds=int(gs)))
        await session.flush()
    else:
        _save(char, daily)
    return state(char)


def _yesterday() -> str:
    from datetime import timedelta
    return (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
