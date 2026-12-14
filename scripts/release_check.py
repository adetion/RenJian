#!/usr/bin/env python3
"""发布前统一验收：测试 / E2E / DDL / PWA / 真 PG / 真实模型（有 key 时）。

    .venv/bin/python scripts/release_check.py

每步失败即返回非零；输出可直接贴进发布记录。真实模型与真 PG 缺条件时显式 SKIP。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / ".venv/bin/python")
ENV = dict(os.environ)
ENV["MOCK_LLM"] = "1"


def run(name: str, args: list, *, env=None, required: bool = True):
    print("[release] {:<14} ...".format(name), flush=True)
    proc = subprocess.run(args, cwd=str(ROOT), env=env or ENV, capture_output=True, text=True)
    tail = (proc.stdout or "").strip().splitlines()[-1:] or (proc.stderr or "").strip().splitlines()[-1:]
    status = "PASS" if proc.returncode == 0 else ("FAIL" if required else "SKIP")
    print("[release] {:<14} {}  {}".format(name, status, tail[0] if tail else ""), flush=True)
    return proc.returncode, status


def main() -> int:
    steps = [
        ("pytest", [PY, "-m", "pytest", "-q"]),
        ("e2e_http", [PY, "scripts/e2e_api.py"]),
        ("e2e_ws", [PY, "scripts/e2e_ws.py"]),
        ("pg_ddl", [PY, "scripts/check_pg_ddl.py"]),
        ("pwa", [PY, "scripts/check_pwa_assets.py"]),
        ("pg_live", [PY, "scripts/check_pg_live.py"]),
    ]
    failures = 0
    for name, args in steps:
        code, status = run(name, args)
        failures += 1 if status == "FAIL" else 0

    # 真实模型（有 key 才跑；无 key 明确 skip）
    if os.environ.get("DEEPSEEK_API_KEY") and not os.environ.get("MOCK_LLM"):
        env = dict(os.environ)
        env.pop("MOCK_LLM", None)
        code, status = run("llm_real", [PY, "scripts/e2e_llm.py"], env=env)
        failures += 1 if status == "FAIL" else 0
    else:
        print("[release] {:<14} SKIP  (DEEPSEEK_API_KEY 未设置/已 MOCK)".format("llm_real"))

    print("\n[release] result: {}".format("ALL PASS" if failures == 0 else "{} FAILURE(S)".format(failures)))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
