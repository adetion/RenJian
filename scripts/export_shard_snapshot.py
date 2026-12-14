#!/usr/bin/env python3
"""把一个库导出为 SQLite 快照，供 merge_shards_dryrun.py 做合服/跨服预检。

只读源库，不写源库。生产 MySQL 需要本机可连；建议只在 staging/只读副本执行。

用法：
    DATABASE_URL='mysql+aiomysql://...' python3 scripts/export_shard_snapshot.py --out /tmp/shard_a.db
    python3 scripts/export_shard_snapshot.py --source sqlite:////tmp/app.db --out /tmp/shard_a.db
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "packages" / "kernel"))

from sqlalchemy import create_engine, insert, select  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from jiazu_api import models  # noqa: E402


def _sync_url(raw: str) -> str:
    u = make_url(raw)
    if u.drivername.startswith("mysql+aiomysql"):
        return u.set(drivername="mysql+pymysql").render_as_string(hide_password=False)
    if u.drivername.startswith("postgresql+psycopg"):
        return raw
    return raw


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=os.environ.get("DATABASE_URL", ""))
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="每表最多导出多少行；0=全部")
    args = ap.parse_args()
    if not args.source:
        print("缺少 --source 或 DATABASE_URL", file=sys.stderr)
        return 2
    out = Path(args.out)
    if out.exists():
        out.unlink()
    src = create_engine(_sync_url(args.source), pool_pre_ping=True)
    dst = create_engine("sqlite:///" + str(out))
    models.Base.metadata.create_all(dst)
    total = 0
    with src.connect() as s, dst.begin() as d:
        for table in models.Base.metadata.sorted_tables:
            try:
                stmt = select(table)
                if args.limit:
                    stmt = stmt.limit(int(args.limit))
                rows = [dict(r) for r in s.execute(stmt).mappings().all()]
                if not rows:
                    continue
                d.execute(insert(table), rows)
                total += len(rows)
                print("{}: {}".format(table.name, len(rows)))
            except Exception as exc:
                print("[WARN] {} 跳过：{}".format(table.name, exc), file=sys.stderr)
    src.dispose()
    dst.dispose()
    print("snapshot:", out, "rows:", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
