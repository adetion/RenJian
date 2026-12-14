#!/usr/bin/env python3
"""把生产游戏数据重置到正式开服前状态。

保留：人物库四张表（空表结构）。
清空：其余全部业务表，随后由服务启动时的 ensure_seed_data 重新灌入
身份/卷/世界大事/剧本事件。

使用前必须备份；脚本不代替备份。
  python scripts/reset_to_launch.py --yes
"""
from __future__ import annotations
import argparse, os
from sqlalchemy import create_engine, text

KEEP = {"person_record", "stage_person_index", "source_catalog", "background_person",
        "epoch", "epoch_stage", "epoch_family", "epoch_person", "epoch_artifact", "epoch_event"}


def url() -> str:
    raw = os.environ.get("DATABASE_URL", "")
    if not raw and os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            if line.startswith("DATABASE_URL="):
                raw = line.split("=", 1)[1].strip()
                break
    return raw.replace("mysql+aiomysql", "mysql+pymysql")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yes", action="store_true", help="确认清空业务数据")
    args = ap.parse_args()
    if not args.yes:
        raise SystemExit("执行前请先备份；确认后加 --yes")
    engine = create_engine(url())
    with engine.connect() as conn:
        rows = conn.execute(text(
            "select table_name from information_schema.tables "
            "where table_schema=database() and table_type='BASE TABLE'"
        )).fetchall()
        tables = [r[0] for r in rows if r[0] not in KEEP]
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for t in tables:
            conn.execute(text("TRUNCATE TABLE `{}`".format(t)))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        conn.commit()
        print("truncated", len(tables), "tables; kept", sorted(KEEP))


if __name__ == "__main__":
    main()
