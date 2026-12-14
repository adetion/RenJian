"""世相：农桑/阶层/名望/民风/节庆/气象地理/商贸/金融/职业/政体军事。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, society as society_mod, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["society"])


class OccupationIn(BaseModel):
    occupationId: str = Field(min_length=1, max_length=24)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class MilitaryIn(BaseModel):
    action: str = Field(pattern="^(join|leave)$")
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class FinanceIn(BaseModel):
    action: str = Field(pattern="^(borrow|repay)$")
    amount: float = Field(gt=0, le=10000)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/society")
async def get_society(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    return await society_mod.state(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)


@router.post("/v1/society/occupation")
async def set_occupation(
    body: OccupationIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await society_mod.set_occupation(session, char, body.occupationId, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此身不可任此职业。" if body.locale == "zh" else "This occupation is not open to you.")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="society", source_id=body.occupationId, code="society.occupation", domain="reputation", zh="你选择了「{}」作为此生的职分。".format(body.occupationId), en="You chose an occupation.", severity=0.5, due_in_days=30, effects={"memory": "你选定了职分。"}, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data


@router.post("/v1/society/military")
async def military(
    body: MilitaryIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await society_mod.military(session, char, body.action, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此身不可应役。" if body.locale == "zh" else "You cannot serve.")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="society", source_id=body.action, code="society.military.{}".format(body.action), domain="reputation", zh="你{}了兵役；身体与家中的日子都会受影响。".format("应" if body.action == "join" else "退"), en="You changed military service.", severity=0.55, due_in_days=30, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data


@router.post("/v1/society/finance")
async def finance(
    body: FinanceIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await society_mod.finance(session, char, body.action, body.amount, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"TOO_YOUNG": "尚未成人，不能独立借贷。", "LIMIT": "借贷超出信用/家产限额。", "CANNOT_REPAY": "无足够贝或欠款不足。", "NO_HOUSEHOLD": "无户可借。", "BAD_ACTION": "不明钱法。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法办理"))
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="finance", source_id=body.action, code="finance.{}".format(body.action), domain="wealth", zh="你{}了{}贝；家中的钱法从此改变。".format("借" if body.action == "borrow" else "还", body.amount), en="You changed household finance.", severity=0.5, due_in_days=30, effects={"memory": "钱法有变动。"}, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data
