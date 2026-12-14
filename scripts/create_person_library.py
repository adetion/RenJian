#!/usr/bin/env python3
"""创建人物库四张表：source_catalog/person_record/stage_person_index/background_person。"""
from __future__ import annotations
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from jiazu_api import models
from jiazu_api.config import settings

TABLES = [
    models.SourceCatalog.__table__, models.PersonRecord.__table__,
    models.StagePersonIndex.__table__, models.BackgroundPerson.__table__,
]

async def main() -> None:
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync: models.Base.metadata.create_all(sync, tables=TABLES))
    await engine.dispose()
    print("person library tables ready")

if __name__ == "__main__":
    asyncio.run(main())
