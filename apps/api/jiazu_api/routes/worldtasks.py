"""地方委托 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, worldtasks
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["worldtasks"])


@router.get("/v1/world/tasks")
async def tasks(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = game_seconds_now()
    rows = await worldtasks.ensure_tasks(session, char, gs)
    mine = await worldtasks.my_tasks(session, char, gs)
    await session.commit()
    return {
        "tasks": [worldtasks.payload(t) for t in rows],
        "mine": [worldtasks.payload(t) for t in mine],
    }


@router.post("/v1/world/tasks/{task_id}/accept")
async def accept(
    task_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        row = await worldtasks.accept(session, char, task_id, game_seconds_now())
    except ValueError as exc:
        mapping = {"TOO_YOUNG": "年未及壮，不能领此委托", "NO_TASK": "此委托已不在",
                   "EXPIRED": "委托已过期", "REMOTE": "不在委托所在之地"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法领委托"))
    await session.commit()
    return {"task": worldtasks.payload(row), "message": "你领下了「{}」。".format(row.title)}


@router.post("/v1/world/tasks/{task_id}/complete")
async def complete(
    task_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await worldtasks.complete(session, char, task_id, game_seconds_now())
    except ValueError as exc:
        mapping = {"NOT_CLAIMED": "此委托不是你领的", "NOT_AT_TARGET": "还没到目的地",
                   "REMOTE": "不在委托之地"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法交差"))
    await session.commit()
    return data
