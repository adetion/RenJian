#!/usr/bin/env python3
"""导出开放世界 151 节点史学审校台账（CSV + Markdown），供外部编辑逐条批注。"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "api"))

from jiazu_api import openworld_map  # noqa: E402


def main() -> int:
    rows = openworld_map.review_ledger()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("history_review.csv")
    fields = ["moduleId", "regionId", "nameZh", "nameEn", "kind", "startYear", "endYear", "sourceNote", "noteZh", "noteEn", "reviewStatus", "reviewedAt", "caveat"]
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    md = out.with_suffix(".md")
    with md.open("w", encoding="utf-8") as f:
        f.write("# 《人间》史学审校台账\n\n")
        f.write("共 {} 条；有争议条目已在 caveat 中注明。\n\n".format(len(rows)))
        f.write("| 模块 | 节点 | 类型 | 史源 | 说明 | caveat |\n|---|---|---|---|---|---|\n")
        for r in rows:
            f.write("| {} | {} | {} | {} | {} | {} |\n".format(
                r["moduleId"], r["nameZh"], r["kind"], r["sourceNote"].replace("|", "\\|"),
                r["noteZh"].replace("|", "\\|"), (r["caveat"] or "").replace("|", "\\|")))
    print("wrote {} and {}".format(out, md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
