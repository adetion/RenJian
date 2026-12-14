#!/usr/bin/env python3
"""修复旧版「自动缘法轮回」留下的错位：现存角色与前世死者同户。

默认 dry-run，只统计；--apply 才改库。每户只处理「当前存活角色 + 同玩家已死角色同户」的情况：
删除该角色旧父母边，按身份原籍新建一户与父母，并把角色迁入新户。
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "packages" / "kernel"))

from sqlalchemy import select  # noqa: E402

from jiazu_api import db, models  # noqa: E402
from jiazu_api.config import settings  # noqa: E402


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    await db.configure_engine(settings.database_url)
    factory = db.get_session_factory()
    found = []
    repaired = 0
    async with factory() as session:
        rows = list((await session.execute(select(models.Character).where(models.Character.life_state == "alive"))).scalars().all())
        for char in rows:
            if not char.player_id or not char.household_id:
                continue
            bad = list((await session.execute(
                select(models.Character).where(
                    models.Character.player_id == char.player_id,
                    models.Character.household_id == char.household_id,
                    models.Character.id != char.id,
                    models.Character.life_state == "dead",
                )
            )).scalars().all())
            if not bad:
                continue
            found.append({"characterId": char.id, "playerId": char.player_id, "householdId": char.household_id, "deadSameHousehold": [b.id for b in bad]})
            if not args.apply:
                continue
            try:
                from jiazu_api import locations, family as family_service
                identity = await session.get(models.Identity, char.identity_id)
                if identity is None:
                    continue
                # 删除旧父母边，清空旧户关联
                old_edges = list((await session.execute(
                    select(models.LineageEdge).where(models.LineageEdge.child_identity_id == char.identity_id)
                )).scalars().all())
                for edge in old_edges:
                    await session.delete(edge)
                char.household_id = None
                char.family_id = None
                char.zong_id = None
                char.location_id = locations.birth_location_for_home(identity.home_town, char.location_id or "li_feng")
                await session.flush()
                await family_service.ensure_lineage(session, identity, char, fresh_household=True)
                await family_service.reconcile_lineage_ages(session, char)
                await session.commit()
                repaired += 1
            except Exception as exc:
                await session.rollback()
                print("failed", char.id, type(exc).__name__, str(exc)[:120], file=sys.stderr)
    print({"mode": "apply" if args.apply else "dry-run", "found": len(found), "repaired": repaired, "rows": found[:20]})
    await db.dispose_engine()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
