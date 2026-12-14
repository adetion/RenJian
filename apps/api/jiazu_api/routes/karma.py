"""宿忆图鉴：跨世因果谱。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import karma as karma_mod, models
from . import get_db, request_locale, require_any_character

router = APIRouter(tags=["karma"])


@router.get("/v1/karma")
async def get_karma(
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await karma_mod.view(session, char, locale)
