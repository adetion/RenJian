"""跨场景/跨世的人生编年：把已发生的关键抉择、了结的后果、世人所记、了却之事，
压成一段可注入的简述。

不是日志，也不做流水账：只为让模型在下一场仍记得「这个人此前活成了什么样子」。
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models


async def chronicle(session: AsyncSession, char: models.Character, limit: int = 6) -> str:
    parts = []
    try:
        rows = list(
            (
                await session.execute(
                    select(models.ChoiceRecord)
                    .where(models.ChoiceRecord.character_id == char.id)
                    .order_by(models.ChoiceRecord.created_at.desc())
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        labels = [str(r.choice_label or "").strip() for r in reversed(rows) if str(r.choice_label or "").strip()]
        if labels:
            parts.append("你曾抉择：" + "、".join(labels))
    except Exception:
        pass
    try:
        rows = list(
            (
                await session.execute(
                    select(models.LifeConsequence)
                    .where(models.LifeConsequence.character_id == char.id, models.LifeConsequence.status == "resolved")
                    .order_by(models.LifeConsequence.resolved_game_seconds.desc())
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        sums = [str(r.summary_zh or "").strip() for r in reversed(rows) if str(r.summary_zh or "").strip()]
        if sums:
            parts.append("已了结：" + "；".join(sums))
    except Exception:
        pass
    try:
        rows = list(
            (
                await session.execute(
                    select(models.HonorRecord)
                    .where(models.HonorRecord.character_id == char.id)
                    .order_by(models.HonorRecord.game_seconds.desc())
                    .limit(4)
                )
            )
            .scalars()
            .all()
        )
        titles = [str(r.title or "").strip() for r in reversed(rows) if str(r.title or "").strip()]
        if titles:
            parts.append("世人记得：" + "、".join(titles))
    except Exception:
        pass
    try:
        rows = list(
            (
                await session.execute(
                    select(models.DramaThread)
                    .where(models.DramaThread.character_id == char.id, models.DramaThread.status == "resolved")
                    .order_by(models.DramaThread.created_at.desc())
                    .limit(4)
                )
            )
            .scalars()
            .all()
        )
        titles = [str(r.title or "").strip() for r in reversed(rows) if str(r.title or "").strip()]
        if titles:
            parts.append("了却之事：" + "、".join(titles))
    except Exception:
        pass
    return "；".join(p for p in parts if p)[:600]
