"""官阶与军功 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import career as career_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["career"])


class CareerIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/career")
async def get_career(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await career_mod.state(session, char, locale, timeline_mod.scene_gs(char, game_seconds_now()))


@router.post("/v1/career/drill")
async def drill(
    body: CareerIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await career_mod.drill(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"NOT_ALLOWED": "此身不可操练。", "NOT_SERVING": "尚未服役，不能操练军阵。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法操练"))
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="career", source_id="drill", code="career.drill", domain="reputation", zh="你操练了一阵；身体与军中的位置会记住这份力气。", en="You drilled.", severity=0.25, due_in_days=7, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data


@router.post("/v1/career/apply")
async def apply_office(
    body: CareerIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await career_mod.apply_office(session, char, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="军功、乡评、族望或年岁未到，尚不能授官。" if body.locale != "en" else "Merit, standing or age not sufficient for office.")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="career", source_id="apply", code="career.apply", domain="reputation", zh="你谋求官职；名望、族望与军功都会影响结果。", en="You sought office.", severity=0.5, due_in_days=30, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data
