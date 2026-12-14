"""迁移链静态校验：001（PG 蓝图）与 002–022（MySQL 增量）应连续、非空、无重复建表。

无需真实数据库；CI 的 mysql-migrations job 另在 MySQL 5.7 上真实应用整条链。
"""

from __future__ import annotations

import re
from pathlib import Path

MIG_DIR = Path(__file__).resolve().parents[1] / "migrations"

# 001 是完整 PG18 蓝图（不是 MySQL 增量）；002 起才是 MySQL 迁移链。
PG_BLUEPRINT = "001_init.sql"


def _mysql_files() -> list[Path]:
    return sorted(p for p in MIG_DIR.glob("*.sql") if p.name.endswith("_mysql.sql"))


def _number(p: Path) -> int:
    return int(p.name.split("_", 1)[0])


def test_migration_chain_is_contiguous() -> None:
    """001..022 连续，无断号（断号会让后续迁移在旧库上被静默跳过）。"""
    nums = [_number(p) for p in _mysql_files()]
    assert nums[0] == 2, "MySQL 增量应从 002 起（001 为 PG 蓝图）"
    assert nums == list(range(2, nums[-1] + 1)), "迁移序号存在断号：%s" % nums
    # 蓝图必须存在
    assert (MIG_DIR / PG_BLUEPRINT).exists()


def test_migrations_nonempty_and_parseable() -> None:
    """每个迁移文件至少一条语句，且能按分号切成非空语句块。"""
    for p in _mysql_files():
        sql = p.read_text(encoding="utf-8")
        assert sql.strip(), "迁移 %s 为空" % p.name
        stmts = [s for s in sql.split(";") if s.strip()]
        assert stmts, "迁移 %s 无可执行语句" % p.name


def test_no_duplicate_create_table_across_chain() -> None:
    """同一张表在 002–022 里至多建一次，避免重放报「重复表/列」。"""
    created: dict[str, str] = {}
    for p in _mysql_files():
        sql = p.read_text(encoding="utf-8")
        for m in re.finditer(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?(\w+)`?", sql, re.IGNORECASE):
            table = m.group(1).lower()
            assert table not in created, "表 %s 在 %s 与 %s 重复建" % (table, created[table], p.name)
            created[table] = p.name


def test_022_history_reviews_is_in_chain() -> None:
    """022（历史审查）曾被标为「生产手动执行」，必须纳入迁移链。"""
    names = {p.name for p in _mysql_files()}
    assert "022_history_reviews_mysql.sql" in names
