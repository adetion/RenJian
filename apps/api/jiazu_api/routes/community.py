from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from .. import community as mod, models
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["community"])


class ContributeIn(BaseModel):
    choice: str = Field(max_length=16)


@router.get("/v1/community")
async def community(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    from .. import timeline as timeline_mod

    if timeline_mod.is_private(char):
        return {"event": None, "note": "史实回望中，里中公事不在这一世。"}
    data = await mod.list_for(session, char, game_seconds_now())
    await session.commit()
    return data


@router.post("/v1/community/contribute")
async def contribute(body: ContributeIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    from .. import timeline as timeline_mod

    if timeline_mod.is_private(char):
        raise HTTPException(status_code=409, detail="史实回望中，里中公事只属于那一世。")
    if float(char.age_gy or 0.0) < 15.0:
        raise HTTPException(status_code=409, detail="尚在年少，里中公事由长辈出面。")
    gs = game_seconds_now()
    try:
        data = await mod.contribute(session, char, body.choice, gs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="这件事已经了结，或你已经出过力。")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="community", source_id=body.choice, code="community.contribute", domain="reputation", zh="你在里中公事上出了力：{}。里人会记住你的选择。".format(body.choice), en="You contributed to a local affair.", severity=0.35, due_in_days=14, effects={"reputation": {"local": 1}}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return data
