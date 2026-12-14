#!/usr/bin/env python3
"""P0 20 窗口 dry-run：只读/事务回滚，不写 DB。"""
from __future__ import annotations

import asyncio
import json

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from jiazu_api import season as season_mod
from jiazu_api.config import settings


async def main() -> int:
    engine = create_async_engine(settings.database_url, future=True)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            season = await season_mod.active_or_none(session)
            if season is None:
                print(json.dumps({"error": "no active season", "note": "先创建/重置第一赛季"}, ensure_ascii=False, indent=2))
                return 0
            rows = await season_mod.ensure_windows(session, season)
            print(json.dumps({
                "season": season_mod.summary(season),
                "windows": [
                    {"index": int(w.window_index), "state": w.state,
                     "startGameYear": int(w.start_game_year), "endGameYear": int(w.end_game_year)}
                    for w in rows
                ],
                "mode": "transaction rolled back; no writes",
            }, ensure_ascii=False, indent=2))
            await session.rollback()
            return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
