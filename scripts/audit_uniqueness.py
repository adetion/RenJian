#!/usr/bin/env python3
"""P3.4 唯一性审计：身份/角色/人格是否有重复，以及人格覆盖缺口。

    DATABASE_URL=... python scripts/audit_uniqueness.py --backfill

--backfill 会为尚无人格的角色补建（NPC 懒创建兜底），使「每个角色都有人格」成立。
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


async def scalar(session, sql: str):  # type: ignore[no-untyped-def]
    from sqlalchemy import text

    return (await session.execute(text(sql))).scalar()


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill", action="store_true")
    ap.add_argument("--batch", type=int, default=1000)
    args = ap.parse_args()

    from jiazu_api import db, models
    from jiazu_api.persona import ensure_persona
    from sqlalchemy import select

    await db.configure_engine(os.environ["DATABASE_URL"], echo=False)
    factory = db.get_session_factory()
    problems = 0
    async with factory() as s:
        ident_total = await scalar(s, "SELECT count(*) FROM identities")
        char_total = await scalar(s, "SELECT count(*) FROM characters")
        persona_total = await scalar(s, "SELECT count(*) FROM personas")
        dup_quad = await scalar(
            s, "SELECT count(*) FROM (SELECT quad_hash FROM identities GROUP BY quad_hash HAVING count(*)>1) t"
        )
        dup_ident = await scalar(
            s, "SELECT count(*) FROM (SELECT identity_id FROM characters GROUP BY identity_id HAVING count(*)>1) t"
        )
        dup_fp = await scalar(
            s, "SELECT count(*) FROM (SELECT fingerprint FROM personas GROUP BY fingerprint HAVING count(*)>1) t"
        )
        missing = await scalar(
            s,
            "SELECT count(*) FROM characters c LEFT JOIN personas p ON p.character_id=c.id WHERE p.id IS NULL",
        )
        print("[audit] identities={} characters={} personas={}".format(ident_total, char_total, persona_total))
        print("[audit] duplicate quad={} duplicate identity->char={} duplicate persona fingerprint={}".format(
            dup_quad, dup_ident, dup_fp
        ))
        print("[audit] characters missing persona={}".format(missing))
        problems += int(dup_quad or 0) + int(dup_ident or 0) + int(dup_fp or 0)

    if args.backfill and missing:
        done = 0
        while True:
            async with factory() as s:
                rows = list(
                    (
                        await s.execute(
                            select(models.Character)
                            .outerjoin(models.Persona, models.Persona.character_id == models.Character.id)
                            .where(models.Persona.id.is_(None))
                            .limit(args.batch)
                        )
                    ).scalars().all()
                )
                if not rows:
                    break
                for char in rows:
                    identity = await s.get(models.Identity, char.identity_id)
                    await ensure_persona(s, char, identity)
                    done += 1
                await s.commit()
            print("[audit] backfilled {} personas ...".format(done), flush=True)
        print("[audit] backfill done, total new={}".format(done))

    await db.dispose_engine()
    print("[audit] {}".format("OK" if problems == 0 else "DUPLICATES FOUND"))
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
