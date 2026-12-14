"""家族接力托管 API。"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import family_trust as trust_mod, models
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["family"])


class TrustIn(BaseModel):
    stewardCharacterId: Optional[str] = Field(default=None, max_length=32)
    policy: Dict[str, Any] = Field(default_factory=dict)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/family/trust")
async def get_trust(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await trust_mod.view(session, char, locale)


@router.post("/v1/family/trust")
async def set_trust(
    body: TrustIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        household = await trust_mod.set_steward(session, char, body.stewardCharacterId, body.policy)
    except ValueError as exc:
        code = str(exc)
        mapping = {
            "NO_HOUSEHOLD": "无户可托",
            "TOO_YOUNG": "尚未成人，不能安排家族托管",
            "NOT_HEAD": "只有户主可以安排托管",
            "BAD_STEWARD": "此人不可作为托管人",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(code, "无法安排托管"))
    try:
        from .. import causality
        gs = game_seconds_now()
        await causality.record_major(session, char, source_kind="family", source_id="trust", code="family.trust", domain="family", zh="你安排了家族托管。你若不在，门户将按你的嘱托守住。", en="You arranged household stewardship.", severity=0.55, due_in_days=30, effects={"memory": "你托付了家门户。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    data = await trust_mod.view(session, char, body.locale)
    data["message"] = "已托付家族；托管只守门户，不冒充玩家。" if body.locale != "en" else "The household is entrusted; the steward will not impersonate players."
    return data
