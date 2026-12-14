"""异兆：传说/宗教层的可玩入口。不是预言系统，是“你如何解释它”。"""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society
from .repositories import new_id

CHOICES = {
    "sacrifice": {"label": "祭", "hint": "可能失去：贝、时间", "honor": 1, "local": 1, "insight": 1},
    "investigate": {"label": "查", "hint": "可能失去：安全、安宁", "insight": 2, "health": -1},
    "suppress": {"label": "压", "hint": "可能失去：心安", "family_trust": 1, "insight": -1},
}


async def ensure(session: AsyncSession, char: models.Character, dna: models.CharacterDNA) -> Dict[str, Any]:
    row = (await session.execute(select(models.Omen).where(models.Omen.character_id == char.id).order_by(models.Omen.created_at.desc()).limit(1))).scalar_one_or_none()
    if row is None:
        text = str(dna.omen or "夜里有一个梦，醒来时只剩一点影子。")
        row = models.Omen(id=new_id("om"), character_id=char.id, text=text[:240], source="祖灵与旧梦")
        session.add(row)
        await session.flush()
    return state(row)


def state(row: models.Omen) -> Dict[str, Any]:
    return {
        "id": row.id, "text": row.text, "source": row.source, "status": row.status,
        "interpretation": row.interpretation,
        "choices": [{"id": k, "label": v["label"], "hint": v["hint"]} for k, v in CHOICES.items()],
    }


async def interpret(session: AsyncSession, char: models.Character, omen_id: str, choice: str, game_seconds: int = 0) -> Dict[str, Any]:
    row = await session.get(models.Omen, omen_id)
    if row is None or row.character_id != char.id:
        raise ValueError("NOT_FOUND")
    if row.status != "unread":
        raise ValueError("CLOSED")
    data = CHOICES.get(choice)
    if data is None:
        raise ValueError("BAD_CHOICE")
    attrs = dict(char.attributes or {})
    for key in ("insight", "family_trust"):
        if data.get(key):
            attrs[key] = float(attrs.get(key) or 0) + float(data[key])
    if data.get("health"):
        body = dict(attrs.get("body") or {})
        body["health"] = round(max(1.0, min(100.0, float(body.get("health", 70)) + float(data["health"]))), 1)
        attrs["body"] = body
    if choice == "sacrifice":
        household = await session.get(models.Household, char.household_id) if char.household_id else None
        if household is None or float(household.wealth_bei or 0) < 0.5:
            raise ValueError("NO_MONEY")
        household.wealth_bei = round(float(household.wealth_bei or 0) - 0.5, 2)
    char.attributes = attrs
    try:
        await society.add_reputation(session, char, local=int(data.get("local") or 0), honor=int(data.get("honor") or 0))
    except Exception:
        pass
    row.status = "interpreted"
    row.interpretation = str(data["label"])
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="omen.interpreted", payload={"omenId": row.id, "choice": choice}, game_seconds=int(game_seconds or 0)))
    await session.flush()
    texts = {
        "sacrifice": "你备了祭品。香火直直上去，老人说这是好兆。",
        "investigate": "你顺着梦里的路走了一趟，什么都没找到，却记住了那个方向。",
        "suppress": "你没有再说起这件事，把它压回夜里。",
    }
    return {"message": texts[choice], "omen": state(row)}


async def list_for(session: AsyncSession, char: models.Character) -> List[Dict[str, Any]]:
    rows = list((await session.execute(select(models.Omen).where(models.Omen.character_id == char.id).order_by(models.Omen.created_at.desc()).limit(10))).scalars().all())
    return [state(x) for x in rows]
