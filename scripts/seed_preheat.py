#!/usr/bin/env python3
"""初始化上一纪元预热仿真数据；幂等。"""
from __future__ import annotations
import asyncio, os
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select
from jiazu_api import models
from jiazu_api.config import settings
from jiazu_api.preheat_data import seed_payload


async def main() -> None:
    ends = os.environ.get("PREHEAT_ENDS_AT") or settings.preheat_ends_at
    dt = datetime.fromisoformat(ends)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync: models.Base.metadata.create_all(sync))
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        if await session.get(models.Epoch, "era_prev_001") is not None:
            print("preheat already seeded")
            await engine.dispose(); return
        payload = seed_payload(dt.isoformat())
        e = payload["epoch"]
        session.add(models.Epoch(
            id=e["id"], name=e["name"], kind=e["kind"], status=e["status"],
            countdown_ends_at=dt, world_start_year=e["world_start_year"],
            world_end_year=e["world_end_year"], meta=e["meta"],
        ))
        for code, dynasty, stage, start, end, pressure, summary, deep in payload["stages"]:
            session.add(models.EpochStage(
                id="ES-" + code, epoch_id=e["id"], code=code, dynasty=dynasty,
                stage=stage, start_year=start, end_year=end, pressure=pressure,
                summary=summary, deep=deep, meta={},
            ))
        for fid, name, stage, meta in payload["families"]:
            session.add(models.EpochFamily(id=fid, epoch_id=e["id"], line_name=name, main_stage=stage, meta=meta))
        for pid, fid, name, birth, death, stage, role, bio in payload["persons"]:
            session.add(models.EpochPerson(
                id=pid, epoch_id=e["id"], family_id=fid, name=name, birth_year=birth,
                death_year=death, stage_code=stage, role=role, bio=bio, meta={},
            ))
        for aid, stage, fid, carrier, title, body, vis, residue, source in payload["artifacts"]:
            session.add(models.EpochArtifact(
                id=aid, epoch_id=e["id"], stage_code=stage, family_id=fid,
                carrier=carrier, title=title, body=body, visibility=vis,
                residue_candidate=residue, source=source, meta={},
            ))
        for eid, stage, year, season, title, body, kind in payload["events"]:
            session.add(models.EpochEvent(
                id=eid, epoch_id=e["id"], stage_code=stage, game_year=year,
                season=season, title=title, body=body, kind=kind, meta={},
            ))
        await session.commit()
        print("preheat seeded; ends", dt.isoformat())
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
