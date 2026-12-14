#!/usr/bin/env python3
"""合服/跨服预检（静态）：检查模型 ID 策略与唯一键，输出合并风险清单。

不连接数据库；只检查 ORM 定义。真正合服前仍需双库数据比对。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "packages" / "kernel"))

from jiazu_api import models  # noqa: E402


def main() -> int:
    rows = []
    for table in models.Base.metadata.sorted_tables:
        pks = [c.name for c in table.primary_key.columns]
        unique = []
        for con in table.constraints:
            if con.__class__.__name__ == "UniqueConstraint":
                unique.append([c.name for c in con.columns])
        for idx in table.indexes:
            if idx.unique:
                unique.append([c.name for c in idx.columns])
        rows.append((table.name, pks, unique))
    print("合服预检：共 {} 表".format(len(rows)))
    risky = [(name, unique) for name, _, unique in rows if unique]
    for name, unique in risky:
        print(" - {} 唯一键：{}".format(name, "; ".join(",".join(u) for u in unique)))
    print("ID 策略：代码使用 new_id(prefix) 随机 ID，合服时冲突概率低；仍需检查 players 标识、characters 名、zong.code、seasons.index。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
