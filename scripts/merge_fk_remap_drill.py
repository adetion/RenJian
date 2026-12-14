#!/usr/bin/env python3
"""合服 FK 重映射副本演练：复制 B → C，前缀主键并同步外键引用，再与 A 只读比对。

不修改 A/B，不写生产；用于验证「外键引用图重映射」是否可行。
用法：
    python3 scripts/merge_fk_remap_drill.py a.db b.db --out-c /tmp/shard_c.db
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("merge_dryrun", ROOT / "scripts" / "merge_shards_dryrun.py")
MOD = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MOD)

AUDIT = {"llm_calls", "analytics_events"}


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def tables(con: sqlite3.Connection) -> list:
    return [r[0] for r in con.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]


def columns(con: sqlite3.Connection, table: str) -> list:
    return [r[1] for r in con.execute("pragma table_info(%s)" % _q(table))]


BUSINESS_TEXT = {
    "players": ["name"],
    "characters": ["name"],
    "zong": ["code"],
    "seasons": ["code"],
    "identities": ["quad_hash"],
    "player_account": ["username", "email", "phone"],
}


def _suffix_business(con: sqlite3.Connection, suffix: str) -> list:
    changed = []
    for table, cols in BUSINESS_TEXT.items():
        try:
            have = set(columns(con, table))
        except Exception:
            continue
        for col in cols:
            if col not in have:
                continue
            try:
                con.execute(
                    "update %s set %s = %s || ? where %s is not null" % (_q(table), _q(col), _q(col), _q(col)),
                    (suffix,),
                )
                changed.append({"table": table, "column": col, "action": "suffix"})
            except Exception:
                pass
    if "seasons" in tables(con):
        try:
            con.execute("update seasons set \"index\" = \"index\" + 1000")
            changed.append({"table": "seasons", "column": "index", "action": "reindex"})
        except Exception:
            pass
    return changed


def apply(db_b: str, out_c: Path, suffix: str = "-B") -> dict:
    if out_c.exists():
        out_c.unlink()
    shutil.copy2(db_b, out_c)
    con = sqlite3.connect(str(out_c))
    con.execute("pragma foreign_keys=OFF")
    business = _suffix_business(con, suffix) if suffix else []
    prefix_tables = []
    id_maps = {}
    for t in tables(con):
        cols = columns(con, t)
        if t in AUDIT:
            con.execute("delete from %s" % _q(t))
            continue
        if "id" not in cols:
            continue
        old = [r[0] for r in con.execute("select id from %s" % _q(t))]
        mapping = {v: "b_" + str(v) for v in old if v is not None}
        id_maps[t] = mapping
        prefix_tables.append(t)
        con.executemany("update %s set id = ? where id = ?" % _q(t), [(new, old) for old, new in mapping.items()])
        for c in cols:
            if c in ("parent_id", "owner_id") and c in id_maps.get(t, {}):
                pass
    # FK 引用同步
    for t in tables(con):
        if t in AUDIT:
            continue
        fks = con.execute("pragma foreign_key_list(%s)" % _q(t)).fetchall()
        cols = columns(con, t)
        for fk in fks:
            parent, child_col, parent_col = fk[2], fk[3], fk[4]
            if parent_col != "id" or parent not in id_maps or child_col not in cols:
                continue
            mapping = id_maps[parent]
            if not mapping:
                continue
            rows = con.execute("select rowid, %s from %s where %s is not null" % (_q(child_col), _q(t), _q(child_col))).fetchall()
            for rowid, val in rows:
                if val in mapping:
                    con.execute("update %s set %s = ? where rowid = ?" % (_q(t), _q(child_col)), (mapping[val], rowid))
    # relations 在 SQLite 里没有声明 FK，手动映射
    if "relations" in id_maps and {"from_character_id", "to_character_id"} <= set(columns(con, "relations")):
        cmap = id_maps["characters"]
        for rowid, a, b in con.execute("select rowid, from_character_id, to_character_id from relations").fetchall():
            con.execute("update relations set from_character_id = ?, to_character_id = ? where rowid = ?", (cmap.get(a, a), cmap.get(b, b), rowid))
    # volumes seq 重编号
    if "volumes" in tables(con):
        con.execute("update volumes set seq = seq + 1000")
    con.commit()
    fk_before = 0
    fk_after = len(con.execute("pragma foreign_key_check").fetchall())
    con.close()
    return {"prefix_tables": len(prefix_tables), "audit_tables_cleared": sorted(AUDIT), "business_changes": business, "foreign_key_violations": fk_after, "copy": str(out_c)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("db_a")
    ap.add_argument("db_b")
    ap.add_argument("--out-c", default="/tmp/merge_fk_c.db")
    ap.add_argument("--suffix", default="-B", help="空字符串表示不自动改业务键")
    args = ap.parse_args()
    for p in (args.db_a, args.db_b):
        if not Path(p).exists():
            print("missing db:", p, file=sys.stderr)
            return 2
    before = MOD.compare(args.db_a, args.db_b)
    result = apply(args.db_b, Path(args.out_c), args.suffix)
    after = MOD.compare(args.db_a, args.out_c)
    out = {"before": before.get("summary"), **result, "after": after.get("summary")}
    out["remaining"] = {
        t: {
            "pk": len(v.get("pkCollisions") or []),
            "unique": len(v.get("uniqueCollisions") or []),
            "key": {k: vv.get("count") for k, vv in (v.get("keyCollisions") or {}).items() if vv},
        }
        for t, v in (after.get("tables") or {}).items()
        if v.get("pkCollisions") or v.get("uniqueCollisions") or any((v.get("keyCollisions") or {}).values())
    }
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
