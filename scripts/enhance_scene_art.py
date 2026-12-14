#!/usr/bin/env python3
"""给 5 张纪年场景图加纸纹/雾气/暗角，增强水墨质感；不改变构图。"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "assets" / "generated"
ERAS = ["pre_qin", "han_wei", "tang_song", "ming_qing", "modern"]


def enhance(path: Path) -> None:
    img = Image.open(path).convert("RGB")
    w, h = img.size
    arr = np.array(img).astype(np.float32)
    rng = np.random.default_rng(20261114)
    low = rng.normal(0, 3.5, (max(2, h // 28), max(2, w // 28), 3))
    low_img = Image.fromarray(np.clip(low + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))
    arr += np.clip(np.array(low_img.resize((w, h), Image.BICUBIC)).astype(np.float32) - 128.0, -6, 6)
    arr += rng.normal(0, 1.8, (h, w, 1))
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    bands = np.sin((yy * 14 + 0.8) * np.pi) * np.exp(-((yy - 0.52) ** 2) / 0.05)
    arr = arr * (1 - 0.045 * np.clip(bands, 0, 1)) + 246 * (0.045 * np.clip(bands, 0, 1))
    y, x = np.mgrid[0:h, 0:w]
    nx = (x - w / 2) / (w / 2)
    ny = (y - h / 2) / (h / 2)
    arr *= np.clip(1.0 - 0.16 * (nx ** 2 + ny ** 2) ** 0.9, 0.8, 1.0)[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=2, percent=110, threshold=3)).save(path, "WEBP", quality=92, method=6)


def main() -> int:
    for era in ERAS:
        p = OUT / "scene_{}.webp".format(era)
        if p.exists():
            enhance(p)
            print("enhanced", p.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
