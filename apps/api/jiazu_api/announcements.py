"""天下公告：世界大事/地方公共事件/赛季要闻的系统消息。"""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id


async def list_announcements(session: AsyncSession, module_id: str = "", limit: int = 8) -> List[Dict[str, Any]]:
    q = select(models.WorldChatMessage).where(
        models.WorldChatMessage.channel == "system",
        models.WorldChatMessage.location_id == "*",
    )
    if module_id:
        q = q.where(models.WorldChatMessage.module_id == module_id)
    rows = list((await session.execute(q.order_by(models.WorldChatMessage.created_at.desc()).limit(max(1, min(30, limit))))).scalars().all())
    rows.reverse()
    return [
        {"id": m.id, "text": m.text, "gameSeconds": int(m.game_seconds or 0), "createdAt": m.created_at.isoformat() if m.created_at else None}
        for m in rows
    ]


async def announce(session: AsyncSession, *, module_id: str, text: str, game_seconds: int) -> models.WorldChatMessage:
    row = models.WorldChatMessage(
        id=new_id("wc"), channel="system", module_id=module_id or "western_zhou",
        location_id="*", party_id=None, character_id=None, speaker_name="天下",
        text=" ".join(str(text or "").split())[:500], game_seconds=int(game_seconds),
        meta={"line": 0},
    )
    session.add(row)
    await session.flush()
    try:
        from . import realtime
        await realtime.publish_room("world:all", {"type": "announcement", "text": row.text, "gameSeconds": int(game_seconds)})
    except Exception:
        pass
    return row
