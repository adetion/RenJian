"""MySQL 迁移 runner（幂等，手动执行，不自动跑）。

解决「迁移链不可重放」：用 ``schema_migrations`` 表记录已应用的文件名，
重复执行时跳过已应用项；首次在现网采用时用 ``--baseline`` 把已有 002–022
标为已应用（不执行），此后只应用新增迁移。

用法（生产主机，先停服务或低峰期）：
    APP_ENV=prod DATABASE_URL=mysql+pymysql://user:pass@host:3306/jiazu?charset=utf8mb4 \
    /opt/jiazu/venv/bin/python scripts/apply_migrations.py --dry-run      # 只看会执行什么
    ... --baseline                                                        # 首次采用：标基线
    ...                                                                   # 正式应用未应用的迁移

注意：
- 只应用 apps/api/migrations/ 下 ``*_mysql.sql``（跳过 ``001_init.sql`` 的 PG18 蓝图）。
- 每个文件在一个事务内执行；失败回滚并停止，不会半途写坏。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

MIG_DIR = Path(__file__).resolve().parent.parent / "apps" / "api" / "migrations"


def _sync_url(url: str) -> str:
    # app 用 async 驱动（aiomysql/aiosqlite）；runner 用同步驱动跑 DDL。
    return (
        url.replace("mysql+aiomysql://", "mysql+pymysql://")
        .replace("sqlite+aiosqlite:///", "sqlite:///")
    )


def main() -> int:
    from sqlalchemy import create_engine, text

    url = _sync_url(os.environ.get("DATABASE_URL", ""))
    if not url:
        print("缺少 DATABASE_URL（例：mysql+pymysql://user:pass@host/jiazu?charset=utf8mb4）", file=sys.stderr)
        return 2
    args = sys.argv[1:]
    dry_run = "--dry-run" in args
    baseline = "--baseline" in args

    files = sorted(
        p for p in MIG_DIR.glob("*.sql")
        if p.name.endswith("_mysql.sql") or p.name[0].isdigit() and not p.name.startswith("001_")
    )
    # 明确排除 PG 蓝图 001_init.sql
    files = [p for p in files if p.name != "001_init.sql"]

    eng = create_engine(url, future=True)
    with eng.begin() as conn:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "name VARCHAR(128) PRIMARY KEY, applied_at DATETIME NOT NULL)"
        ))
        applied = {r[0] for r in conn.execute(text("SELECT name FROM schema_migrations"))}

    todo = [p for p in files if p.name not in applied]
    print("迁移目录：%s" % MIG_DIR)
    print("已应用 %d 个；待处理 %d 个" % (len(applied), len(todo)))
    for p in todo:
        print(("  [dry-run] " if dry_run else "  [apply]   ") + p.name)

    if dry_run or not todo:
        return 0

    if baseline:
        # 首次采用：只把现有文件标为已应用，不执行（现网早已手动建表）。
        with eng.begin() as conn:
            for p in todo:
                conn.execute(
                    text("INSERT INTO schema_migrations (name, applied_at) VALUES (:n, NOW())"),
                    {"n": p.name},
                )
        print("已基线 %d 个迁移（未执行 SQL）。" % len(todo))
        return 0

    for p in todo:
        sql = p.read_text(encoding="utf-8")
        print("应用 %s ..." % p.name)
        try:
            with eng.begin() as conn:
                for stmt in _split(sql):
                    if stmt.strip():
                        conn.execute(text(stmt))
                conn.execute(
                    text("INSERT INTO schema_migrations (name, applied_at) VALUES (:n, NOW())"),
                    {"n": p.name},
                )
        except Exception as exc:  # noqa: BLE001
            print("失败于 %s：%s" % (p.name, exc), file=sys.stderr)
            return 1
    print("完成。")
    return 0


def _split(sql: str) -> list[str]:
    # 按分号切语句；SQL 里的字符串常量不含裸分号，简单切分即可。
    return [s for s in sql.split(";") if s.strip()]


if __name__ == "__main__":
    raise SystemExit(main())
