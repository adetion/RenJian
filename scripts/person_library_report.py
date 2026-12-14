#!/usr/bin/env python3
"""输出人物库全阶段 A/B/C 统计与达标报告。"""
from __future__ import annotations
import asyncio, json
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from jiazu_api import models
from jiazu_api.config import settings

async def main() -> None:
    engine = create_async_engine(settings.database_url)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        stages = [r[0] for r in (await session.execute(select(models.PersonRecord.stage_primary).distinct())).all()]
        stages += [r[0] for r in (await session.execute(select(models.BackgroundPerson.stage_code).distinct())).all()]
        report = []
        for stage in sorted(set(stages)):
            a = int((await session.execute(select(func.count()).select_from(models.PersonRecord).where(models.PersonRecord.stage_primary == stage, models.PersonRecord.source_level == "A"))).scalar_one() or 0)
            b = int((await session.execute(select(func.count()).select_from(models.PersonRecord).where(models.PersonRecord.stage_primary == stage, models.PersonRecord.source_level == "B"))).scalar_one() or 0)
            c = int((await session.execute(select(func.count()).select_from(models.BackgroundPerson).where(models.BackgroundPerson.stage_code == stage))).scalar_one() or 0)
            report.append({"stage": stage, "A": a, "B": b, "C": c, "AB": a + b, "qualified": a + b >= 3000})
        print(json.dumps({"target": 3000, "stages": report}, ensure_ascii=False, indent=2))
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
