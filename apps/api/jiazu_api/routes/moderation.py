"""屏蔽/举报 API。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, moderation
from .. import timeline as timeline_mod
from ..config import settings
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["moderation"])


class BlockIn(BaseModel):
    characterId: str = Field(min_length=1, max_length=32)
    block: bool = True


class ReportIn(BaseModel):
    characterId: Optional[str] = Field(default=None, max_length=32)
    category: str = Field(default="other", max_length=24)
    text: str = Field(default="", max_length=1000)


@router.get("/v1/moderation/blocks")
async def blocks(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    return {"characterIds": sorted(await moderation.blocked_ids(session, char))}


@router.post("/v1/moderation/block")
async def block(
    body: BlockIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await moderation.set_block(session, char, body.characterId, body.block)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="查无此人")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="moderation", source_id=body.characterId or "", code="moderation.block" if body.block else "moderation.unblock", domain="relationship", zh="你{}了一个人的往来。".format("断绝" if body.block else "恢复"), en="You changed a block.", severity=0.2, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data


@router.post("/v1/moderation/report")
async def report(
    body: ReportIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    row = await moderation.report(session, char, body.characterId or "", body.category, body.text)
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="moderation", source_id=row.id, code="moderation.report", domain="relationship", zh="你向里中/官面报告了一件事。", en="You reported an incident.", severity=0.2, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return {"reportId": row.id, "status": row.status}


@router.get("/v1/admin/moderation/reports")
async def admin_reports(
    x_admin_token: Optional[str] = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="管理员 token 无效")
    rows = list((await session.execute(select(models.ModerationReport).order_by(models.ModerationReport.created_at.desc()).limit(100))).scalars().all())
    return {"reports": [{"id": r.id, "reporter": r.reporter_character_id, "target": r.target_character_id, "category": r.category, "text": r.text, "status": r.status} for r in rows]}
