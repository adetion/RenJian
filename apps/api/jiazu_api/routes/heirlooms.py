from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from .. import heirloom as mod, models
from . import get_db, require_character
router = APIRouter(tags=["heirlooms"])
@router.get("/v1/heirlooms")
async def heirlooms(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    return {"heirlooms": await mod.list_for(session, char)}
