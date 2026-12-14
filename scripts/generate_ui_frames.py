#!/usr/bin/env python3
"""生成手游 HUD/对话/人物面板的透明金线框（代码绘制，无外部素材）。"""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "assets" / "generated"
OUT.mkdir(parents=True, exist_ok=True)


def paper(size, top=(247, 242, 230), bottom=(233, 222, 202)):
    w, h = size
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        t = y / max(1, h - 1)
        arr[y, :, :] = [int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)]
    return Image.fromarray(arr, "RGB").convert("RGBA")


def frame(size, thick=5, corner=42):
    w, h = size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    gold = (166, 126, 62, 210)
    gold2 = (196, 160, 96, 120)
    zhu = (141, 59, 46, 120)
    # 外金线/内朱线
    d.rectangle([thick, thick, w - thick, h - thick], outline=gold, width=2)
    d.rectangle([thick + 9, thick + 9, w - thick - 9, h - thick - 9], outline=gold2, width=1)
    d.rectangle([thick + 15, thick + 15, w - thick - 15, h - thick - 15], outline=zhu, width=1)
    # 四角云纹
    for sx, sy, ax, ay in ((1, 1, 1, 1), (w - 1, 1, -1, 1), (1, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
        for i in range(5):
            r = corner - i * 7
            x0, x1 = sorted([sx - r * ax, sx + r * ax])
            y0, y1 = sorted([sy - r * ay, sy + r * ay])
            d.arc([x0, y0, x1, y1], 0, 90, fill=(*gold[:3], max(30, 150 - i * 20)), width=2)
        d.ellipse([min(sx - 3 * ax, sx + 3 * ax), min(sy - 3 * ay, sy + 3 * ay), max(sx - 3 * ax, sx + 3 * ax), max(sy - 3 * ay, sy + 3 * ay)], fill=(*zhu[:3], 160))
    # 中央小印（HUD 右端）
    d.rectangle([w - 62, h // 2 - 13, w - 26, h // 2 + 13], outline=(*zhu[:3], 150), width=1)
    d.line([(w - 52, h // 2), (w - 36, h // 2)], fill=(*zhu[:3], 160), width=1)
    d.line([(w - 44, h // 2 - 8), (w - 44, h // 2 + 8)], fill=(*zhu[:3], 160), width=1)
    return img


def main():
    hud = paper((1400, 280))
    hud.alpha_composite(frame((1400, 280), 4, 34))
    # 纸面透明度压低，只保留边框/轻纤维
    a = np.array(hud.getchannel("A")) // 3
    hud.putalpha(Image.fromarray(a))
    hud.save(OUT / "hud_frame.webp", "WEBP", quality=92, method=6)

    dialog = frame((1600, 900), 5, 52)
    dialog.save(OUT / "dialogue_frame.webp", "WEBP", quality=92, method=6)

    card = frame((900, 1200), 6, 46)
    card.save(OUT / "portrait_frame.webp", "WEBP", quality=92, method=6)
    print("ui frames:", [p.name for p in OUT.glob("*_frame.webp")])


if __name__ == "__main__":
    main()
