"""One-shot ETL: copy current PostgreSQL data into an existing MySQL schema.

Usage on the production host, with the app stopped:

    PG_URL='postgresql+psycopg://...' \
    MY_URL='mysql+pymysql://...?charset=utf8mb4' \
    /opt/jiazu/venv/bin/python scripts/migrate_pg_to_mysql.py

PostgreSQL is not modified. MySQL must already have the schema created
(e.g. start the app once with DB_AUTO_CREATE=1, then set it back to 0).
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import create_engine, select, text

PG = os.environ["PG_URL"]
MY = os.environ["MY_URL"]
APP_PATH = os.environ.get("APP_PATH", "/opt/jiazu/app/apps/api")
sys.path.insert(0, APP_PATH)
from jiazu_api import models  # noqa: E402


def normalize(value: Any) -> Any:
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def main() -> None:
    pg = create_engine(PG, future=True)
    my = create_engine(MY, future=True, pool_pre_ping=False)
    tables = list(models.Base.metadata.sorted_tables)
    print("tables", len(tables), flush=True)
    with my.begin() as dst:
        dst.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for t in reversed(tables):
            dst.execute(text("DELETE FROM `%s`" % t.name))
        dst.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    total = 0
    with pg.connect() as src:
        for t in tables:
            rows = [dict(r._mapping) for r in src.execute(select(t))]
            rows = [{k: normalize(v) for k, v in row.items()} for row in rows]
            with my.begin() as dst:
                dst.execute(text("SET FOREIGN_KEY_CHECKS=0"))
                for i in range(0, len(rows), 400):
                    chunk = rows[i : i + 400]
                    if chunk:
                        dst.execute(t.insert().prefix_with("IGNORE"), chunk)
                dst.execute(text("SET FOREIGN_KEY_CHECKS=1"))
            total += len(rows)
            print("copied", t.name, len(rows), flush=True)
    print("total rows", total, flush=True)


if __name__ == "__main__":
    main()
