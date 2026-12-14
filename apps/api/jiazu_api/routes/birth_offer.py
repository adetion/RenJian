"""待产空位 API：挂出/取消/列表/查询；认领在 /v1/incarnate 与 /v1/life/rebirth 内完成。"""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import birth_offer as service, models
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["birth-offers"])

_HITS: dict = {}


def _allow(key: str, limit: int = 5, window: float = 60.0) -> bool:
    now = time.time()
    rows = [t for t in _HITS.get(key, []) if now - t < window]
    if len(rows) >= limit:
        _HITS[key] = rows
        return False
    rows.append(now)
    _HITS[key] = rows
    return True

_ERR = {
    "DEAD": "此身已终",
    "NO_SPOUSE": "尚无在世配偶，不能挂出待产",
    "SAME_GENDER": "配偶须为异性",
    "NO_IDENTITY": "身份记录缺失",
    "NO_HOUSEHOLD": "尚无家户",
    "PRIVATE_TIMELINE": "私域/穿越时间线不能挂出共享世界的待产",
    "HOUSEHOLD_INACTIVE": "家户已不在册",
    "OFFER_EXISTS": "本户已有一个待产在进行中",
    "BAD_VISIBILITY": "无效的可见性",
    "CODE_CONFLICT": "邀请码冲突，请重试",
    "NO_OFFER": "没有这项待产",
    "NOT_PARENT": "只有本户父母可以取消",
}


class OfferIn(BaseModel):
    visibility: str = Field(default="open", pattern="^(directed|open)$")
    ttlDays: int = Field(default=7, ge=1, le=30)


@router.get("/v1/family/child/offers/open")
async def open_offers(session: AsyncSession = Depends(get_db)) -> dict:
    return await service.list_open(session)


@router.get("/v1/family/child/offers/lookup")
async def lookup(code: str = Query(..., min_length=4, max_length=64), session: AsyncSession = Depends(get_db)) -> dict:
    try:
        return await service.lookup_by_code(session, code)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=_ERR.get(str(exc), "无效邀请"))


@router.get("/v1/family/child/offers/mine")
async def mine(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    return await service.list_mine(session, char)


@router.post("/v1/family/child/offers")
async def create(body: OfferIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    if not _allow("offer:" + char.id, limit=5, window=60.0):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="挂出待产过于频繁，请稍后再试")
    gs = game_seconds_now()
    try:
        out = await service.create_offer(session, char, visibility=body.visibility, ttl_days=body.ttlDays, gs=gs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_ERR.get(str(exc), "无法挂出待产"))
    await session.commit()
    return out


@router.post("/v1/family/child/offers/{offer_id}/cancel")
async def cancel(offer_id: str, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    gs = game_seconds_now()
    try:
        out = await service.cancel_offer(session, char, offer_id, gs=gs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_ERR.get(str(exc), "无法取消"))
    await session.commit()
    return out
