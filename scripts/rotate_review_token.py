#!/usr/bin/env python3
"""轮换生产外部史学签字令牌（在服务器上运行，需 root）。

用法：
    sudo /opt/jiazu/venv/bin/python /opt/jiazu/app/scripts/rotate_review_token.py

只改 /opt/jiazu/.env 的 HISTORY_REVIEW_TOKEN，不打印令牌；随后需重启服务：
    systemctl restart jiazu-api
"""
from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

ENV = Path(os.environ.get("JIAZU_ENV_FILE", "/opt/jiazu/.env"))


def main() -> int:
    if not ENV.exists():
        print("env file not found:", ENV, file=sys.stderr)
        return 2
    text = ENV.read_text()
    token = secrets.token_urlsafe(32)
    lines = [ln for ln in text.splitlines() if not ln.startswith("HISTORY_REVIEW_TOKEN=")]
    lines.append("HISTORY_REVIEW_TOKEN=" + token)
    ENV.write_text("\n".join(lines).rstrip() + "\n")
    print("token rotated; length={}; env={}".format(len(token), ENV))
    print("now run: systemctl restart jiazu-api")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
