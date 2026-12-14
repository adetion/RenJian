"""Repair historical UTF-8-as-cp1252 mojibake in item text columns.

Usage:
  MY_URL='mysql+pymysql://...' /opt/jiazu/venv/bin/python scripts/repair_mojibake_items.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.environ.get("APP_PATH", "/opt/jiazu/app/apps/api"))
from sqlalchemy import create_engine, text  # noqa: E402
from jiazu_api.textfix import repair_mojibake  # noqa: E402

URL = os.environ["MY_URL"]


def main() -> None:
    engine = create_engine(URL, future=True, pool_pre_ping=False)
    with engine.begin() as conn:
        rows = conn.execute(text("SELECT id,name_zh,name_en,provenance,story FROM items")).mappings().all()
        changed = 0
        for r in rows:
            name_zh = repair_mojibake(r["name_zh"])
            name_en = repair_mojibake(r["name_en"])
            prov = repair_mojibake(r["provenance"])
            story = repair_mojibake(r["story"])
            if (name_zh, name_en, prov, story) != (r["name_zh"], r["name_en"], r["provenance"], r["story"]):
                conn.execute(
                    text("UPDATE items SET name_zh=:nz,name_en=:ne,provenance=:p,story=:s WHERE id=:id"),
                    {"nz": name_zh, "ne": name_en, "p": prov, "s": story, "id": r["id"]},
                )
                changed += 1
    print("repaired", changed, "items")


if __name__ == "__main__":
    main()
