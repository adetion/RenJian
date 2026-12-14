"""心之所向：人设驱动的三条有限牵挂。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, persona as persona_mod, threads as thread_mod
from . import get_db, request_locale, require_character

router = APIRouter(tags=["threads"])


@router.get("/v1/threads")
async def get_threads(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    if float(char.age_gy or 0.0) < 7:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="尚在幼年：先长大，才会有能牵住一生的心愿。" if locale == "zh" else "Too young for a life-long wish.",
        )
    identity = await session.get(models.Identity, char.identity_id)
    persona = await persona_mod.ensure_persona(session, char, identity)
    thread_mod.ensure_threads(persona)
    return thread_mod.view(char, persona, locale)
