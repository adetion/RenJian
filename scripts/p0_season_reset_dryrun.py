#!/usr/bin/env python3
"""第一赛季重置 dry-run（只读，不写数据库）。

用法：
  .venv/bin/python scripts/p0_season_reset_dryrun.py
  # 必须用目标环境设置 DATABASE_URL；生产只通过 SSH 只读执行
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from jiazu_api import models
from jiazu_api.config import settings


async def audit(session: AsyncSession) -> dict[str, Any]:
    seasons = list((await session.execute(select(models.Season).order_by(models.Season.index))).scalars().all())
    chars = int((await session.execute(select(func.count()).select_from(models.Character))).scalar_one() or 0)
    bound = int(
        (
            await session.execute(
                select(func.count()).select_from(models.Character).where(models.Character.season_id.is_not(None))
            )
        ).scalar_one()
        or 0
    )
    archives = int((await session.execute(select(func.count()).select_from(models.LifeArchive))).scalar_one() or 0)
    world = await session.get(models.WorldState, "world")
    return {
        "database": settings.database_url.split("@")[-1] if "@" in settings.database_url else settings.database_url,
        "head": os.popen("git log -1 --oneline").read().strip(),
        "seasons": [
            {
                "index": int(s.index), "code": s.code, "state": s.state,
                "startGameYear": int(s.start_game_year), "endGameYear": int(s.end_game_year),
                "oneLife": bool((s.config or {}).get("one_life", settings.season_one_life)),
            }
            for s in seasons
        ],
        "characters": chars,
        "charactersWithSeasonId": bound,
        "lifeArchives": archives,
        "world": {"baseGameSeconds": int(world.base_game_seconds), "generation": int(world.clock_generation or 1)} if world else None,
        "target": {
            "startGameYear": 0,
            "endGameYear": int(settings.season_game_years),
            "windowCount": int(settings.season_window_count),
            "lengthDays": int(settings.season_length_days),
            "seasonOneLife": bool(settings.season_one_life),
        },
        "plan": [
            "1) 备份当前数据库（必须可恢复）",
            "2) 旧纪元 state=ended；旧角色/档案/个人卷写入 season_id=旧纪元或 0 归档标识",
            "3) 创建新 Season(index=max+1, start=0, end=3000, one_life=false, windowCount=20)",
            "4) WorldState baseGameSeconds=0；只由真实时间/管理员推进",
            "5) dry-run 校验通过后，再执行一次重启演练",
        ],
        "mode": "DRY-RUN ONLY — 不写任何数据",
    }


async def main() -> None:
    url = settings.database_url
    engine = create_async_engine(url, future=True)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            try:
                print(json.dumps(await audit(session), ensure_ascii=False, indent=2))
            except Exception as exc:  # noqa: BLE001
                print(json.dumps({
                    "mode": "DRY-RUN ONLY — 不写任何数据",
                    "error": type(exc).__name__ + ": " + str(exc)[:300],
                    "hint": "目标库需已执行 migrations/001_init.sql；本地默认 dev.db 未初始化时属预期。",
                }, ensure_ascii=False, indent=2))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
