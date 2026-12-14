"""身后名：由 DNA、命途、选择、命簿生成一篇列传。"""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id


async def compose(session: AsyncSession, char: models.Character, identity: Any = None) -> str:
    dna = (await session.execute(select(models.CharacterDNA).where(models.CharacterDNA.character_id == char.id))).scalar_one_or_none()
    threads = list((await session.execute(select(models.DramaThread).where(models.DramaThread.character_id == char.id))).scalars().all())
    choices = list((await session.execute(select(models.ChoiceRecord).where(models.ChoiceRecord.character_id == char.id).order_by(models.ChoiceRecord.created_at.desc()).limit(6))).scalars().all())
    promises = list((await session.execute(select(models.Promise).where(models.Promise.character_id == char.id).limit(5))).scalars().all())
    name = char.name
    origin = dna.origin if dna is not None else "不知何乡"
    lines = ["{}，{}。".format(name, origin)]
    if dna is not None and dna.first_impression:
        lines.append("初生时，{}".format(dna.first_impression))
    if dna is not None:
        temp = dna.temperament or {}
        lines.append("少时{}，所惧者{}。".format(temp.get("desire", "无所求"), temp.get("fear", "无所惧")))
        secret = dna.secret or {}
        if secret.get("text"):
            lines.append("其家有一事未明：{}".format(secret.get("text")))
    for t in threads[:2]:
        lines.append("{}，{}".format(t.title, t.stakes))
    if choices:
        lines.append("平生所择：" + "；".join(c.choice_label for c in choices[:3] if c.choice_label) + "。")
    if promises:
        lines.append("未了之诺：" + "；".join(p.text for p in promises[:2]) + "。")
    lines.append("卒，年{}。".format(int(float(char.age_gy or 0))))
    text = "".join(lines)
    session.add(models.ChronicleEntry(id=new_id("ce"), scope="character", place_id=char.location_id, character_id=char.id, title="列传·{}".format(name), body=text, game_year=int(char.death_game_seconds or 0) // 31_556_952))
    await session.flush()
    return text
