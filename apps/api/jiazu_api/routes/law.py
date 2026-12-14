"""刑名诉讼 API：查看本朝律法、告官/调处。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import law as law_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["law"])


class CaseIn(BaseModel):
    kind: str = Field(pattern="^(land|debt|theft|family)$")
    strategy: str = Field(default="file", pattern="^(file|mediate)$")
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/law")
async def get_law(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await law_mod.current(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/law/case")
async def file_case(
    body: CaseIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await law_mod.file_case(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.kind, body.strategy, body.locale)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此案不可告。")
    await session.commit()
    return data
