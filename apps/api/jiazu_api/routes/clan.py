"""宗族义庄 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import clan as clan_mod, models, timeline as timeline_mod
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["clan"])


class ContributeIn(BaseModel):
    amount: float = Field(gt=0, le=500)


class ClanIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class LandIn(BaseModel):
    mu: float = Field(gt=0, le=100)


@router.get("/v1/clan")
async def get_clan(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    data = await clan_mod.current(session, char)
    await session.commit()
    return data


@router.post("/v1/clan/contribute")
async def contribute(
    body: ContributeIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await clan_mod.contribute(session, char, body.amount, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NO_ZONG": "此身无宗。", "BAD_AMOUNT": "数目不对。", "NOT_ENOUGH": "家产不足。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法入义庄"))
    await session.commit()
    return data


@router.post("/v1/clan/buy-land")
async def buy_land(
    body: LandIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await clan_mod.buy_land(session, char, body.mu, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NO_ZONG": "此身无宗。", "BAD_AMOUNT": "亩数不对。", "NOT_ENOUGH": "义庄公账不足。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法置族田"))
    await session.commit()
    return data


@router.post("/v1/clan/scholarship")
async def scholarship(
    body: ClanIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await clan_mod.scholarship(session, char, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NO_ZONG": "此身无宗。", "EMPTY": "义庄公账不足。", "ALREADY": "本期已领过助学。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法领取助学"))
    await session.commit()
    return data


@router.post("/v1/clan/relief")
async def relief(
    body: ClanIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await clan_mod.relief(session, char, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NO_ZONG": "此身无宗。", "EMPTY": "义庄公账不足。", "NO_HOUSEHOLD": "无户可支。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法支领"))
    await session.commit()
    return data


class ApplyIn(BaseModel):
    reason: str = Field(default="急难", max_length=40)
    amount: float = Field(gt=0, le=3)


class SupportIn(BaseModel):
    applicationId: str = Field(min_length=1, max_length=32)


class RulesIn(BaseModel):
    contribution: str = Field(default="", max_length=120)
    relief: str = Field(default="", max_length=120)
    school: str = Field(default="", max_length=120)


@router.post("/v1/clan/rules")
async def update_rules(
    body: RulesIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await clan_mod.update_rules(session, char, {"contribution": body.contribution, "relief": body.relief, "school": body.school}, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NO_ZONG": "此身无宗。", "TOO_YOUNG": "年岁尚轻，不能修订族规。", "EMPTY": "未填写新族规。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法修订"))
    await session.commit()
    return data


@router.post("/v1/clan/apply")
async def apply_relief(
    body: ApplyIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await clan_mod.apply_relief(session, char, body.reason, body.amount, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NO_ZONG": "此身无宗。", "BAD_AMOUNT": "数目不合族规。", "BAD_REASON": "事由不合族规。", "ALREADY": "已有待议申请。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法申请"))
    await session.commit()
    return data


@router.post("/v1/clan/support")
async def support_relief(
    body: SupportIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await clan_mod.support_relief(session, char, body.applicationId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NO_ZONG": "此身无宗。", "NO_APPLICATION": "无此申请。", "ALREADY_SUPPORTED": "你已附议。", "EMPTY": "义庄公账不足。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法附议"))
    await session.commit()
    return data
