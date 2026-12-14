"""每日家书、每周族议、每月回望：让人每天/每周/每月都有回来的理由。"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society
from .repositories import new_id

WEEKLY = [
    {
        "id": "well",
        "title": "族中要修一口井",
        "text": "族老说井水浅了，各家按人头出钱或出力。",
        "options": [
            {"id": "money", "label": "出贝", "effects": {"wealth": -2, "clan": 2}, "memory": "你为修井出了贝，井台边有人朝你点头。"},
            {"id": "labor", "label": "出力", "effects": {"health": -2, "clan": 2, "local": 1}, "memory": "你在井台边搬了三天土，肩膀酸得抬不起来。"},
            {"id": "delay", "label": "推说再等等", "effects": {"clan": -1}, "memory": "你说再等等，修井的事就搁下了。"},
        ],
    },
    {
        "id": "school",
        "title": "族中要不要送孩子去学",
        "text": "族老问：今年收成尚可，要不要凑一份束脩，送一个孩子去学？",
        "options": [
            {"id": "support", "label": "赞成，凑束脩", "effects": {"wealth": -2, "clan": 1, "honor": 2}, "memory": "族里凑了束脩，你看着那个孩子背着竹简出门。"},
            {"id": "oppose", "label": "不赞成，先顾口粮", "effects": {"local": -1}, "memory": "你说先顾口粮，堂里静了一会儿。"},
            {"id": "ask", "label": "先问孩子自己", "effects": {"insight": 1, "honor": 1}, "memory": "你问了孩子自己，他说想学。"},
        ],
    },
    {
        "id": "granary",
        "title": "族仓借粮",
        "text": "族仓还剩最后几石粟，几户人家来借。",
        "options": [
            {"id": "lend", "label": "借给最急的一户", "effects": {"wealth": -1, "clan": 2, "honor": 1}, "memory": "你把族仓的粟借给了最急的一户。"},
            {"id": "strict", "label": "按规矩，不借", "effects": {"clan": -1}, "memory": "你按规矩没有开仓，来借的人低着头走了。"},
            {"id": "share", "label": "各家均分", "effects": {"clan": 1, "local": 1}, "memory": "族仓最后按户均分，谁也没吃饱，谁也没饿死。"},
        ],
    },
]


def _attrs(char: models.Character) -> Dict[str, Any]:
    return dict(char.attributes or {})


def _save(char: models.Character, key: str, value: Any) -> None:
    attrs = _attrs(char)
    attrs[key] = value
    char.attributes = attrs


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _week() -> str:
    now = datetime.now(timezone.utc)
    return "{}-W{:02d}".format(*now.isocalendar()[:2])


def _month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


async def ensure_daily_letter(session: AsyncSession, char: models.Character, gs: int) -> Optional[models.Letter]:
    attrs = _attrs(char)
    today = _today()
    if attrs.get("dailyLetterDate") == today:
        lid = attrs.get("dailyLetterId")
        return await session.get(models.Letter, lid) if lid else None
    if not char.household_id:
        return None
    members = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.household_id == char.household_id)
                .where(models.Character.id != char.id)
                .where(models.Character.life_state == "alive")
                .order_by(models.Character.birth_game_seconds)
                .limit(4)
            )
        )
        .scalars()
        .all()
    )
    if not members:
        return None
    age = float(char.age_gy or 0)
    sender = next((m for m in members if m.gender == "female"), members[0])
    if age < 3:
        body = "今日你睡得多，醒来就哭。灶上温着米汤，我守着你，不必挂心。"
    elif age < 7:
        body = "今日你在院里玩得满身泥。回来记得先洗手，锅里有粥。"
    elif age < 15:
        body = "今日家里活多，你若得空，把水缸挑满。外头风大，别贪玩。"
    else:
        body = "今日里门那边有人来问事。你若有空，回来一趟，堂里坐坐。"
    letter = models.Letter(
        id=new_id("lt"), from_character_id=sender.id, to_character_id=char.id,
        sender_label=sender.name, body=body, locale="zh", game_seconds=int(gs), read=False,
    )
    session.add(letter)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="daily.letter",
                             payload={"letterId": letter.id, "from": sender.name}, game_seconds=int(gs)))
    attrs = _attrs(char)
    attrs["dailyLetterDate"] = today
    attrs["dailyLetterId"] = letter.id
    char.attributes = attrs
    await session.flush()
    return letter


async def weekly_state(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    if float(char.age_gy or 0) < 7:
        return {"pending": None, "note": "尚在幼年，族议由长辈去开。"}
    week = _week()
    attrs = _attrs(char)
    weekly = dict(attrs.get("weekly") or {})
    if weekly.get("week") == week:
        return {"pending": weekly.get("pending"), "note": "本周族议只此一件。" if weekly.get("pending") else "本周族议已了。"}
    digest = hashlib.sha256("{}:{}".format(char.id, week).encode()).hexdigest()
    topic = WEEKLY[int(digest[:8], 16) % len(WEEKLY)]
    pending = {"id": topic["id"], "title": topic["title"], "text": topic["text"],
               "options": [{"id": o["id"], "label": o["label"]} for o in topic["options"]]}
    weekly = {"week": week, "pending": pending}
    attrs["weekly"] = weekly
    char.attributes = attrs
    return {"pending": pending, "note": "本周族议只此一件；选了就落定。"}


async def weekly_choose(session: AsyncSession, char: models.Character, option_id: str, gs: int) -> Dict[str, Any]:
    attrs = _attrs(char)
    weekly = dict(attrs.get("weekly") or {})
    pending = weekly.get("pending")
    if not pending:
        raise ValueError("NO_COUNCIL")
    topic = next((t for t in WEEKLY if t["id"] == pending.get("id")), None)
    option = next((o for o in (topic or {}).get("options", []) if o["id"] == option_id), None)
    if topic is None or option is None:
        raise ValueError("BAD_OPTION")
    effects = dict(option.get("effects") or {})
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is not None and effects.get("wealth"):
        household.wealth_bei = round(max(0.0, float(household.wealth_bei or 0) + float(effects["wealth"])), 2)
    if effects.get("health"):
        attrs2 = _attrs(char)
        body = dict(attrs2.get("body") or {})
        body["health"] = round(max(1.0, min(100.0, float(body.get("health", 70)) + float(effects["health"]))), 1)
        attrs2["body"] = body
        char.attributes = attrs2
    await society.add_reputation(session, char, clan=int(effects.get("clan") or 0), local=int(effects.get("local") or 0), honor=int(effects.get("honor") or 0))
    if effects.get("insight"):
        attrs2 = _attrs(char); attrs2["insight"] = float(attrs2.get("insight") or 0) + float(effects["insight"]); char.attributes = attrs2
    from .repositories import CharacterRepo

    await CharacterRepo(session).add_memory(
        character_id=char.id, soul_id=char.soul_id, summary=str(option.get("memory") or "族议已定。"),
        kind="this_life", game_seconds=int(gs), clarity=0.9,
    )
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="weekly.council",
                             payload={"topic": topic["id"], "option": option_id, "effects": effects}, game_seconds=int(gs)))
    weekly["pending"] = None
    weekly["chosen"] = option_id
    attrs = _attrs(char); attrs["weekly"] = weekly; char.attributes = attrs
    await session.flush()
    return {"message": option.get("memory") or "族议已定。", "effects": effects, "state": await weekly_state(session, char)}


async def monthly_state(session: AsyncSession, char: models.Character, gs: int) -> Dict[str, Any]:
    month = _month()
    attrs = _attrs(char)
    if attrs.get("monthlyReviewed") == month:
        return {"reviewed": True, "month": month, "text": str(attrs.get("monthlyText") or "")}
    mem_count = int(
        (await session.execute(select(func.count()).select_from(models.Memory).where(models.Memory.character_id == char.id))).scalar_one() or 0
    )
    # 只做轻量回望，不虚构离线；发一次名望/洞察奖励
    text = "本月至此，你已留下 {} 段记忆。日子没有白过。".format(mem_count)
    attrs = _attrs(char)
    attrs["monthlyReviewed"] = month
    attrs["monthlyText"] = text
    attrs["insight"] = float(attrs.get("insight") or 0) + 1
    char.attributes = attrs
    try:
        await society.add_reputation(session, char, honor=1)
    except Exception:
        pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="monthly.review",
                             payload={"month": month, "memories": mem_count}, game_seconds=int(gs)))
    await session.flush()
    return {"reviewed": True, "month": month, "text": text, "memories": mem_count}
