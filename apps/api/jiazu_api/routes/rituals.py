"""礼制仪式 API：婚、育、成长。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, rituals as ritual_service
from .. import timeline as timeline_mod
from . import current_player_id, game_seconds_now, get_db, require_character

router = APIRouter(tags=["rituals"])


class RitualStartIn(BaseModel):
    key: str = Field(min_length=3, max_length=48)
    subjectId: Optional[str] = Field(default=None, max_length=32)
    partnerId: Optional[str] = Field(default=None, max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class RitualStepIn(BaseModel):
    stepId: Optional[str] = Field(default=None, max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class RitualRespondIn(BaseModel):
    accept: bool = Field(default=True)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


_ERR = {
    "NO_RITUAL": "没有这项礼仪",
    "SUBJECT_REQUIRED": "请指定行礼的孩子",
    "NO_SUBJECT": "找不到行礼对象",
    "PARTNER_REQUIRED": "请指定六礼的另一方",
    "NO_PARTNER": "找不到另一方",
    "BAD_PARTNER": "六礼双方须为异性",
    "PARTNER_REMOTE": "另一方不在当前地点，不能直接行六礼；可先写信约定",
    "NOT_HOUSEHOLD": "只能为同户的孩子行礼",
    "TOO_EARLY": "还没到行礼的年龄",
    "MISSED": "已过了可以补礼的窗口",
    "GENDER": "此项礼仪与当前性别不符",
    "NOT_MARRIED": "尚未成婚，不能行成婚礼",
    "NOT_HOST": "你不是这场礼仪的主持人",
    "WAITING": "各方尚未齐礼，请等受邀人应允",
    "NOT_ACTOR": "这一步不该由你来做",
    "NOT_INVITED": "你不在这一场礼仪的受邀之列",
    "DECLINED": "受邀人已谢绝此礼",
    "OUT_OF_ORDER": "礼数不可跳步，请按顺序来",
    "DONE": "这场礼仪已经完成",
}


@router.get("/v1/rituals")
async def list_rituals(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    return await ritual_service.catalog(session, char, gs)


@router.post("/v1/rituals/start")
async def start_ritual(
    body: RitualStartIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await ritual_service.start(session, char, key=body.key, subject_id=body.subjectId, partner_id=body.partnerId, gs=gs)
    except ValueError as exc:
        code = str(exc)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_ERR.get(code, "无法开始此礼"))
    await session.commit()
    return result


@router.post("/v1/rituals/{ritual_id}/step")
async def step_ritual(
    ritual_id: str,
    body: RitualStepIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await ritual_service.step(session, char, ritual_id=ritual_id, step_id=body.stepId, gs=gs)
    except ValueError as exc:
        code = str(exc)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_ERR.get(code, "无法继续此礼"))
    await session.commit()
    return result


@router.post("/v1/rituals/{ritual_id}/respond")
async def respond_ritual(
    ritual_id: str,
    body: RitualRespondIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await ritual_service.respond(session, char, ritual_id=ritual_id, accept=body.accept, gs=gs)
    except ValueError as exc:
        code = str(exc)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_ERR.get(code, "无法答复此礼"))
    await session.commit()
    return result
