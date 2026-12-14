"""边塞战事 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import battle as battle_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["battle"])


class BattleIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/battle")
async def get_battle(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await battle_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/battle/join")
async def join(
    body: BattleIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await battle_mod.join(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此刻不能出战：须在边地、在役且本期未战。")
    await session.commit()
    return data
