#!/usr/bin/env python3
"""P3.2 身份预生成：按时代批量生成 cohort 身份，避免开服/高峰时在请求路径现造。

    DB_AUTO_CREATE=0 DATABASE_URL=... python scripts/seed_identities.py --era pre_qin --count 50000

建议：按 30k 在线 × 1.2 预留身份；分批提交（默认 5000/批）避免长事务。
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/kernel"))
sys.path.insert(0, str(ROOT / "apps/api"))


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--era", default="pre_qin", choices=["pre_qin", "han_wei", "tang_song", "ming_qing", "modern"])
    ap.add_argument("--count", type=int, default=10000)
    ap.add_argument("--batch", type=int, default=5000)
    args = ap.parse_args()

    from jiazu_api import db
    from jiazu_api.idfactory import create_generated_identity

    await db.configure_engine(os.environ["DATABASE_URL"], echo=False)
    factory = db.get_session_factory()
    done = 0
    while done < args.count:
        n = min(args.batch, args.count - done)
        async with factory() as session:
            for i in range(n):
                # 极端唯一冲突会让整批失败；单条 catch 继续
                try:
                    await create_generated_identity(session, args.era, "seed-{}-{}".format(done, i))
                except Exception:
                    await session.rollback()
                    continue
            await session.commit()
        done += n
        print("[seed] {}/{} {} identities".format(done, args.count, args.era), flush=True)
    await db.dispose_engine()
    print("[seed] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
