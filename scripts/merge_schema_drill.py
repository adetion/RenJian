#!/usr/bin/env python3
"""合服 schema 级演练：用 ORM 建两个临时 SQLite 库，种子冲突数据，跑只读比对。

用途：在没有第二套生产库时，验证合服预检流程与 ORM 表结构；不碰生产。
"""
from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "packages" / "kernel"))

from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from jiazu_api import models  # noqa: E402


async def build(path: Path, seed: dict) -> None:
    if path.exists():
        path.unlink()
    engine = create_async_engine("sqlite+aiosqlite:///" + str(path))
    async with engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)
    from sqlalchemy.ext.asyncio import async_sessionmaker
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        for pid, name in seed["players"].items():
            session.add(models.Player(id=pid, name=name, device="web", locale="zh"))
        await session.commit()
    await engine.dispose()


async def main() -> int:
    a = Path("/tmp/renjian_merge_schema_a.db")
    b = Path("/tmp/renjian_merge_schema_b.db")
    await build(a, {"players": {"p_same": "同名甲", "p_a": "甲独有"}})
    await build(b, {"players": {"p_same": "同名甲", "p_b": "乙独有"}})
    print("built:", a, b)
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "merge_shards_dryrun.py"), str(a), str(b)], text=True, capture_output=True)
    print(proc.stdout.strip())
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
