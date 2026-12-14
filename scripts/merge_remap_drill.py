#!/usr/bin/env python3
"""合服冲突「重映射副本」演练：复制 B → C，按计划改 C，再与 A 只读比对。

不修改 A/B，不写生产；只证明冲突处置策略能把预检冲突降下来。
用法：
    python3 scripts/merge_remap_drill.py a.db b.db --out-c /tmp/shard_c.db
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

PLAN_SPEC = importlib.util.spec_from_file_location("merge_plan", ROOT / "scripts" / "merge_conflict_plan.py")
PLAN_MOD = importlib.util.module_from_spec(PLAN_SPEC)
assert PLAN_SPEC and PLAN_SPEC.loader
PLAN_SPEC.loader.exec_module(PLAN_MOD)

AUDIT = {"llm_calls", "analytics_events"}


def _quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def apply_to_copy(db_b: str, out_c: Path, actions: list) -> dict:
    if out_c.exists():
        out_c.unlink()
    shutil.copy2(db_b, out_c)
    con = sqlite3.connect(str(out_c))
    changed = []
    for act in actions:
        table = act.get("table") or ""
        if not table:
            continue
        try:
            if act.get("kind") == "primary_key":
                if table in AUDIT or act.get("strategy") == "drop_or_reassign_audit_rows":
                    con.execute("delete from %s" % _quote(table))
                    changed.append({"table": table, "action": "delete_audit_rows"})
                else:
                    con.execute("update %s set %s = 'b_' || %s" % (_quote(table), _quote("id"), _quote("id")))
                    changed.append({"table": table, "action": "prefix_pk"})
            elif act.get("kind") == "unique":
                cols = act.get("columns") or []
                for col in cols:
                    if col == "seq":
                        con.execute("update %s set %s = %s + 1000" % (_quote(table), _quote(col), _quote(col)))
                        changed.append({"table": table, "column": col, "action": "reindex"})
                    else:
                        con.execute(
                            "update %s set %s = %s || '_b' where %s is not null" % (_quote(table), _quote(col), _quote(col), _quote(col))
                        )
                        changed.append({"table": table, "column": col, "action": "suffix_b"})
            elif act.get("kind") == "identity_key":
                col = act.get("field") or ""
                if col:
                    con.execute("update %s set %s = %s || '_b' where %s is not null" % (_quote(table), _quote(col), _quote(col), _quote(col)))
                    changed.append({"table": table, "column": col, "action": "rename_key"})
        except Exception as exc:
            changed.append({"table": table, "action": "failed", "error": str(exc)})
    con.commit()
    con.close()
    return {"changed": changed, "copy": str(out_c)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("db_a")
    ap.add_argument("db_b")
    ap.add_argument("--out-c", default="/tmp/merge_remap_c.db")
    args = ap.parse_args()
    for p in (args.db_a, args.db_b):
        if not Path(p).exists():
            print("missing db:", p, file=sys.stderr)
            return 2
    before = MOD.compare(args.db_a, args.db_b)
    plan = PLAN_MOD.build_plan(before)
    result = apply_to_copy(args.db_b, Path(args.out_c), plan.get("actions") or [])
    after = MOD.compare(args.db_a, args.out_c)
    out = {
        "before": before.get("summary"),
        "actions": len(plan.get("actions") or []),
        "changed": result["changed"],
        "after": after.get("summary"),
        "remaining": {
            t: {
                "pk": len(v.get("pkCollisions") or []),
                "unique": len(v.get("uniqueCollisions") or []),
                "key": {k: vv.get("count") for k, vv in (v.get("keyCollisions") or {}).items() if vv},
            }
            for t, v in (after.get("tables") or {}).items()
            if v.get("pkCollisions") or v.get("uniqueCollisions") or any((v.get("keyCollisions") or {}).values())
        },
    }
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
