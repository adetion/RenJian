from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from .. import timeline as timeline_mod, models, religion as mod
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["religion"])


class OfferIn(BaseModel):
    amount: float = Field(default=1.0, ge=0.5, le=20.0)


class TabooIn(BaseModel):
    observe: bool = True


@router.get("/v1/religion")
async def state(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    if timeline_mod.is_private(char):
        return {"cults": [], "note": "史实回望中，祠社只随本乡旧俗。"}
    return await mod.state(session, char)


@router.post("/v1/religion/{cult_id}/join")
async def join(cult_id: str, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    if float(char.age_gy or 0.0) < 15.0:
        raise HTTPException(status_code=409, detail="尚在年少，随家人参与祭祀，不可独立入社。")
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        data = await mod.join(session, char, cult_id, gs)
    except ValueError:
        raise HTTPException(status_code=404, detail="没有这个社。")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="religion", source_id=cult_id, code="religion.join", domain="inner", zh="你入了{}，从此受其戒律与香火牵连。".format(cult_id), en="You joined a local cult.", severity=0.45, due_in_days=20, effects={"memory": "你入了一个社。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return data


@router.post("/v1/religion/{cult_id}/taboo")
async def taboo(cult_id: str, body: TabooIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    if float(char.age_gy or 0.0) < 15.0:
        raise HTTPException(status_code=409, detail="尚在年少，戒律由长辈教导。")
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        data = await mod.taboo(session, char, cult_id, body.observe, gs)
    except ValueError:
        raise HTTPException(status_code=404, detail="你不在这个社。")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="religion", source_id=cult_id, code="religion.taboo", domain="inner", zh="你决定{}戒律；这会改变你此后的选择。".format("守" if body.observe else "破"), en="You changed a cult taboo.", severity=0.3, due_in_days=15, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return data


@router.post("/v1/religion/{cult_id}/offer")
async def offer(cult_id: str, body: OfferIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    if float(char.age_gy or 0.0) < 15.0:
        raise HTTPException(status_code=409, detail="尚在年少，不可独立供奉。")
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        data = await mod.offer(session, char, cult_id, body.amount, gs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="你还不能供奉：{}".format(exc))
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="religion", source_id=cult_id, code="religion.offer", domain="inner", zh="你向{}献上{}。香火会记住这份心意。".format(cult_id, body.amount), en="You made an offering.", severity=0.25, due_in_days=10, effects={"memory": "你供奉过。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return data
