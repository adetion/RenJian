#!/usr/bin/env python3
"""PG18 DDL 静态校验（无需真实数据库）。

做三件事：
1. 用 sqlglot 以 PostgreSQL 方言解析 `apps/api/migrations/001_init.sql`（语法错误即失败）；
2. 抽取 CREATE TABLE 的表名与列名，与 SQLAlchemy models 元数据比对（缺表/缺列/多列）；
3. 处理 ALTER TABLE ... ADD COLUMN 后重新比对。

用法：
    .venv/bin/python scripts/check_pg_ddl.py
退出码：0 = 一致；非 0 = 有不一致/解析错误（CI 可阻断）。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, Set

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages" / "kernel"))
sys.path.insert(0, str(ROOT / "apps" / "api"))

SQL_PATH = ROOT / "apps" / "api" / "migrations" / "001_init.sql"


def _parse_sql(sql_text: str):
    import sqlglot
    from sqlglot import exp

    statements = sqlglot.parse(sql_text, read="postgres")
    tables: Dict[str, Set[str]] = {}
    errors = []
    for stmt in statements:
        if isinstance(stmt, exp.Create) and str(stmt.args.get("kind", "")).upper() == "TABLE":
            schema = stmt.this
            if isinstance(schema, exp.Schema):
                name = schema.this.name
                cols = set()
                for item in schema.expressions:
                    if isinstance(item, exp.ColumnDef):
                        cols.add(item.this.name)
                tables[name] = cols
        elif isinstance(stmt, exp.Alter) and isinstance(stmt.this, exp.Table):
            # ALTER TABLE ... ADD COLUMN ...
            name = stmt.this.name
            for action in stmt.args.get("actions") or []:
                if isinstance(action, exp.ColumnDef):
                    tables.setdefault(name, set()).add(action.this.name)
    return tables, errors


def _model_tables():
    import jiazu_api.models as models  # noqa: F401

    out: Dict[str, Set[str]] = {}
    for table in models.Base.metadata.sorted_tables:
        out[table.name] = {c.name for c in table.columns}
    return out


def main() -> int:
    try:
        import sqlglot  # noqa: F401
    except ImportError:
        print("[skip] sqlglot 未安装：pip install sqlglot（仅做语法校验需要）")
        return 0

    sql_text = SQL_PATH.read_text(encoding="utf-8")
    try:
        sql_tables, errors = _parse_sql(sql_text)
    except Exception as exc:  # noqa: BLE001
        print("[FAIL] PostgreSQL 方言解析失败：", exc)
        return 2

    models = _model_tables()
    problems = []

    for name in sorted(models):
        if name not in sql_tables:
            problems.append("SQL 缺表：{}".format(name))
            continue
        miss = models[name] - sql_tables[name]
        extra = sql_tables[name] - models[name]
        if miss:
            problems.append("表 {} 缺列：{}".format(name, ", ".join(sorted(miss))))
        if extra:
            problems.append("表 {} 多出列（SQL 有、models 无）：{}".format(name, ", ".join(sorted(extra))))

    for name in sorted(sql_tables):
        if name not in models:
            problems.append("SQL 多出表：{}".format(name))

    print("SQL 表数：{}；models 表数：{}".format(len(sql_tables), len(models)))
    if problems:
        print("\n[FAIL] 发现 {} 处不一致：".format(len(problems)))
        for p in problems:
            print("  -", p)
        return 1
    print("[OK] PG18 DDL 与 SQLAlchemy models 表/列一致。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
