#!/usr/bin/env python3
"""PWA 资产一致性检查：manifest / service worker / index 引用的本地文件必须存在。

用于 CI 与本地 `make check-pwa`，防止改名后壳缓存 404 导致离线白屏。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def main() -> int:
    problems = []
    manifest = json.loads((WEB / "manifest.webmanifest").read_text(encoding="utf-8"))
    for key in ("name", "short_name", "start_url", "display", "icons", "theme_color"):
        if key not in manifest:
            problems.append("manifest missing key: " + key)
    for icon in manifest.get("icons", []):
        src = icon.get("src", "")
        if src and not (WEB / src).is_file():
            problems.append("manifest icon missing: " + src)

    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    shell_block = re.search(r"const SHELL = \[(.*?)\];", sw, re.S)
    if not shell_block:
        problems.append("sw.js: SHELL list not found")
    else:
        for rel in re.findall(r'"\./([^"]*)"', shell_block.group(1)):
            if rel and not (WEB / rel).is_file():
                problems.append("sw SHELL missing: " + rel)

    html = (WEB / "index.html").read_text(encoding="utf-8")
    for rel in ("app.js", "styles.css", "manifest.webmanifest"):
        if rel not in html:
            problems.append("index.html missing reference: " + rel)
    for required in ("serviceWorker", "viewport"):
        if required not in html + (WEB / "app.js").read_text(encoding="utf-8"):
            problems.append("missing " + required)

    css = (WEB / "styles.css").read_text(encoding="utf-8")
    for needle in ("safe-area-inset-bottom", "min(82dvh", "min-height: 44px", "font-size: 16px"):
        if needle not in css:
            problems.append("styles.css missing mobile invariant: " + needle)
    if "touch-action: manipulation" not in css:
        problems.append("styles.css missing touch-action: manipulation")

    if problems:
        for p in problems:
            print("[FAIL]", p)
        return 1
    print("[ok] PWA assets consistent (manifest/icons/sw shell/index)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
