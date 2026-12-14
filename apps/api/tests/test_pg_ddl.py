"""PG18 DDL 静态校验：migrations/001_init.sql 必须能用 PostgreSQL 方言解析，
且与 SQLAlchemy models 的表/列一致（无需真实 PG，CI 可跑）。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_pg18_ddl_matches_models():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_pg_ddl.py")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "[OK]" in proc.stdout
