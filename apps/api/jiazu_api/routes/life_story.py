"""本世生平 API：起承转合、转点、未了之事。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import life_story as story_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["life-story"])


@router.get("/v1/life/story")
async def get_life_story(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await story_mod.overview(session, char, locale, timeline_mod.scene_gs(char, game_seconds_now()))
