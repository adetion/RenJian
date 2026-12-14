#!/usr/bin/env python3
"""合服/跨服数据合并预检（SQLite 演练版）。

只读打开两个库，比较主键冲突、唯一键冲突与关键标识冲突；不写任何数据。
生产 MySQL 需导出到临时 SQLite 或按同表结构跑，正式合并前必须另行演练。

用法：
    python3 scripts/merge_shards_dryrun.py a.db b.db [--json]
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path


KEY_CHECKS = {
    "players": ["name", "recovery_hash"],
    "player_account": ["phone", "email", "username"],
    "characters": ["name"],
    "zong": ["code"],
    "seasons": ["code", "index"],
    "identities": ["quad_hash"],
}


def tables(conn: sqlite3.Connection) -> list[str]:
    return [r[0] for r in conn.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]


def columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [r[1] for r in conn.execute("pragma table_info(%s)" % table)]


def primary_keys(conn: sqlite3.Connection, table: str) -> list[str]:
    rows = conn.execute("pragma table_info(%s)" % table).fetchall()
    return [r[1] for r in rows if r[5]]


def unique_indexes(conn: sqlite3.Connection, table: str) -> list[list[str]]:
    out = []
    for idx in conn.execute("pragma index_list(%s)" % table).fetchall():
        if not idx[2]:
            continue
        cols = [r[2] for r in conn.execute("pragma index_info(%s)" % idx[1]).fetchall()]
        if cols:
            out.append(cols)
    return out


def _open_readonly(path: str) -> sqlite3.Connection:
    """WAL 库用 mode=ro 可能打不开；回退普通连接（仍只执行 SELECT）。"""
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % Path(path).resolve(), uri=True)
        conn.execute("select 1 from sqlite_master limit 1")
        return conn
    except sqlite3.OperationalError:
        return sqlite3.connect(str(Path(path).resolve()))


def compare(db_a: str, db_b: str) -> dict:
    a = _open_readonly(db_a)
    b = _open_readonly(db_b)
    ta, tb = set(tables(a)), set(tables(b))
    report: dict = {"dbA": db_a, "dbB": db_b, "tablesOnlyA": sorted(ta - tb), "tablesOnlyB": sorted(tb - ta), "tables": {}}
    for table in sorted(ta & tb):
        pks = primary_keys(a, table)
        if not pks:
            continue
        cols = columns(a, table)
        common = [c for c in pks if c in columns(b, table)]
        if not common:
            continue
        item = {"rowsA": 0, "rowsB": 0, "pk": common, "pkCollisions": [], "uniqueCollisions": [], "keyCollisions": {}}
        try:
            item["rowsA"] = int(a.execute("select count(*) from %s" % table).fetchone()[0])
            item["rowsB"] = int(b.execute("select count(*) from %s" % table).fetchone()[0])
        except Exception:
            pass
        sql = "select %s from %s" % (",".join(common), table)
        sa = {tuple(r) for r in a.execute(sql)}
        sb = {tuple(r) for r in b.execute(sql)}
        both = sa & sb
        item["pkCollisions"] = [dict(zip(common, r)) for r in sorted(both)[:20]]
        # 唯一键（排除主键）
        for unique in unique_indexes(a, table):
            if not all(c in columns(b, table) for c in unique):
                continue
            if unique == common:
                continue
            q = "select %s from %s" % (",".join(unique), table)
            try:
                va = {tuple(r) for r in a.execute(q)}
                vb = {tuple(r) for r in b.execute(q)}
            except Exception:
                continue
            hit = va & vb
            if hit:
                item["uniqueCollisions"].append({"columns": unique, "count": len(hit), "sample": [dict(zip(unique, r)) for r in sorted(hit)[:10]]})
        for field in KEY_CHECKS.get(table, []):
            if field not in cols or field not in columns(b, table):
                continue
            try:
                qa = {r[0] for r in a.execute("select %s from %s where %s is not null" % (field, table, field))}
                qb = {r[0] for r in b.execute("select %s from %s where %s is not null" % (field, table, field))}
            except Exception:
                continue
            hit = qa & qb
            if hit:
                item["keyCollisions"][field] = {"count": len(hit), "sample": [str(x) for x in sorted(hit, key=str)[:10]]}
        report["tables"][table] = item
    a.close()
    b.close()
    report["summary"] = {
        "tablesCompared": len(report["tables"]),
        "tablesWithPkCollision": sum(1 for x in report["tables"].values() if x["pkCollisions"]),
        "tablesWithUniqueCollision": sum(1 for x in report["tables"].values() if x["uniqueCollisions"]),
        "tablesWithKeyCollision": sum(1 for x in report["tables"].values() if any(x["keyCollisions"].values())),
    }
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("db_a")
    ap.add_argument("db_b")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    for p in (args.db_a, args.db_b):
        if not Path(p).exists():
            print("missing db:", p, file=sys.stderr)
            return 2
    r = compare(args.db_a, args.db_b)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2, default=str))
    else:
        print("合服演练：{} vs {}".format(args.db_a, args.db_b))
        print("仅 A 有表：", r["tablesOnlyA"])
        print("仅 B 有表：", r["tablesOnlyB"])
        print("摘要：", r["summary"])
        for name, item in r["tables"].items():
            if item["pkCollisions"] or item["uniqueCollisions"] or any(item["keyCollisions"].values()):
                print("-", name, "pk冲突", len(item["pkCollisions"]), "唯一冲突", len(item["uniqueCollisions"]), "标识冲突", item["keyCollisions"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
