#!/usr/bin/env python3
"""校验画师资产清单：文件存在、格式、尺寸。缺省只警告。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "web" / "assets" / "artist"
EXPECT = {
    "hudFrame": (1400, 280),
    "dialogueFrame": (1600, 900),
    "portraitFrame": (900, 1200),
}


def main() -> int:
    manifest = json.loads((ART / "manifest.json").read_text(encoding="utf-8"))
    assets = manifest.get("assets") or {}
    missing = []
    checked = 0
    for key, size in EXPECT.items():
        rel = assets.get(key)
        if not rel:
            continue
        path = ART / rel
        if not path.exists():
            missing.append(str(rel))
            continue
        checked += 1
        if path.suffix.lower() not in (".webp", ".png"):
            print("[WARN] 非 WebP/PNG：", rel)
        try:
            from PIL import Image
            with Image.open(path) as im:
                if im.size != size:
                    print("[WARN] 尺寸不符：{} 实际{} 期望{}".format(rel, im.size, size))
        except Exception as exc:
            print("[WARN] 无法读取：", rel, exc)
    for key, rel in (assets.get("portraits") or {}).items():
        path = ART / rel
        if not path.exists():
            missing.append(str(rel))
    print("画师资产：checked={} missing={}".format(checked, len(missing)))
    if missing:
        print("[WARN] 缺失文件：" + ", ".join(missing))
    if checked == 0:
        print("当前无画师资产，线上使用程序化 fallback。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
