#!/usr/bin/env python3
"""用内嵌真 PostgreSQL 跑全量 pytest（每个测试独立建库/删库，隔离）。

    .venv/bin/python scripts/run_pg_tests.py [-q]

没有 pgserver/psycopg 时打印 skip。PG18 目标生产库仍建议用真实实例再跑一次。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    try:
        import pgserver  # noqa: F401
        import psycopg  # noqa: F401
    except ImportError:
        print("[skip] 需要 pgserver + psycopg：pip install pgserver 'psycopg[binary]'")
        return 0

    import pgserver

    data_dir = tempfile.mkdtemp(prefix="jiazu-pgtest-")
    server = pgserver.get_server(data_dir)
    uri = server.get_uri()
    env = dict(os.environ)
    env.update(
        {
            "TEST_DATABASE_URL": uri,
            "MOCK_LLM": "1",
            "APP_ENV": "test",
            "PYTHONPATH": "{}/packages/kernel:{}/apps/api".format(ROOT, ROOT),
        }
    )
    env.pop("DEEPSEEK_API_KEY", None)
    try:
        version = ""
        with psycopg.connect(uri) as conn:
            version = conn.execute("select version();").fetchone()[0]
        print("[pg] {}".format(version.split(" on ")[0]))
        args = [str(ROOT / ".venv/bin/python"), "-m", "pytest"] + (sys.argv[1:] or ["-q"])
        proc = subprocess.run(args, cwd=str(ROOT), env=env)
        return proc.returncode
    finally:
        try:
            server.cleanup()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
