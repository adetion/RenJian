"""功业刻辞 / 乡贤榜 API（只读；不排名、不计分）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import honor as honor_service, models
from . import get_db, require_character

router = APIRouter(tags=["honor"])


@router.get("/v1/honor")
async def my_honors(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    return {"honors": await honor_service.list_for_char(session, char)}


@router.get("/v1/honor/{honor_id}")
async def honor_detail(honor_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    rec = await honor_service.get(session, honor_id)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="没有这条记述")
    return {
        "honorId": rec.id,
        "scope": rec.scope,
        "code": rec.code,
        "title": rec.title,
        "text": rec.text,
        "cost": rec.cost,
        "witness": rec.witness,
        "placeId": rec.place_id,
        "gameSeconds": rec.game_seconds,
        "eraTag": rec.era_tag,
    }


@router.get("/v1/locality/{place_id}/worthies")
async def locality_worthies(place_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    return {"placeId": place_id, "worthies": await honor_service.list_locality_worthies(session, place_id)}
