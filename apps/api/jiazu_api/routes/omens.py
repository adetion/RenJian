from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from .. import timeline as timeline_mod, models, omens as mod
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["omens"])


class InterpretIn(BaseModel):
    choice: str = Field(max_length=16)


@router.get("/v1/omens")
async def omens(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    return {"omens": await mod.list_for(session, char)}


@router.post("/v1/omens/{omen_id}/interpret")
async def interpret(omen_id: str, body: InterpretIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    if float(char.age_gy or 0.0) < 15.0:
        raise HTTPException(status_code=409, detail="尚在年少，异兆由长辈解释；你只能看着。")
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        data = await mod.interpret(session, char, omen_id, body.choice, gs)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="这个异兆已经不能再看，或没有这个选择。")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="omen", source_id=omen_id, code="omen.interpret", domain="inner", zh="你解释了那个异兆。这个解释会影响你之后看待同一件事的方式。", en="You interpreted an omen; it will color later judgement.", severity=0.35, due_in_days=7, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return data
