"""情景动作盘与个人活动时钟 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import actions as action_mod, activity as activity_mod, models
from .. import timeline as timeline_mod
from . import get_db, game_seconds_now, request_locale, require_character

router = APIRouter(tags=["actions"])


@router.get("/v1/actions")
async def get_actions(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await action_mod.context(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.get("/v1/activity")
async def get_activity(
    char: models.Character = Depends(require_character),
    locale: str = Depends(request_locale),
) -> dict:
    return activity_mod.state(char, timeline_mod.scene_gs(char, game_seconds_now()), locale)
