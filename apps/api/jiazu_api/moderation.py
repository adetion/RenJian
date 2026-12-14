"""屏蔽/举报/轻量文本安全。真实玩家社交的最低安全底线。"""

from __future__ import annotations

from typing import List, Set

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id

# 只拦截明显辱骂/威胁；不用它审查正常历史叙事
_HARD_TERMS = ("操你", "去死", "杀了你", "傻逼", "婊子")


async def blocked_ids(session: AsyncSession, char: models.Character) -> Set[str]:
    rows = list(
        (
            await session.execute(
                select(models.UserBlock).where(
                    or_(
                        models.UserBlock.blocker_character_id == char.id,
                        models.UserBlock.blocked_character_id == char.id,
                    )
                )
            )
        )
        .scalars()
        .all()
    )
    out: Set[str] = set()
    for r in rows:
        out.add(r.blocked_character_id if r.blocker_character_id == char.id else r.blocker_character_id)
    return out


async def set_block(session: AsyncSession, char: models.Character, target_id: str, block: bool) -> dict:
    if target_id == char.id:
        raise ValueError("SELF")
    target = await session.get(models.Character, target_id)
    if target is None:
        raise ValueError("NO_TARGET")
    row = (
        await session.execute(
            select(models.UserBlock).where(
                models.UserBlock.blocker_character_id == char.id,
                models.UserBlock.blocked_character_id == target.id,
            )
        )
    ).scalar_one_or_none()
    if block and row is None:
        session.add(models.UserBlock(id=new_id("ub"), blocker_character_id=char.id, blocked_character_id=target.id))
    if not block and row is not None:
        await session.delete(row)
    await session.flush()
    return {"blocked": block, "targetId": target.id}


def scan_text(text: str) -> str:
    t = (text or "").strip()
    for term in _HARD_TERMS:
        if term in t:
            return "HARSH_TEXT"
    return ""


async def report(session: AsyncSession, char: models.Character, target_id: str, category: str, text: str) -> models.ModerationReport:
    row = models.ModerationReport(
        id=new_id("mr"), reporter_character_id=char.id, target_character_id=target_id or None,
        category=(category or "other")[:24], text=(text or "")[:1000],
    )
    session.add(row)
    await session.flush()
    return row
