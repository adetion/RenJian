"""灾情/赈济 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import disaster as disaster_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["disaster"])


class DisasterIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/disaster")
async def get_disaster(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await disaster_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/disaster/relief")
async def relief(
    body: DisasterIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await disaster_mod.relief(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"NO_NEED": "此地年景尚可，无需赈济。", "NO_HOUSEHOLD": "无户可出。", "NOT_ENOUGH": "家产不足，出不起赈济。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法赈济"))
    await session.commit()
    return data
