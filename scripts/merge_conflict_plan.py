#!/usr/bin/env python3
"""从合服预检报告生成「冲突处置计划」（只读，不写库）。

用法：
    python3 scripts/merge_conflict_plan.py a.db b.db --out /tmp/merge_plan.json

计划只给策略建议，不自动改数据；正式合并前必须人工审阅。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("merge_dryrun", ROOT / "scripts" / "merge_shards_dryrun.py")
MOD = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MOD)

AUDIT_TABLES = {"llm_calls", "analytics_events"}


def build_plan(report: dict) -> dict:
    actions = []
    for table, item in (report.get("tables") or {}).items():
        if item.get("pkCollisions"):
            actions.append({
                "table": table,
                "kind": "primary_key",
                "count": len(item["pkCollisions"]),
                "strategy": "drop_or_reassign_audit_rows" if table in AUDIT_TABLES else "regenerate_ids_with_shard_prefix",
                "sample": item["pkCollisions"][:5],
            })
        for uniq in item.get("uniqueCollisions") or []:
            actions.append({
                "table": table,
                "kind": "unique",
                "columns": uniq.get("columns"),
                "count": uniq.get("count"),
                "strategy": "suffix_or_remap_second_shard_value" if "seq" not in (uniq.get("columns") or []) else "reindex_sequence",
                "sample": uniq.get("sample", [])[:5],
            })
        for field, hit in (item.get("keyCollisions") or {}).items():
            if hit:
                actions.append({
                    "table": table,
                    "kind": "identity_key",
                    "field": field,
                    "count": hit.get("count"),
                    "strategy": "rename_second_shard_or_issue_rename_token",
                    "sample": hit.get("sample", [])[:5],
                })
    return {
        "summary": report.get("summary", {}),
        "actions": actions,
        "note": "只读计划；不自动修改任何库。",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("db_a")
    ap.add_argument("db_b")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    for p in (args.db_a, args.db_b):
        if not Path(p).exists():
            print("missing db:", p, file=sys.stderr)
            return 2
    report = MOD.compare(args.db_a, args.db_b)
    plan = build_plan(report)
    raw = json.dumps(plan, ensure_ascii=False, indent=2, default=str)
    if args.out:
        Path(args.out).write_text(raw, encoding="utf-8")
        print("plan written:", args.out)
    else:
        print(raw)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
