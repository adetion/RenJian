#!/usr/bin/env python3
"""生成开放世界地图的史源复核表，供人工逐条终审。

只做结构/引文齐备检查，不替代史学判断；输出 Markdown 到 stdout。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "api"))

from jiazu_api import openworld_map  # noqa: E402


def main() -> int:
    rows = sorted(openworld_map.REGIONS.values(), key=lambda n: (n["moduleId"], n["regionId"]))
    print("# 《人间》开放世界地图史源复核表\n")
    print("| 朝代模块 | 节点 | 类型 | 史源 | 说明 |")
    print("|---|---|---|---|---|")
    for r in rows:
        print("| {} | {} | {} | {} | {} |".format(
            r["moduleId"], r["nameZh"], r["kind"],
            str(r["sourceNote"]).replace("|", "\\|"),
            str(r["noteZh"]).replace("|", "\\|"),
        ))
    print("\n## 汇总\n")
    print("- 模块：{}".format(len(openworld_map.BY_MODULE)))
    print("- 节点：{}".format(len(openworld_map.REGIONS)))
    print("- 邻接错误：{}".format(len(openworld_map.validate())))
    audit = openworld_map.audit()
    print("- 结构审计：ok={} errors={} warnings={}".format(audit["ok"], len(audit["errors"]), len(audit["warnings"])))
    return 0 if audit["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
