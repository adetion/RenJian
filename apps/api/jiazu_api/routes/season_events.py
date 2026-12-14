"""赛季世界事件 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, season_events
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["season-events"])


class ContributeIn(BaseModel):
    choice: str = Field(min_length=1, max_length=24)


@router.get("/v1/world/season-event")
async def current_event(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    row = await season_events.ensure_event(session, char, game_seconds_now())
    await session.commit()
    return {"event": season_events.payload(row) if row else None}


@router.post("/v1/world/season-event/{event_id}/contribute")
async def contribute(
    event_id: str,
    body: ContributeIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await season_events.contribute(session, char, event_id, body.choice, game_seconds_now())
    except ValueError as exc:
        mapping = {
            "NO_EVENT": "此事件已了", "TOO_YOUNG": "年少，不能参与此事",
            "BAD_CHOICE": "没有这个选择", "ALREADY": "你已出过力",
            "NO_MONEY": "家中贝不足", "NO_HOUSEHOLD": "无户可记账", "DEAD": "此生已终",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "此刻无法参与"))
    await session.commit()
    return data
