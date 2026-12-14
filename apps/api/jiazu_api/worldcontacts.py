"""故交簿：同地认识的真实玩家，可跨地写信；不替代关系/亲缘。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, openworld, timeline
from .repositories import new_id


def _aware(dt):
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


async def list_contacts(session: AsyncSession, char: models.Character, gs: int) -> List[Dict[str, Any]]:
    rows = list(
        (
            await session.execute(
                select(models.WorldContact).where(models.WorldContact.character_id == char.id)
                .order_by(models.WorldContact.created_at.desc())
            )
        ).scalars().all()
    )
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=openworld.ONLINE_WINDOW_SECONDS)
    out = []
    from . import locations as loc_mod
    for row in rows:
        target = await session.get(models.Character, row.target_character_id)
        if target is None:
            continue
        presence = (
            await session.execute(
                select(models.WorldPresence).where(models.WorldPresence.character_id == target.id)
            )
        ).scalar_one_or_none()
        online = bool(presence and presence.online and _aware(presence.last_seen_at) and _aware(presence.last_seen_at) >= cutoff)
        out.append({
            "contactId": row.id,
            "characterId": target.id,
            "name": target.name,
            "gender": target.gender,
            "ageGy": round(float(target.age_gy or 0), 1),
            "lifeState": target.life_state,
            "locationId": target.location_id,
            "locationName": loc_mod.location_label(target.location_id, "zh"),
            "online": online,
            "note": row.note,
            "canLetter": timeline.same_realm(char, target),
        })
    return out


async def add_contact(session: AsyncSession, char: models.Character, target_id: str) -> models.WorldContact:
    if target_id == char.id:
        raise ValueError("SELF")
    target = await session.get(models.Character, target_id)
    if target is None or target.is_npc or target.life_state not in ("alive", "dying"):
        raise ValueError("NO_TARGET")
    if not timeline.same_realm(char, target):
        raise ValueError("OTHER_REALM")
    if target.location_id != char.location_id:
        raise ValueError("REMOTE")
    exists = (
        await session.execute(
            select(models.WorldContact).where(
                models.WorldContact.character_id == char.id,
                models.WorldContact.target_character_id == target.id,
            )
        )
    ).scalar_one_or_none()
    if exists is not None:
        raise ValueError("ALREADY")
    row = models.WorldContact(
        id=new_id("wct"), character_id=char.id, target_character_id=target.id,
        note="同地相识",
    )
    session.add(row)
    await session.flush()
    return row


async def remove_contact(session: AsyncSession, char: models.Character, target_id: str) -> bool:
    row = (
        await session.execute(
            select(models.WorldContact).where(
                models.WorldContact.character_id == char.id,
                models.WorldContact.target_character_id == target_id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise ValueError("NO_CONTACT")
    await session.delete(row)
    await session.flush()
    return True
