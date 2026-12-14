"""赋役：当前朝代税负、纳税、应役。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import fiscal as fiscal_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["fiscal"])


class FiscalIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


async def _gs(char: models.Character) -> int:
    return timeline_mod.scene_gs(char, game_seconds_now())


@router.get("/v1/fiscal")
async def get_fiscal(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await fiscal_mod.current(session, char, await _gs(char), locale)


@router.post("/v1/fiscal/pay")
async def pay(
    body: FiscalIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await fiscal_mod.pay(session, char, await _gs(char), body.locale)
    except ValueError as exc:
        mapping = {"NO_HOUSEHOLD": "无户可纳。", "ALREADY_PAID": "本期赋税已完。", "NOT_ENOUGH": "家产不足，可改应役。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法纳税"))
    await session.commit()
    return data


@router.post("/v1/fiscal/corvee")
async def corvee(
    body: FiscalIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await fiscal_mod.corvee(session, char, await _gs(char), body.locale)
    except ValueError as exc:
        mapping = {"NO_HOUSEHOLD": "无户可应役。", "ALREADY_PAID": "本期赋役已完。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法应役"))
    await session.commit()
    return data
