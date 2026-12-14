"""功业刻辞与乡贤记述：只增不改、定性、无排名、无分数。

inscribe() 幂等（以 character_id+source_kind+source_id+code 去重），best-effort，
失败不阻断调用方；用于在各系统关键节点留下"被记住"的痕迹。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id


def _era_tag(gs: int) -> str:
    try:
        from jiazu_kernel.calendar import era_tag_of

        return str(era_tag_of(int(gs)))
    except Exception:
        return "pre_qin"


async def inscribe(
    session: AsyncSession,
    char: Optional[models.Character],
    *,
    code: str,
    title: str,
    text: str = "",
    scope: str = "personal",
    place_id: Optional[str] = None,
    source_kind: str = "",
    source_id: str = "",
    cost: str = "",
    witness: str = "",
    consequence_ref: Optional[str] = None,
    game_seconds: int = 0,
) -> Optional[models.HonorRecord]:
    if char is None:
        return None
    rec = models.HonorRecord(
        id=new_id("hr"),
        character_id=char.id,
        identity_id=char.identity_id,
        scope=scope,
        code=str(code or ""),
        title=str(title or "")[:48],
        text=str(text or ""),
        place_id=place_id or char.location_id,
        source_kind=str(source_kind or "")[:24],
        source_id=str(source_id or "")[:64],
        cost=str(cost or ""),
        witness=str(witness or "")[:80],
        consequence_ref=(str(consequence_ref)[:64] if consequence_ref else None),
        game_seconds=int(game_seconds or 0),
        era_tag=_era_tag(game_seconds),
    )
    try:
        async with session.begin_nested():
            session.add(rec)
            await session.flush()
        return rec
    except IntegrityError:
        return None
    except Exception:
        return None


def _payload(rec: models.HonorRecord) -> Dict[str, Any]:
    return {
        "honorId": rec.id,
        "scope": rec.scope,
        "code": rec.code,
        "title": rec.title,
        "text": rec.text,
        "cost": rec.cost,
        "witness": rec.witness,
        "placeId": rec.place_id,
        "gameSeconds": rec.game_seconds,
        "eraTag": rec.era_tag,
    }


async def list_for_char(session: AsyncSession, char: models.Character, limit: int = 40) -> List[Dict[str, Any]]:
    rows = list(
        (
            await session.execute(
                select(models.HonorRecord)
                .where(models.HonorRecord.character_id == char.id)
                .order_by(models.HonorRecord.game_seconds.asc(), models.HonorRecord.created_at.asc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return [_payload(r) for r in rows]


async def get(session: AsyncSession, honor_id: str) -> Optional[models.HonorRecord]:
    return await session.get(models.HonorRecord, honor_id)


async def list_locality_worthies(session: AsyncSession, place_id: str, limit: int = 60) -> List[Dict[str, Any]]:
    """本里/邑的乡贤记述：只列称号+记述，不排序、不计分。"""
    rows = list(
        (
            await session.execute(
                select(models.HonorRecord)
                .where(models.HonorRecord.place_id == place_id, models.HonorRecord.scope == "locality")
                .order_by(models.HonorRecord.created_at.asc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    out = []
    for r in rows:
        item = _payload(r)
        out.append(item)
    return out
