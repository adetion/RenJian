"""验收文档不能出现版本/测试数漂移。"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FILES = [
    "README.md",
    "docs/12-acceptance/18-发布验收报告.md",
    "docs/00-overview/85-人间总说明书.md",
    "docs/12-acceptance/87-最终验收与权威索引.md",
]


def test_acceptance_docs_have_one_version_and_test_count():
    vers, counts = set(), set()
    for name in FILES:
        text = (ROOT / name).read_text(encoding="utf-8")
        m = re.search(r"PWA v(0\.\d+\.\d+)|PWA \| v(0\.\d+\.\d+)", text)
        if m:
            vers.add(m.group(1) or m.group(2))
        m2 = re.search(r"(\d+)\s*(?:项|tests?)[^\n]{0,40}?(\d+)\s*passed", text)
        if m2:
            counts.add((int(m2.group(1)), int(m2.group(2))))
    assert len(vers) == 1, vers
    assert len(counts) <= 1, counts
