"""开放世界营生 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, worldwork
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["worldwork"])


class WorkIn(BaseModel):
    activity: str = Field(min_length=1, max_length=24)


@router.post("/v1/world/work")
async def work(
    body: WorkIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await worldwork.work(session, char, body.activity, game_seconds_now())
    except ValueError as exc:
        mapping = {
            "BAD_ACTIVITY": "没有这种营生", "TOO_YOUNG": "年幼，不能独立营生",
            "DEAD": "此生已终", "NOT_OCCUPATION": "这与你的职分不合",
            "DAILY_DONE": "今日已做过一件营生", "OUT_OF_SEASON": "此时不是农时",
            "NO_HOUSEHOLD": "无户可记账",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "今日做不得"))
    await session.commit()
    return data
