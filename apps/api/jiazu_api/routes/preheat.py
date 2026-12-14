"""正式首发预热：上一纪元末年、倒计时与永久仿真数据。"""

from __future__ import annotations

import hashlib
import random
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from .. import models
from . import get_db

router = APIRouter(tags=["preheat"])
EPOCH_ID = "era_prev_001"


def _aware(dt):
    return dt if dt is None or dt.tzinfo else dt.replace(tzinfo=timezone.utc)


@router.get("/v1/preheat")
async def preheat(limit: int = Query(default=100, ge=1, le=200), visitor_id: str = Query(default="", max_length=96), session: AsyncSession = Depends(get_db)) -> dict:
    epoch = await session.get(models.Epoch, EPOCH_ID)
    if epoch is None:
        return {"available": False, "epoch": None, "countdownSeconds": 0}
    ends = _aware(epoch.countdown_ends_at)
    now = datetime.now(timezone.utc)
    seconds = max(0, int((ends - now).total_seconds())) if ends else 0
    launched = seconds <= 0 or epoch.status in ("launched", "ended")
    stages = list((await session.execute(select(models.EpochStage).where(models.EpochStage.epoch_id == EPOCH_ID).order_by(models.EpochStage.start_year))).scalars().all())
    families = list((await session.execute(select(models.EpochFamily).where(models.EpochFamily.epoch_id == EPOCH_ID))).scalars().all())
    all_artifacts = list((await session.execute(select(models.EpochArtifact).where(models.EpochArtifact.epoch_id == EPOCH_ID).where(models.EpochArtifact.visibility == "public").order_by(models.EpochArtifact.id))).scalars().all())
    # 每位玩家看到的上古记忆顺序与“属于你的残片”不同；以 visitor_id 做稳定洗牌。
    seed = int(hashlib.sha256((visitor_id or "anonymous").encode("utf-8")).hexdigest()[:16], 16)
    rng = random.Random(seed)
    artifacts = list(all_artifacts)
    rng.shuffle(artifacts)
    artifacts = artifacts[:limit]
    stages = list(stages)
    rng.shuffle(stages)
    family_list = list(families)
    rng.shuffle(family_list)
    families = family_list
    events = list((await session.execute(select(models.EpochEvent).where(models.EpochEvent.epoch_id == EPOCH_ID).order_by(models.EpochEvent.game_year).limit(limit))).scalars().all())
    rng.shuffle(events)
    layout = rng.choice(["chronicle", "lineage", "relic", "oracle"])
    personal_family = family_list[0] if family_list else None
    personal_artifact = rng.choice(artifacts) if artifacts else None
    personal_event = rng.choice(events) if events else None
    personal = None
    if personal_family is not None and personal_artifact is not None:
        seals = ["烬", "渡", "初", "隐", "望", "末"]
        epithets = ["拾烬者", "守渡人", "记名者", "观星者", "补简人", "听水者"]
        memory_variants = [
            "灰烬退去时，你想起{}；手里只剩《{}》。",
            "水痕漫过旧名，{}先浮上来；你拾起《{}》。",
            "你在一段没有声音的刻痕里认出{}；旁边是《{}》。",
            "众人散去后，{}的记号还亮着；你带走《{}》。",
        ]
        family_name = personal_family.line_name
        artifact_title = personal_artifact.title
        fragments = [
            {"kind": "family", "label": "族", "title": family_name},
            {"kind": "artifact", "label": "物", "title": artifact_title},
        ]
        if personal_event is not None:
            fragments.append({"kind": "event", "label": "事", "title": personal_event.title})
        personal = {
            "familyId": personal_family.id,
            "familyName": family_name,
            "artifactId": personal_artifact.id,
            "artifactTitle": artifact_title,
            "eventId": personal_event.id if personal_event else None,
            "eventTitle": personal_event.title if personal_event else "",
            "seal": rng.choice(seals),
            "epithet": rng.choice(epithets),
            "fragments": fragments,
            "memory": rng.choice(memory_variants).format(family_name, artifact_title),
        }
    art_total = (await session.execute(
        select(func.count()).select_from(models.EpochArtifact)
        .where(models.EpochArtifact.epoch_id == EPOCH_ID)
        .where(models.EpochArtifact.visibility == "public")
    )).scalar_one()
    broadcast_rows = list((await session.execute(select(models.EpochEvent).where(models.EpochEvent.epoch_id == EPOCH_ID).where(models.EpochEvent.kind == "launch").order_by(models.EpochEvent.id))).scalars().all())
    residue_count = (await session.execute(select(func.count()).select_from(models.EpochArtifact).where(models.EpochArtifact.epoch_id == EPOCH_ID).where(models.EpochArtifact.residue_candidate.is_(True)))).scalar_one()
    return {
        "available": not launched,
        "phase": "launched" if launched else "preheat",
        "epoch": {
            "id": epoch.id, "name": epoch.name, "kind": epoch.kind,
            "status": "ended" if seconds <= 0 else epoch.status,
            "countdownEndsAt": ends.isoformat() if ends else None,
            "worldStartYear": epoch.world_start_year, "worldEndYear": epoch.world_end_year,
            "meta": epoch.meta or {},
        },
        "countdownSeconds": seconds,
        "visitorSeed": seed,
        "layout": layout,
        "personal": personal,
        "counts": {"stages": len(stages), "families": len(families), "artifacts": int(art_total), "events": len(events), "residue": int(residue_count)},
        "broadcast": [
            {"id": b.id, "title": b.title, "body": b.body, "kind": b.kind}
            for b in broadcast_rows
        ],
        "stages": [
            {"code": s.code, "dynasty": s.dynasty, "stage": s.stage,
             "startYear": s.start_year, "endYear": s.end_year,
             "pressure": s.pressure, "summary": s.summary, "deep": s.deep}
            for s in stages
        ],
        "families": [
            {"id": f.id, "name": f.line_name, "mainStage": f.main_stage, "meta": f.meta or {}}
            for f in families
        ],
        "artifacts": [
            {"id": a.id, "stage": a.stage_code, "familyId": a.family_id,
             "carrier": a.carrier, "title": a.title, "body": a.body,
             "residueCandidate": a.residue_candidate, "source": a.source}
            for a in artifacts
        ],
        "events": [
            {"id": e.id, "stage": e.stage_code, "year": e.game_year,
             "season": e.season, "title": e.title, "body": e.body, "kind": e.kind}
            for e in events
        ],
    }


@router.get("/v1/preheat/family-tree")
async def family_tree(session: AsyncSession = Depends(get_db)) -> dict:
    """上古家族树示意：按家族线返回有限成员，前端生成可滚动长图。"""
    epoch = await session.get(models.Epoch, EPOCH_ID)
    if epoch is None:
        return {"available": False, "families": []}
    families = list((await session.execute(select(models.EpochFamily).where(models.EpochFamily.epoch_id == EPOCH_ID).order_by(models.EpochFamily.id))).scalars().all())
    stages = {s.code: s for s in (await session.execute(select(models.EpochStage).where(models.EpochStage.epoch_id == EPOCH_ID))).scalars().all()}
    persons = list((await session.execute(select(models.EpochPerson).where(models.EpochPerson.epoch_id == EPOCH_ID).order_by(models.EpochPerson.birth_year, models.EpochPerson.id))).scalars().all())
    by_family: dict[str, list] = {f.id: [] for f in families}
    for p in persons:
        if p.family_id in by_family and len(by_family[p.family_id]) < 14:
            by_family[p.family_id].append({
                "id": p.id, "name": p.name, "birthYear": p.birth_year,
                "deathYear": p.death_year, "role": p.role,
                "stage": (stages.get(p.stage_code).stage if p.stage_code in stages else "待考"),
            })
    return {
        "available": True, "epoch": epoch.name,
        "families": [
            {"id": f.id, "name": f.line_name, "home": (f.meta or {}).get("home", ""),
             "members": by_family[f.id]}
            for f in families
        ],
    }
