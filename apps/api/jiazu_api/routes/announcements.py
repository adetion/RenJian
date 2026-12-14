"""天下公告 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from .. import announcements as ann_mod, openworld
from .. import timeline as timeline_mod
from . import game_seconds_now, get_db, require_character_fast

router = APIRouter(tags=["announcements"])


@router.get("/v1/world/announcements")
async def get_announcements(
    limit: int = Query(default=8, ge=1, le=30),
    char=Depends(require_character_fast),
    session: AsyncSession = Depends(get_db),
) -> dict:
    era = openworld.era_context(char, timeline_mod.scene_gs(char, game_seconds_now()))
    return {"announcements": await ann_mod.list_announcements(session, str(era.get("moduleId") or ""), limit)}
