"""边塞/关卡 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import frontier as frontier_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["frontier"])


class FrontierIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/frontier")
async def get_frontier(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await frontier_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/frontier/patrol")
async def patrol(
    body: FrontierIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await frontier_mod.patrol(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"NOT_FRONTIER": "此处非边地，无须巡边。", "NOT_SERVING": "尚未服役，不能随军巡边。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法巡边"))
    await session.commit()
    return data
