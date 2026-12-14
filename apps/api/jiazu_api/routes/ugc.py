"""UGC：家训（写入家户 JSON，供家谱展示与家族记忆留痕）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models
from .. import timeline as timeline_mod
from ..repositories import new_id
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["ugc"])


class MottoIn(BaseModel):
    text: str = Field(min_length=1, max_length=60)


@router.get("/v1/family/motto")
async def get_motto(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    motto = (household.trust_policy or {}).get("motto", "") if household is not None else ""
    return {"motto": motto}


@router.post("/v1/family/motto")
async def set_motto(body: MottoIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚无家户")
    text = " ".join(body.text.split()).strip()[:60]
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="家训不能为空")
    policy = dict(household.trust_policy or {})
    first = "motto" not in policy
    policy["motto"] = text
    household.trust_policy = policy
    if first:
        try:
            gs = timeline_mod.scene_gs(char, game_seconds_now())
            session.add(
                models.ChronicleEntry(
                    id=new_id("ce"),
                    scope="family",
                    place_id=char.location_id,
                    character_id=char.id,
                    title="家训·" + text[:12],
                    body=text,
                    game_year=int(gs // 31_556_952),
                )
            )
        except Exception:
            pass
    await session.commit()
    return {"motto": text}
