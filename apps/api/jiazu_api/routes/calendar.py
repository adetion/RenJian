"""岁时日历 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import calendar as calendar_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["calendar"])


@router.get("/v1/calendar")
async def get_calendar(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return calendar_mod.overview(timeline_mod.scene_gs(char, game_seconds_now()), locale)
