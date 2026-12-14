"""只读「身世/功业」汇总：把已落库却未展示的进度数据曝光，供前端药丸卡。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, standing as standing_mod
from . import get_db, require_character

router = APIRouter(tags=["legacy"])


@router.get("/v1/legacy")
async def legacy(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    attrs = dict(char.attributes or {})
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    family = await session.get(models.Family, char.family_id) if char.family_id else None
    skills = attrs.get("skills") or {}
    honors = list(
        (await session.execute(select(models.HonorRecord.id).where(models.HonorRecord.character_id == char.id))).scalars().all()
    )
    pending = list(
        (
            await session.execute(
                select(models.LifeConsequence)
                .where(models.LifeConsequence.character_id == char.id, models.LifeConsequence.status == "pending")
                .limit(8)
            )
        )
        .scalars()
        .all()
    )
    marks = list(
        (
            await session.execute(
                select(models.LifeMark)
                .where(models.LifeMark.character_id == char.id)
                .order_by(models.LifeMark.game_seconds.desc())
                .limit(8)
            )
        )
        .scalars()
        .all()
    )
    standing = {}
    try:
        standing = await standing_mod.standing_of(session, char)
    except Exception:
        standing = {}
    return {
        "standing": standing,
        "titles": list(attrs.get("titles") or []),
        "skills": {str(k): round(float(v), 1) for k, v in skills.items()} if isinstance(skills, dict) else {},
        "familyTrust": attrs.get("family_trust"),
        "zongRank": getattr(zong, "zong_rank", None),
        "branchRank": getattr(family, "branch_rank", None),
        "zongName": getattr(zong, "name_zh", None),
        "familyName": getattr(family, "name_zh", None),
        "honorCount": len(honors),
        "pending": [{"summary": p.summary_zh, "domain": p.domain} for p in pending],
        "marks": [{"title": m.title, "text": m.text} for m in marks],
    }
