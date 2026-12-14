"""农桑：佃租、水利、农时。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, society as society_mod, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["agrarian"])


class LeaseIn(BaseModel):
    action: str = Field(pattern="^(take|release)$")
    mu: float = Field(gt=0, le=200)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class IrrigateIn(BaseModel):
    mu: float = Field(gt=0, le=100)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/agrarian")
async def get_agrarian(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    data = await society_mod.state(session, char, timeline_mod.scene_gs(char, game_seconds_now()), locale)
    return {"agriculture": data["agriculture"], "note": data["agriculture"].get("note", "")}


@router.post("/v1/agrarian/lease")
async def lease(
    body: LeaseIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        result = await society_mod.lease(session, char, body.action, body.mu, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"TOO_YOUNG": "尚未成人，不能独立佃田。", "NOT_ENOUGH": "押贝不足。", "TOO_MUCH": "退佃亩数超过所佃。", "BAD_AMOUNT": "亩数不合。", "NO_HOUSEHOLD": "无户可佃。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法佃田"))
    try:
        from .. import causality
        gs = timeline_mod.scene_gs(char, game_seconds_now())
        await causality.record_major(session, char, source_kind="agrarian", source_id=body.action, code="agrarian.{}".format(body.action), domain="wealth", zh="你{}了{}亩田。田里的水与租会在此后改变。".format("佃入" if body.action == "take" else "退佃", body.mu), en="You changed land tenure by {} mu.".format(body.mu), severity=0.4, due_in_days=30, effects={"memory": "田亩有了变化。"}, game_seconds=gs)
    except Exception: pass
    try:
        from .. import causality
        gs = timeline_mod.scene_gs(char, game_seconds_now())
        await causality.record_major(session, char, source_kind="agrarian", source_id="irrigate", code="agrarian.irrigate", domain="wealth", zh="你修了{}亩水浇地。水会记住这次修整。".format(body.mu), en="You irrigated {} mu.".format(body.mu), severity=0.4, due_in_days=30, effects={"memory": "水浇地修成了。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return result


@router.post("/v1/agrarian/irrigate")
async def irrigate(
    body: IrrigateIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        result = await society_mod.irrigate(session, char, body.mu, timeline_mod.scene_gs(char, game_seconds_now()), body.locale)
    except ValueError as exc:
        mapping = {"TOO_YOUNG": "尚未成人，不能主持水利。", "NOT_ENOUGH": "贝不足。", "TOO_MUCH": "亩数超过田亩。", "BAD_AMOUNT": "亩数不合。", "NO_HOUSEHOLD": "无户可修。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法修水利"))
    try:
        from .. import causality
        gs = timeline_mod.scene_gs(char, game_seconds_now())
        await causality.record_major(session, char, source_kind="agrarian", source_id="irrigate", code="agrarian.irrigate", domain="wealth", zh="你修了{}亩水浇地。水会记住这次修整。".format(body.mu), en="You irrigated {} mu.".format(body.mu), severity=0.4, due_in_days=30, effects={"memory": "水浇地修成了。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return result
