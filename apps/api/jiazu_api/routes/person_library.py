"""平台级人物库查询服务（A/B 真实人物；C 级严格隔离）。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models
from . import get_db

router = APIRouter(tags=["person-library"])
TARGET_PER_STAGE = 3000


def _summary(p: models.PersonRecord) -> Dict[str, Any]:
    return {
        "personId": p.person_id,
        "name": p.name,
        "gender": p.gender,
        "activePeriod": p.active_period,
        "socialStatus": p.social_status,
        "nativePlace": p.native_place,
        "stagePrimary": p.stage_primary,
        "sourceLevel": p.source_level,
        "confidenceScore": float(p.confidence_score or 0.0),
    }


def _full(p: models.PersonRecord) -> Dict[str, Any]:
    return {
        "personId": p.person_id, "name": p.name, "alias": p.alias or [],
        "gender": p.gender, "birthYear": p.birth_year, "deathYear": p.death_year,
        "activePeriod": p.active_period, "nativePlace": p.native_place,
        "residence": p.residence or [], "socialStatus": p.social_status,
        "occupation": p.occupation or [], "kinship": p.kinship or {},
        "marriage": p.marriage or [], "career": p.career or [],
        "works": p.works or [], "socialNetwork": p.social_network or [],
        "events": p.events or [], "biographyText": p.biography_text,
        "sourceLevel": p.source_level, "sourceRefs": p.source_refs or [],
        "reconstructionBasis": p.reconstruction_basis or {},
        "confidenceScore": float(p.confidence_score or 0.0),
        "stagePrimary": p.stage_primary, "stageRelated": p.stage_related or [],
        "version": int(p.version or 1), "revisionHistory": p.revision_history or [],
        "createdAt": p.created_at.isoformat() if p.created_at else None,
        "updatedAt": p.updated_at.isoformat() if p.updated_at else None,
        "aiProfile": (p.meta or {}).get("ai_profile") if isinstance(p.meta, dict) else None,
    }


@router.get("/api/person/stage/{stage_code}")
async def list_stage_people(
    stage_code: str,
    level: str = Query(default="A,B"),
    limit: int = Query(default=3000, ge=1, le=3000),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db),
) -> dict:
    levels = [x.strip().upper() for x in level.split(",") if x.strip() in ("A", "B")]
    if not levels:
        levels = ["A", "B"]
    stmt = (
        select(models.PersonRecord)
        .where(models.PersonRecord.stage_primary == stage_code)
        .where(models.PersonRecord.source_level.in_(levels))
        .order_by(models.PersonRecord.person_id)
        .limit(limit).offset(offset)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return {"stageCode": stage_code, "levels": levels, "count": len(rows), "persons": [_summary(p) for p in rows]}


@router.get("/api/person/search")
async def search_people(
    name: Optional[str] = None,
    native_place: Optional[str] = None,
    status: Optional[str] = None,
    stage: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_db),
) -> dict:
    stmt = select(models.PersonRecord).where(models.PersonRecord.source_level.in_(("A", "B")))
    if name:
        stmt = stmt.where(models.PersonRecord.name.like("%{}%".format(name)))
    if native_place:
        stmt = stmt.where(models.PersonRecord.native_place.like("%{}%".format(native_place)))
    if status:
        stmt = stmt.where(models.PersonRecord.social_status == status)
    if stage:
        stmt = stmt.where(or_(models.PersonRecord.stage_primary == stage, models.PersonRecord.stage_related.contains(stage)))
    rows = list((await session.execute(stmt.order_by(models.PersonRecord.person_id).limit(limit))).scalars().all())
    return {"count": len(rows), "persons": [_summary(p) for p in rows]}


@router.get("/api/person/{person_id}/kinship")
async def kinship(person_id: str, depth: int = Query(default=2, ge=1, le=4),
                  session: AsyncSession = Depends(get_db)) -> dict:
    root = await session.get(models.PersonRecord, person_id)
    if root is None or root.source_level not in ("A", "B"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="没有这个真实人物")
    seen: Dict[str, Any] = {}

    async def walk(pid: str, d: int) -> None:
        if d < 0 or pid in seen:
            return
        row = await session.get(models.PersonRecord, pid)
        if row is None or row.source_level not in ("A", "B"):
            return
        seen[pid] = _summary(row)
        if d == 0:
            return
        raw = row.kinship or {}
        related: List[str] = []
        if isinstance(raw, dict):
            for value in raw.values():
                if isinstance(value, str):
                    related.append(value)
                elif isinstance(value, list):
                    related.extend(x for x in value if isinstance(x, str))
        for rid in related:
            await walk(rid, d - 1)

    await walk(person_id, max(0, depth))
    return {"personId": person_id, "depth": depth, "nodes": list(seen.values())}


@router.get("/api/person/{person_id}")
async def get_person(person_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    row = await session.get(models.PersonRecord, person_id)
    if row is None or row.source_level not in ("A", "B"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="没有这个真实人物")
    return _full(row)


@router.get("/api/stage/{stage_code}/stats")
async def stage_stats(stage_code: str, session: AsyncSession = Depends(get_db)) -> dict:
    counts = dict(
        (level, int(n))
        for level, n in (
            await session.execute(
                select(models.PersonRecord.source_level, func.count())
                .where(models.PersonRecord.stage_primary == stage_code)
                .group_by(models.PersonRecord.source_level)
            )
        ).all()
    )
    c_count = int(
        (await session.execute(
            select(func.count()).select_from(models.BackgroundPerson).where(models.BackgroundPerson.stage_code == stage_code)
        )).scalar_one() or 0
    )
    a, b = int(counts.get("A", 0)), int(counts.get("B", 0))
    conf = list(
        (await session.execute(
            select(models.PersonRecord.confidence_score).where(models.PersonRecord.stage_primary == stage_code)
        )).scalars().all()
    )
    with_source = int(
        (await session.execute(
            select(func.count()).select_from(models.PersonRecord)
            .where(models.PersonRecord.stage_primary == stage_code)
            .where(models.PersonRecord.source_refs.is_not(None))
        )).scalar_one() or 0
    )
    return {
        "stageCode": stage_code, "aCount": a, "bCount": b, "cCount": c_count,
        "totalAB": a + b, "target": TARGET_PER_STAGE,
        "qualified": (stage_code != "X-0") and (a + b >= TARGET_PER_STAGE),
        "pendingClassification": stage_code == "X-0",
        "confidenceAvg": round(sum(float(x or 0) for x in conf) / len(conf), 4) if conf else 0.0,
        "sourceCoverage": round(with_source / max(1, a + b), 4),
    }
