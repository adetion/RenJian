#!/usr/bin/env python3
"""给程序生成的地形图加纸纹/雾气/暗角，让底图更接近水墨，不改变构图。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "assets" / "generated"
TERRAINS = ["capital", "city", "village", "water", "coast", "mountain", "plain", "desert", "steppe"]


def enhance(path: Path) -> None:
    img = Image.open(path).convert("RGB")
    w, h = img.size
    arr = np.array(img).astype(np.float32)
    rng = np.random.default_rng(20261114)

    # 低频色斑：模拟纸/墨的不均匀
    low = rng.normal(0, 4.0, (max(2, h // 24), max(2, w // 24), 3))
    low_img = Image.fromarray(np.clip(low + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))
    low = np.array(low_img.resize((w, h), Image.BICUBIC)).astype(np.float32) - 128.0
    arr += np.clip(low, -8, 8)

    # 细纸纹
    arr += rng.normal(0, 2.2, (h, w, 1))

    # 横向雾带（低处更明显）
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    bands = np.sin((yy * 16 + 1.4) * np.pi) * np.exp(-((yy - 0.58) ** 2) / 0.035)
    arr = arr * (1 - 0.06 * np.clip(bands, 0, 1)) + 245 * (0.06 * np.clip(bands, 0, 1))

    # 暗角
    y, x = np.mgrid[0:h, 0:w]
    nx = (x - w / 2) / (w / 2)
    ny = (y - h / 2) / (h / 2)
    vig = np.clip(1.0 - 0.18 * (nx ** 2 + ny ** 2) ** 0.9, 0.78, 1.0)[:, :, None]
    arr *= vig

    # 轻微锐化，保留线条
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=2, percent=115, threshold=3))
    out.save(path, "WEBP", quality=93, method=6)


def main() -> int:
    for t in TERRAINS:
        p = OUT / "terrain_{}.webp".format(t)
        if p.exists():
            enhance(p)
            print("enhanced", p.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
