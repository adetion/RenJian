#!/usr/bin/env python3
"""检查「当前状态」文档的版本号是否与 versioning.py 一致。

权威版本从 apps/api/jiazu_api/versioning.py 解析（MAJOR/MINOR/PATCH），
再扫描一批声明「当前版本 / PWA vX.Y.Z」的文档，凡与权威版本不一致即报错退出。

旧版只盯 4 份且用 "PWA v..." 正则，4 份统一停在 v0.1.96 时测试永远绿，
掩盖了文档长期漂移。现在改为：以 versioning.py 为唯一基准，覆盖 README /
PROD_STATUS / AGENTS / HANDOFF / MEMORY / 总说明书 / 发布验收 / 权威索引。
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 声明「当前状态」的信任层文档（须与 versioning.py 同步）
CURRENT_DOCS = [
    "README.md",
    "PROD_STATUS.md",
    "AGENTS.md",
    "HANDOFF.md",
    "MEMORY.md",
    "docs/00-overview/85-人间总说明书.md",
    "docs/12-acceptance/18-发布验收报告.md",
    "docs/12-acceptance/87-最终验收与权威索引.md",
]

VERSION_RE = re.compile(r"v(\d+\.\d+\.\d+)")


def authoritative_version() -> str:
    path = ROOT / "apps" / "api" / "jiazu_api" / "versioning.py"
    text = path.read_text(encoding="utf-8")
    m = dict(re.findall(r"^(MAJOR|MINOR|PATCH)\s*=\s*(\d+)", text, flags=re.M))
    return "{}.{}.{}".format(m["MAJOR"], m["MINOR"], m["PATCH"])


def main() -> int:
    expected = authoritative_version()
    print("权威版本（versioning.py）：", expected)
    bad = False
    for name in CURRENT_DOCS:
        path = ROOT / name
        if not path.exists():
            print("MISSING  %s" % name)
            bad = True
            continue
        text = path.read_text(encoding="utf-8")
        m = VERSION_RE.search(text)
        found = m.group(1) if m else "(无版本号)"
        ok = m is not None and found == expected
        if not ok:
            bad = True
        print("%s  %-55s -> %s" % ("OK " if ok else "BAD", name, found))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
