#!/usr/bin/env python3
"""P0 第一赛季重置：dry-run / apply / rollback。

用法（必须先备份）：
  python scripts/p0_season_reset.py --dry-run
  python scripts/p0_season_reset.py --apply --yes --backup-confirmed
  python scripts/p0_season_reset.py --rollback srl_xxx
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from jiazu_api import db, season_reset
from jiazu_api.config import settings


async def _main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", default=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--rollback", default="")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--backup-confirmed", action="store_true")
    args = parser.parse_args()

    engine = create_async_engine(settings.database_url, future=True)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            if args.rollback:
                print(json.dumps(await season_reset.rollback(session, args.rollback), ensure_ascii=False, indent=2))
                return 0
            if args.apply:
                if not (args.yes and args.backup_confirmed):
                    print("拒绝执行：--apply 必须同时提供 --yes 与 --backup-confirmed（已手工备份）。")
                    return 2
                print(json.dumps(await season_reset.apply_reset(session), ensure_ascii=False, indent=2))
                return 0
            print(json.dumps({"mode": "DRY-RUN ONLY（不写数据）", **await season_reset.plan(session)}, ensure_ascii=False, indent=2))
            return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_main()))
