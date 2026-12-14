"""地方公共事件 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, openworld, publicevents as public_mod, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["public-events"])


class PublicIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")
    kind: str = Field(default="money", pattern="^(money|grain|labor)$")


@router.get("/v1/world/public-event")
async def get_public_event(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await public_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/world/public-event/contribute")
async def contribute(
    body: PublicIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await public_mod.contribute(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale, body.kind)
    except ValueError as exc:
        mapping = {"NO_EVENT": "此地暂无公共事件。", "NO_HOUSEHOLD": "无户可出。", "NOT_ENOUGH": "家产不足。", "NOT_ENOUGH_GRAIN": "存粮不足。", "TOO_TIRED": "精力已尽，先歇一歇。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法出资"))
    await session.commit()
    await openworld.invalidate_map_cache(char)
    return data
