"""关系详情：双向关系与共同记忆。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, relations as rel_mod
from . import get_db, request_locale, require_any_character

router = APIRouter(tags=["relations"])


@router.get("/v1/relations/{character_id}")
async def relation_detail(
    character_id: str,
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    try:
        return await rel_mod.detail(session, char, character_id, locale)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="查无此人")
