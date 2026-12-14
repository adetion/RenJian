#!/usr/bin/env python3
"""把 characters.name 的旧重复名改为唯一，并尝试加唯一索引。

生产历史数据在姓名唯一逻辑上线前已有重复；本脚本一次性清洗。
用法：
  DATABASE_URL=mysql+pymysql://... python3 scripts/dedupe_character_names.py
或读取 .env 的 DATABASE_URL。
"""

from __future__ import annotations

import os
import re
from typing import Dict, List

from sqlalchemy import create_engine, text

RANKS = ("伯", "仲", "叔", "季", "少", "幼")
ZI = ("子安", "子禾", "子敬", "子远", "子玉", "子期", "子文", "子产", "子羽", "子明")


def _url() -> str:
    url = os.environ.get("DATABASE_URL", "")
    if not url and os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            if line.startswith("DATABASE_URL="):
                url = line.split("=", 1)[1].strip()
                break
    if not url:
        raise SystemExit("DATABASE_URL 未设置")
    return url.replace("mysql+aiomysql", "mysql+pymysql")


def variants(base: str, home: str, seq: int) -> List[str]:
    out = []
    for rank in RANKS:
        out.append("{}{}".format(base, rank))
    for zi in ZI:
        out.append("{}（{}）".format(base, zi))
    if home:
        out.append("{}（{}）".format(base, home.split("·")[-1]))
    for i in range(2, 200):
        out.append("{}（{}{}）".format(base, ZI[i % len(ZI)], i))
    return out


def main() -> None:
    engine = create_engine(_url())
    with engine.begin() as conn:
        dup = conn.execute(text(
            "SELECT name, COUNT(*) n FROM characters GROUP BY name HAVING n > 1 ORDER BY n DESC"
        )).fetchall()
        print("duplicate name groups:", len(dup))
        used = {r[0] for r in conn.execute(text("SELECT name FROM characters")).fetchall()}
        renamed = 0
        for name, n in dup:
            rows = conn.execute(text(
                "SELECT c.id, i.home_town FROM characters c LEFT JOIN identities i ON i.id=c.identity_id "
                "WHERE c.name=:n ORDER BY c.created_at, c.id"
            ), {"n": name}).fetchall()
            for idx, (cid, home) in enumerate(rows[1:], start=1):
                new = None
                for cand in variants(name, str(home or ""), idx):
                    if cand not in used:
                        new = cand
                        break
                if new is None:
                    raise SystemExit("无法为 {} 生成唯一名".format(name))
                conn.execute(text("UPDATE characters SET name=:new WHERE id=:id"), {"new": new, "id": cid})
                used.add(new)
                renamed += 1
        print("renamed:", renamed)

        # 玩家账号名也唯一化
        pdup = conn.execute(text(
            "SELECT name, COUNT(*) n FROM players GROUP BY name HAVING n > 1 ORDER BY n DESC"
        )).fetchall()
        print("duplicate player groups:", len(pdup))
        pused = {r[0] for r in conn.execute(text("SELECT name FROM players")).fetchall()}
        pren = 0
        for name, n in pdup:
            rows = conn.execute(text("SELECT id FROM players WHERE name=:n ORDER BY created_at, id"), {"n": name}).fetchall()
            for i, (pid,) in enumerate(rows[1:], start=2):
                new = "{}·{}".format(name, i)
                while new in pused:
                    i += 1
                    new = "{}·{}".format(name, i)
                conn.execute(text("UPDATE players SET name=:new WHERE id=:id"), {"new": new, "id": pid})
                pused.add(new); pren += 1
        print("player renamed:", pren)
        try:
            pexists = conn.execute(text(
                "SELECT COUNT(*) FROM information_schema.statistics "
                "WHERE table_schema=DATABASE() AND table_name='players' AND index_name='uq_players_name'"
            )).scalar()
            if not pexists:
                conn.execute(text("ALTER TABLE players ADD UNIQUE INDEX uq_players_name (name)"))
                print("player unique index added")
        except Exception as exc:
            print("player unique index skipped:", exc)
        # 加唯一索引（若不存在）
        try:
            exists = conn.execute(text(
                "SELECT COUNT(*) FROM information_schema.statistics "
                "WHERE table_schema=DATABASE() AND table_name='characters' AND index_name='uq_characters_name'"
            )).scalar()
            if not exists:
                conn.execute(text("ALTER TABLE characters ADD UNIQUE INDEX uq_characters_name (name)"))
                print("unique index added")
            else:
                print("unique index already exists")
        except Exception as exc:
            print("unique index skipped:", exc)


if __name__ == "__main__":
    main()
