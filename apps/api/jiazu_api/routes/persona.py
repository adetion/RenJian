"""当前人设与自省：主人公的性情、所重、所惧、所愿，以及感悟带来的漂移。"""

from __future__ import annotations

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, persona as persona_mod
from . import get_db, game_seconds_now, request_locale, require_character

router = APIRouter(tags=["persona"])


class ReflectIn(BaseModel):
    text: str = Field(default="", max_length=160)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


async def _ensure(char: models.Character, session: AsyncSession):
    identity = await session.get(models.Identity, char.identity_id)
    persona = await persona_mod.ensure_persona(session, char, identity)
    return persona


@router.get("/v1/persona")
async def get_persona(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    persona = await _ensure(char, session)
    return persona_mod.current_view(char, persona, locale)


@router.post("/v1/persona/reflect")
async def reflect(
    body: ReflectIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    persona = await _ensure(char, session)
    view = persona_mod.current_view(char, persona, body.locale)
    if not view.get("canReflect"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="尚不能自省：先长大些，才能把心里的话说清楚。" if body.locale == "zh" else "Too young to reflect; first grow into words.",
        )
    gs = game_seconds_now()
    result = await persona_mod.reflect(
        session, char, persona, body.text, gs, body.locale
    )
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="persona", source_id="reflect", code="persona.reflect", domain="inner", zh="你自省：{}。这次自省改变了你对自己的理解。".format(body.text[:120]), en="You reflected on yourself.", severity=0.2, due_in_days=5, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {**result, "persona": persona_mod.current_view(char, persona, body.locale)}
