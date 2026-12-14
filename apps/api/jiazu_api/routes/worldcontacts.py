"""故交簿 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, worldcontacts
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["worldcontacts"])


class AddContactIn(BaseModel):
    targetCharacterId: str = Field(min_length=1, max_length=32)


@router.get("/v1/world/contacts")
async def list_contacts(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return {"contacts": await worldcontacts.list_contacts(session, char, game_seconds_now())}


@router.post("/v1/world/contacts")
async def add_contact(
    body: AddContactIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        row = await worldcontacts.add_contact(session, char, body.targetCharacterId)
    except ValueError as exc:
        mapping = {"SELF": "不能与自己结故交", "NO_TARGET": "此人不在此世", "OTHER_REALM": "此人不与你同世",
                   "REMOTE": "须在同地相识", "ALREADY": "已在故交簿中"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法结为故交"))
    await session.commit()
    return {"contactId": row.id, "message": "已记入故交簿。"}


@router.delete("/v1/world/contacts/{target_id}")
async def remove_contact(
    target_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        await worldcontacts.remove_contact(session, char, target_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="故交簿中没有此人")
    await session.commit()
    return {"removed": True, "targetId": target_id}
