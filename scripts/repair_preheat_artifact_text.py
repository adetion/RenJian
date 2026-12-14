#!/usr/bin/env python3
"""把批量上古残页的套话正文替换为逐片生成、互不雷同的残页文本。幂等。"""
from __future__ import annotations
import json, os
import pymysql
from sqlalchemy.engine import make_url
from jiazu_api.preheat_data import STAGES
from jiazu_api.preheat_text import artifact_body


def url() -> str:
    raw = os.environ.get("DATABASE_URL", "")
    if not raw:
        for line in open(".env", encoding="utf-8"):
            if line.startswith("DATABASE_URL="):
                raw = line.split("=", 1)[1].strip(); break
    return raw.replace("mysql+aiomysql", "mysql+pymysql")


def main() -> None:
    u = make_url(url())
    conn = pymysql.connect(host=u.host, port=u.port or 3306, user=u.username, password=u.password, database=u.database, charset="utf8mb4")
    cur = conn.cursor()
    cur.execute(
        "SELECT a.id,a.title,a.stage_code,a.carrier,a.family_id,f.line_name,f.meta "
        "FROM epoch_artifact a LEFT JOIN epoch_family f ON f.id=a.family_id "
        "WHERE a.id LIKE 'EA-B-%' ORDER BY a.id"
    )
    rows = cur.fetchall()
    stage_label = {s[0]: s[1] + "·" + s[2] for s in STAGES}
    updates = []
    for aid, title, stage_code, carrier, family_id, family_name, family_meta in rows:
        i = int(aid.split("-")[-1]) - 1
        place = "旧土"
        if family_meta:
            try:
                meta = json.loads(family_meta) if isinstance(family_meta, str) else family_meta
                place = (meta or {}).get("home") or place
            except Exception:
                pass
        body = artifact_body(
            i, title=title, stage=stage_label.get(stage_code, stage_code),
            place=place, family=family_name or "旧族", carrier=carrier,
        )
        updates.append((body, aid))
    cur.executemany("UPDATE epoch_artifact SET body=%s WHERE id=%s", updates)
    conn.commit()
    print("updated", len(updates), "bulk artifacts")
    conn.close()


if __name__ == "__main__":
    main()
