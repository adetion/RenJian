#!/usr/bin/env python3
"""把现有身份种子永久写入人物库 A/B 记录与史源表；不生成无史源人物。"""
from __future__ import annotations
import asyncio
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from jiazu_api import models, stages
from jiazu_api.config import settings
from jiazu_api.seed import IDENTITY_SEEDS, full_name_of

PREFIX = {
    "western_zhou": "WZ", "spring_autumn": "CQ", "warring_states": "ZG", "qin": "Q",
    "western_han": "XH", "eastern_han": "DH", "three_kingdoms": "SG",
    "western_jin": "XJ", "eastern_jin": "DJ", "northern_southern": "NC",
    "sui": "S", "tang": "T", "five_dynasties": "WD", "northern_song": "BS",
    "southern_song": "NS", "liao_jin_xia": "LJ", "yuan": "Y", "ming": "M",
    "qing": "QING", "republic": "MG",
}


def stage_code(year: int) -> str:
    m = stages.module_for(int(year))
    p = PREFIX.get(m["moduleId"], "X")
    idx = int(m.get("stageIndex", -1))
    return "{}-{}".format(p, idx + 1 if idx >= 0 else 0)


async def main() -> None:
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync: models.Base.metadata.create_all(sync))
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        used_sources: dict[str, str] = {}
        created = 0
        for i, seed in enumerate(IDENTITY_SEEDS[:99], start=1):
            name = full_name_of(seed)
            birth = int(seed.get("birth_gy") or 0)
            code = stage_code(birth)
            pid = "P-{}-{:04d}".format(code, i)
            if await session.get(models.PersonRecord, pid) is not None:
                continue
            source_ref = str(seed.get("source_ref") or "身份种子表")
            sid = "S-SEED-{:03d}".format(i)
            if sid not in used_sources:
                session.add(models.SourceCatalog(source_id=sid, source_type="text", title=source_ref[:240], database_id="identity_seed", license_note="现有项目种子数据"))
                used_sources[sid] = source_ref
            tier = str(seed.get("tier") or "cohort")
            level = "A" if tier in ("crowned", "materialized") else "B"
            conf = 1.0 if level == "A" else 0.6
            session.add(models.PersonRecord(
                person_id=pid, name=name, alias=[], gender=str(seed.get("gender") or "unknown"),
                birth_year=birth, death_year=None, active_period="生年约 game_year {}".format(birth),
                native_place=str(seed.get("home_town") or ""), residence=[], social_status="宗室" if tier == "crowned" else "士",
                occupation=[], kinship={}, marriage=[], career=[], works=[], social_network=[], events=[],
                biography_text="{}。{}".format(source_ref, "现有项目身份种子；详细生平待补。"),
                source_level=level, source_refs=[{"sourceId": sid}], reconstruction_basis={} if level == "A" else {"basis": "现有身份种子，按同阶段样本待补", "confidence": conf},
                confidence_score=conf, stage_primary=code, stage_related=[code], version=1,
                revision_history=[{"version": 1, "at": datetime.now(timezone.utc).isoformat(), "note": "seed import"}],
            ))
            session.add(models.StagePersonIndex(stage_code=code, person_id=pid, relation_type="primary"))
            created += 1
        await session.commit()
        print("person library seeded:", created)
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
