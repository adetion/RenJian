from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from .. import models, prologue as mod
from . import get_db, require_character
router = APIRouter(tags=["prologue"])
@router.get("/v1/prologue")
async def get_prologue(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    data = mod.state(char)
    await session.commit()
    return data
