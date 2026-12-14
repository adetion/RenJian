#!/usr/bin/env python3
"""《人间》程序化美术资产生成器。

不依赖外部图片或网络：用 Pillow + numpy 生成
- 五期竖版场景插画（游戏全屏背景）
- 六类大幅角色立绘（透明 sprite + 带背景人物卡）
- 对话框/HUD 纸张与金线纹理

输出到 web/assets/generated/*.webp。
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "assets" / "generated"
OUT.mkdir(parents=True, exist_ok=True)
S = 2  # supersample factor


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def vgrad(size, top, bottom):
    w, h = size
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        t = y / max(1, h - 1)
        arr[y, :, :] = [int(lerp(top[i], bottom[i], t)) for i in range(3)]
    return Image.fromarray(arr, "RGB")


def radial_glow(size, center, radius, color, alpha=150):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / max(1, radius)
    a = np.clip(1.0 - d, 0, 1) ** 1.6 * alpha
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = color[0]; rgba[:, :, 1] = color[1]; rgba[:, :, 2] = color[2]
    rgba[:, :, 3] = a.astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def ridge(width, base, amp, seed, roughness=0.55):
    rnd = random.Random(seed)
    n = 9
    xs = np.linspace(0, width, n)
    ys = np.array([base + rnd.uniform(-amp, amp) for _ in range(n)])
    # 平滑插值 + 多频扰动
    x = np.arange(width)
    y = np.interp(x, xs, ys)
    for f, a in ((3.0, amp * 0.25), (7.0, amp * 0.12), (17.0, amp * 0.05)):
        y += np.sin(x / width * math.pi * f + seed) * a
    return y


def draw_mountains(img, height, color, layers=4, base=0.65, amp=0.08, seed=7):
    w, h = img.size
    draw = ImageDraw.Draw(img, "RGBA")
    for i in range(layers):
        b = h * (base - i * 0.10)
        a = h * amp * (1 - i * 0.15)
        y = ridge(w, b, a, seed + i * 13)
        pts = [(x, int(y[x])) for x in range(0, w, 4)] + [(w, h), (0, h)]
        c = color if i == 0 else mix(color, (245, 241, 232), 0.10 + i * 0.12)
        draw.polygon(pts, fill=c)


def draw_architecture(draw, w, h, era):
    palettes = {
        "pre_qin": dict(roof=(84, 62, 38), wall=(196, 168, 120), gold=(166, 126, 62), lantern=(140, 58, 42)),
        "han_wei": dict(roof=(52, 40, 32), wall=(170, 142, 104), gold=(150, 112, 58), lantern=(120, 46, 36)),
        "tang_song": dict(roof=(94, 58, 40), wall=(214, 178, 122), gold=(180, 138, 70), lantern=(160, 60, 42)),
        "ming_qing": dict(roof=(48, 46, 42), wall=(188, 180, 160), gold=(146, 118, 76), lantern=(130, 54, 44)),
        "modern": dict(roof=(60, 58, 54), wall=(178, 166, 144), gold=(130, 112, 84), lantern=(140, 66, 48)),
    }
    p = palettes[era]
    # platform
    cx = w // 2
    draw.rectangle([cx - int(w * 0.34), int(h * 0.66), cx + int(w * 0.34), int(h * 0.69)], fill=p["gold"])
    # main hall walls
    wall = [cx - int(w * 0.27), int(h * 0.49), cx + int(w * 0.27), int(h * 0.66)]
    draw.rectangle(wall, fill=p["wall"])
    # columns
    for i in range(7):
        x = cx - int(w * 0.25) + int(w * 0.083) * i
        draw.rectangle([x, int(h * 0.49), x + 8 * S, int(h * 0.66)], fill=(p["roof"][0], p["roof"][1], p["roof"][2], 220))
    # doors/windows
    for x in (cx - int(w * 0.09), cx + int(w * 0.03)):
        draw.rectangle([x, int(h * 0.54), x + int(w * 0.06), int(h * 0.66)], fill=(40, 32, 24, 190))
        draw.rectangle([x + 5, int(h * 0.55), x + int(w * 0.06) - 5, int(h * 0.65)], fill=(p["lantern"][0], p["lantern"][1], p["lantern"][2], 80))
    # curved roof
    top = int(h * 0.48)
    left = cx - int(w * 0.36); right = cx + int(w * 0.36)
    pts = [(left - 20 * S, top + 26 * S), (left + int(w * 0.03), top - 10 * S), (cx, top - 60 * S),
           (right - int(w * 0.03), top - 10 * S), (right + 20 * S, top + 26 * S), (right, top + 44 * S),
           (left, top + 44 * S)]
    draw.polygon(pts, fill=p["roof"])
    draw.line([(left - 20 * S, top + 26 * S), (left + int(w * 0.03), top - 10 * S), (cx, top - 60 * S),
               (right - int(w * 0.03), top - 10 * S), (right + 20 * S, top + 26 * S)], fill=p["gold"], width=2 * S)
    # side halls
    for sign in (-1, 1):
        sx = cx + sign * int(w * 0.38)
        draw.polygon([(sx - int(w * 0.12), int(h * 0.62)), (sx - int(w * 0.08), int(h * 0.55)),
                      (sx + int(w * 0.08), int(h * 0.55)), (sx + int(w * 0.12), int(h * 0.62))], fill=p["roof"])
        draw.rectangle([sx - int(w * 0.09), int(h * 0.60), sx + int(w * 0.09), int(h * 0.65)], fill=p["wall"])
    # lanterns
    for x in (cx - int(w * 0.23), cx + int(w * 0.23)):
        draw.ellipse([x - 9 * S, int(h * 0.51), x + 9 * S, int(h * 0.525)], fill=(*p["lantern"], 230))
        draw.line([(x, int(h * 0.505)), (x, int(h * 0.49))], fill=(*p["gold"], 200), width=2 * S)


def draw_pine(draw, x, y, h, color, seed=1):
    rnd = random.Random(seed)
    rgb = tuple(color[:3])
    draw.line([(x, y), (x + rnd.randint(-10, 10), y - h)], fill=(*rgb, 220), width=5 * S)
    for i in range(5):
        yy = y - h * (0.25 + i * 0.13)
        ww = h * (0.24 - i * 0.03)
        draw.polygon([(x - ww, yy + 20 * S), (x, yy - 40 * S), (x + ww, yy + 20 * S)], fill=(*rgb, 230 - i * 12))


def draw_cloud_bands(img, w, h, tint):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    rnd = random.Random(77)
    for i in range(9):
        y = int(h * (0.10 + i * 0.045)) + rnd.randint(-14, 14) * S
        x0 = rnd.randint(-w // 5, w // 2)
        x1 = x0 + rnd.randint(int(w * .35), int(w * .9))
        d.ellipse([x0, y, x1, y + rnd.randint(28, 70) * S], fill=(*tint, rnd.randint(20, 46)))
    layer = layer.filter(ImageFilter.GaussianBlur(22 * S))
    img.alpha_composite(layer)


def draw_ridge_texture(img, w, h, color, seed=9):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    rnd = random.Random(seed)
    for _ in range(420):
        x = rnd.randint(0, w)
        y = int(h * (0.30 + rnd.random() * 0.30))
        ln = rnd.randint(8, 40) * S
        d.line([(x, y), (x + rnd.randint(-10, 20) * S, y + ln)], fill=(*color, rnd.randint(8, 25)), width=rnd.choice([1, 1, 2]) * S)
    layer = layer.filter(ImageFilter.GaussianBlur(2 * S))
    img.alpha_composite(layer)


def draw_architecture_refined(draw, w, h, era):
    palettes = {
        "pre_qin": dict(roof=(80, 58, 36), roof2=(58, 42, 28), wall=(206, 178, 130), gold=(170, 128, 62), lantern=(150, 62, 44), trim=(114, 82, 46)),
        "han_wei": dict(roof=(48, 36, 30), roof2=(34, 26, 22), wall=(184, 154, 112), gold=(154, 116, 60), lantern=(126, 48, 38), trim=(100, 72, 44)),
        "tang_song": dict(roof=(94, 56, 38), roof2=(66, 40, 28), wall=(220, 184, 128), gold=(186, 142, 72), lantern=(166, 62, 44), trim=(132, 88, 48)),
        "ming_qing": dict(roof=(52, 48, 44), roof2=(36, 34, 32), wall=(196, 188, 168), gold=(152, 122, 78), lantern=(136, 56, 46), trim=(108, 90, 62)),
        "modern": dict(roof=(64, 60, 56), roof2=(44, 42, 40), wall=(186, 174, 152), gold=(136, 116, 86), lantern=(146, 68, 50), trim=(96, 82, 64)),
    }
    p = palettes[era]
    cx = w // 2
    base_y = int(h * 0.77)
    # stone platform
    draw.polygon([(cx-int(w*.40), base_y), (cx+int(w*.40), base_y), (cx+int(w*.34), base_y+int(h*.045)), (cx-int(w*.34), base_y+int(h*.045))], fill=(*p["trim"], 210))
    for i in range(7):
        x = cx - int(w*.31) + i * int(w*.10)
        draw.line([(x, base_y), (x, base_y+int(h*.045))], fill=(*p["roof2"], 90), width=2*S)
    # main hall
    wall_top = int(h*.54); wall_h = int(h*.18); half = int(w*.25)
    draw.rectangle([cx-half, wall_top, cx+half, base_y], fill=(*p["wall"], 235))
    # wall texture vertical lines
    for i in range(1, 12):
        x = cx-half + i * (half*2//12)
        draw.line([(x, wall_top), (x, base_y)], fill=(*p["trim"], 28), width=1*S)
    # columns
    for i in range(6):
        x = cx-half + int(w*.09) + i * int(w*.075)
        draw.rectangle([x, wall_top, x+7*S, base_y], fill=(*p["roof2"], 230))
        draw.rectangle([x-2*S, wall_top, x, base_y], fill=(*p["gold"], 120))
    # double roof
    for k, y in ((0, wall_top), (1, wall_top-int(h*.075))):
        half_r = int(w*(.33 - k*.04)); top = y-int(h*.055)
        pts = [(cx-half_r, y+int(h*.015)), (cx-half_r+int(w*.04), top+int(h*.01)), (cx, top-int(h*.045)),
               (cx+half_r-int(w*.04), top+int(h*.01)), (cx+half_r, y+int(h*.015)), (cx+half_r-int(w*.02), y+int(h*.035)),
               (cx-half_r+int(w*.02), y+int(h*.035))]
        draw.polygon(pts, fill=(*p["roof"], 245 - k*10))
        draw.line(pts[:5], fill=(*p["gold"], 210), width=3*S)
        # tile lines
        for j in range(1, 9):
            xx = cx-half_r + j*(half_r*2//9)
            draw.line([(xx, top+int(h*.005)), (xx, y+int(h*.026))], fill=(*p["roof2"], 80), width=1*S)
    # doors and windows
    for x in (cx-int(w*.13), cx+int(w*.05)):
        draw.rectangle([x, wall_top+int(h*.04), x+int(w*.075), base_y-int(h*.01)], fill=(40,32,24,220))
        for j in range(1, 5):
            xx = x + j*int(w*.015)
            draw.line([(xx, wall_top+int(h*.05)), (xx, base_y-int(h*.02))], fill=(*p["gold"], 70), width=1*S)
    # side corridors
    for sign in (-1, 1):
        sx = cx + sign*int(w*.36)
        draw.polygon([(sx-int(w*.12), base_y), (sx-int(w*.10), base_y-int(h*.08)), (sx+int(w*.10), base_y-int(h*.08)), (sx+int(w*.12), base_y)], fill=(*p["wall"], 220))
        draw.polygon([(sx-int(w*.14), base_y-int(h*.08)), (sx, base_y-int(h*.13)), (sx+int(w*.14), base_y-int(h*.08)), (sx+int(w*.12), base_y-int(h*.065)), (sx-int(w*.12), base_y-int(h*.065))], fill=(*p["roof"], 240))
        draw.line([(sx-int(w*.14), base_y-int(h*.08)), (sx, base_y-int(h*.13)), (sx+int(w*.14), base_y-int(h*.08))], fill=(*p["gold"], 200), width=2*S)
    # lanterns
    for x in (cx-int(w*.285), cx+int(w*.285)):
        draw.line([(x, wall_top-int(h*.01)), (x, wall_top+int(h*.035))], fill=(*p["gold"], 190), width=2*S)
        draw.ellipse([x-11*S, wall_top+int(h*.035), x+11*S, wall_top+int(h*.055)], fill=(*p["lantern"], 240))
        draw.ellipse([x-4*S, wall_top+int(h*.039), x+4*S, wall_top+int(h*.049)], fill=(250, 224, 150, 220))
    # distant pagoda on left hill
    px, py = int(w*.16), int(h*.50)
    for level in range(3):
        lw = int(w*(.055 - level*.012))
        draw.polygon([(px-lw, py-level*int(h*.045)), (px, py-level*int(h*.065)-int(h*.035)), (px+lw, py-level*int(h*.045))], fill=(*p["roof"], 170))
        draw.rectangle([px-int(lw*.55), py-level*int(h*.045), px+int(lw*.55), py-level*int(h*.03)], fill=(*p["wall"], 150))


def draw_foreground_ink(img, w, h, color):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    rnd = random.Random(21)
    # corner branches
    for side in (0, 1):
        x0 = -int(w*.05) if side == 0 else w+int(w*.05)
        y0 = int(h*.12)
        d.line([(x0, y0), (x0 + (int(w*.19) if side==0 else -int(w*.19)), y0+int(h*.06))], fill=(*color, 175), width=9*S)
        for _ in range(14):
            bx = x0 + (rnd.randint(0, int(w*.26)) if side==0 else -rnd.randint(0,int(w*.26)))
            by = y0 + rnd.randint(0, int(h*.16))
            d.line([(bx, by), (bx + rnd.randint(-30,30)*S, by + rnd.randint(20,50)*S)], fill=(*color, 120), width=2*S)
            if rnd.random() < .35:
                d.ellipse([bx-4*S, by-4*S, bx+4*S, by+4*S], fill=(188, 96, 80, 190))
    layer = layer.filter(ImageFilter.GaussianBlur(1*S))
    img.alpha_composite(layer)


def make_scene(era, w, h):
    palettes = {
        "pre_qin": dict(sky1=(248, 240, 224), sky2=(218, 196, 160), ink=(72, 82, 66), accent=(141, 59, 46), gold=(177, 139, 80)),
        "han_wei": dict(sky1=(239, 226, 206), sky2=(198, 168, 132), ink=(58, 55, 48), accent=(127, 47, 37), gold=(160, 122, 69)),
        "tang_song": dict(sky1=(250, 239, 217), sky2=(224, 192, 142), ink=(61, 90, 84), accent=(157, 58, 44), gold=(177, 139, 80)),
        "ming_qing": dict(sky1=(242, 238, 228), sky2=(200, 210, 206), ink=(59, 78, 91), accent=(140, 58, 51), gold=(154, 127, 84)),
        "modern": dict(sky1=(246, 239, 225), sky2=(208, 196, 170), ink=(70, 81, 78), accent=(138, 66, 54), gold=(142, 123, 92)),
    }
    p = palettes[era]
    paper = (248, 244, 235)
    img = vgrad((w, h), p["sky1"], p["sky2"]).convert("RGBA")
    # 日轮/月晕
    sx, sy = int(w * .70), int(h * .245)
    img.alpha_composite(radial_glow((w, h), (sx, sy), int(w * .30), p["accent"], 80))
    img.alpha_composite(radial_glow((w, h), (sx, sy), int(w * .12), p["gold"], 125))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([sx-int(w*.052), sy-int(w*.052), sx+int(w*.052), sy+int(w*.052)], fill=(*p["accent"], 90))
    # 云带
    draw_cloud_bands(img, w, h, (252, 247, 237))
    # 五层远山：远淡近浓
    rnd = random.Random(101)
    for layer in range(5):
        base = h * (0.42 + layer * 0.055)
        amp = h * (0.075 - layer * 0.009)
        ys = ridge(w, base, amp, 17 + layer * 29)
        col = mix(p["ink"], paper, 0.60 - layer * 0.11)
        pts = [(x, int(ys[x])) for x in range(0, w, 3)] + [(w, h), (0, h)]
        layer_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer_img, "RGBA")
        ld.polygon(pts, fill=(*col, 78 + layer * 22))
        # 山脊微光
        ld.line([(x, int(ys[x])) for x in range(0, w, 6)], fill=(*mix(col, (255, 250, 240), .5), 70), width=2 * S)
        if layer < 2:
            layer_img = layer_img.filter(ImageFilter.GaussianBlur(5 * S))
        img.alpha_composite(layer_img)
    # 山间雾
    draw_cloud_bands(img, w, h, (250, 246, 236))
    # 山脊笔触
    draw_ridge_texture(img, w, h, p["ink"], seed=13)
    # 极远处小塔：隐约即可
    tx, ty = int(w * .21), int(h * .52)
    for level in range(3):
        lw = int(w * (.045 - level * .010))
        d.polygon([(tx-lw, ty-level*int(h*.038)), (tx, ty-level*int(h*.058)-int(h*.032)),
                   (tx+lw, ty-level*int(h*.038))], fill=(*p["ink"], 70))
    # 湖/江面
    water = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    wd = ImageDraw.Draw(water, "RGBA")
    wd.rectangle([0, int(h*.73), w, h], fill=(*mix(p["ink"], paper, .45), 105))
    for i in range(22):
        y = int(h*(.75 + i*.011))
        wd.line([(int(w*.10)+rnd.randint(-30, 30), y), (int(w*.90)+rnd.randint(-30, 30), y+rnd.randint(-3, 3))],
                fill=(252, 247, 237, rnd.randint(18, 48)), width=rnd.choice([1, 2]) * S)
    # 日影
    wd.line([(sx, int(h*.745)), (sx+rnd.randint(-6,6), int(h*.98))], fill=(*p["accent"], 40), width=7*S)
    water = water.filter(ImageFilter.GaussianBlur(2 * S))
    img.alpha_composite(water)
    # 近岸松树（柔和剪影）
    for x, hh, seed in ((int(w*.10), int(h*.17), 3), (int(w*.90), int(h*.14), 5)):
        pine = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pine, "RGBA")
        draw_pine(pd, x, int(h*.80), hh, (*p["ink"], 170), seed=seed)
        pine = pine.filter(ImageFilter.GaussianBlur(2 * S))
        img.alpha_composite(pine)
    # 飞鸟
    for bx, by in ((.15, .20), (.20, .17), (.25, .22), (.18, .26)):
        x = int(w * bx); y = int(h * by)
        d.arc([x-15*S, y-9*S, x, y+2*S], 200, 340, fill=(*p["ink"], 92), width=2*S)
        d.arc([x, y-9*S, x+15*S, y+2*S], 200, 340, fill=(*p["ink"], 92), width=2*S)
    # 纸纤维/颗粒
    arr = np.array(img.convert("RGB")).astype(np.int16)
    rng = np.random.default_rng(37)
    arr = np.clip(arr + rng.normal(0, 6, (h, w, 1)).repeat(3, axis=2), 0, 255).astype(np.uint8)
    # 轻微横向笔触
    brush = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(brush, "RGBA")
    for _ in range(260):
        x = rnd.randint(0, w); y = rnd.randint(0, h)
        ln = rnd.randint(10, 70) * S
        bd.line([(x, y), (x+ln, y+rnd.randint(-2, 2))], fill=(255, 250, 240, rnd.randint(4, 12)), width=1*S)
    brush = brush.filter(ImageFilter.GaussianBlur(1*S))
    img = Image.alpha_composite(Image.fromarray(arr, "RGB").convert("RGBA"), brush)
    # 暖色分级 + 暗角
    arr = np.array(img.convert("RGB")).astype(np.float32)
    arr[:, :, 0] *= 1.03; arr[:, :, 2] *= .98
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    v = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(v)
    vd.ellipse([-w*.42, -h*.30, w*1.42, h*1.30], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(150 * S))
    dark = Image.new("RGB", (w, h), (32, 27, 20))
    return Image.composite(img, dark, v)

def make_terrain(terrain, W=1050, H=1650):
    """以一张基础场景为底，生成不同地域类型的背景（保持同一美术语言）。"""
    base = Image.open(OUT / "scene_pre_qin.webp").convert("RGB").resize((W, H), Image.LANCZOS)
    arr = np.array(base).astype(np.float32)
    tint = {
        "capital": (1.02, 1.00, .97), "city": (1.00, 1.00, .98), "village": (1.02, 1.02, .94),
        "water": (.92, 1.02, 1.08), "coast": (.86, 1.03, 1.14), "mountain": (.94, .99, 1.02),
        "plain": (1.04, 1.03, .90), "desert": (1.12, 1.02, .82), "steppe": (.98, 1.05, .88),
    }.get(terrain, (1, 1, 1))
    arr *= np.array(tint, dtype=np.float32)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    gold = (166, 126, 62); ink = (55, 50, 40); paper = (248, 243, 232)
    if terrain in ("water", "coast"):
        sea_y = int(H * (.55 if terrain == "water" else .50))
        sea = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sea, "RGBA")
        sd.rectangle([0, sea_y, W, H], fill=(*mix(ink, (210, 228, 230), .55), 140 if terrain=="water" else 175))
        for i in range(26):
            y = sea_y + random.randint(0, H - sea_y)
            sd.line([(random.randint(0,W//2), y), (random.randint(W//2,W), y+random.randint(-4,4))], fill=(250,250,244,random.randint(18,46)), width=random.choice([1,2])*S)
        if terrain == "coast":
            # 海平线 & 帆船
            sd.line([(0, sea_y), (W, sea_y)], fill=(250,246,238,150), width=2*S)
            bx, by = int(W*.25), int(H*.47)
            sd.line([(bx,by),(bx,by+int(H*.05))], fill=(*ink,160), width=2*S)
            sd.polygon([(bx,by),(bx+int(W*.055),by+int(H*.035)),(bx,by+int(H*.05))], fill=(*paper,210))
            for _ in range(8):
                sd.arc([bx-int(W*.04)+random.randint(-30,30), by+int(H*.06)+random.randint(0,int(H*.02)),
                        bx+int(W*.06)+random.randint(-20,20), by+int(H*.10)+random.randint(0,int(H*.02))], 200, 340, fill=(250,250,244,90), width=2*S)
        img.alpha_composite(sea)
    elif terrain == "desert":
        for i in range(5):
            yy = int(H*(.55+i*.07))
            pts=[(0,yy)]
            for x in range(0,W+1,int(W/9)):
                pts.append((x, int(yy + H*.035*math.sin(x/W*math.pi*2.4 + i*1.8))))
            pts += [(W,H),(0,H)]
            d.polygon(pts, fill=(*mix((204,176,128),(240,222,188), i/6), 100))
        # 骆驼
        cx, cy = int(W*.72), int(H*.60)
        d.arc([cx,cy,cx+int(W*.08),cy+int(H*.04)], 200, 340, fill=(*ink,130), width=3*S)
        d.line([(cx+int(W*.015),cy+int(H*.02)),(cx+int(W*.02),cy+int(H*.055))], fill=(*ink,120), width=2*S)
    elif terrain == "steppe":
        for i in range(3):
            yy = int(H*(.55+i*.055))
            d.arc([-W//3,yy-int(H*.04),W+W//3,yy+int(H*.12)], 180, 360, fill=(*mix((126,146,96),(190,200,150),i/4), 120), width=8*S)
        # 毡帐
        for cx in (int(W*.18), int(W*.30)):
            cy = int(H*.61)
            d.arc([cx-28*S,cy-18*S,cx+28*S,cy+8*S], 180, 360, fill=(*paper,200), width=2*S)
            d.polygon([(cx-26*S,cy),(cx,cy-26*S),(cx+26*S,cy)], fill=(*mix(ink,paper,.35),220))
    elif terrain in ("capital", "city"):
        # 城墙/宫阙剪影
        base_y = int(H*.62)
        d.rectangle([0, base_y, W, H], fill=(*mix(ink,(120,100,74),.3), 90))
        d.rectangle([int(W*.18), base_y-int(H*.10), int(W*.82), base_y], fill=(*mix(paper,ink,.25),230))
        for i in range(7):
            x = int(W*.18) + i*int(W*.64/6)
            d.rectangle([x, base_y-int(H*.10), x+9*S, base_y], fill=(*ink,160))
        d.polygon([(int(W*.12),base_y-int(H*.10)),(int(W*.22),base_y-int(H*.16)),(int(W*.78),base_y-int(H*.16)),(int(W*.88),base_y-int(H*.10))], fill=(*mix(ink,(90,62,42),.5),245))
        d.line([(int(W*.12),base_y-int(H*.10)),(int(W*.22),base_y-int(H*.16)),(int(W*.78),base_y-int(H*.16)),(int(W*.88),base_y-int(H*.10))], fill=(*gold,200), width=3*S)
        # 塔
        tx,ty = int(W*.16), int(H*.45)
        for lvl in range(3):
            lw=int(W*.035-lvl*.008)
            d.polygon([(tx-lw,ty-lvl*int(H*.03)),(tx,ty-lvl*int(H*.05)-int(H*.03)),(tx+lw,ty-lvl*int(H*.03))], fill=(*ink,150))
    elif terrain == "mountain":
        d.polygon([(0,int(H*.30)),(int(W*.20),int(H*.06)),(int(W*.36),int(H*.30)),(int(W*.50),int(H*.12)),(int(W*.64),int(H*.34)),(W,int(H*.18)),(W,H),(0,H)], fill=(*mix(ink,(180,190,186),.45),150))
        d.line([(int(W*.20),int(H*.06)),(int(W*.26),int(H*.20)),(int(W*.30),int(H*.12))], fill=(250,248,240,110), width=4*S)
    elif terrain in ("village", "plain"):
        for i in range(6):
            y=int(H*(.56+i*.035))
            d.line([(0,y),(W,y+random.randint(-8,8))], fill=(*mix((154,148,98),(220,210,170),i/8),80), width=random.randint(4,9)*S)
        if terrain == "village":
            for cx in (int(W*.22), int(W*.72)):
                cy=int(H*.58)
                d.rectangle([cx-30*S,cy-18*S,cx+30*S,cy+18*S], fill=(*mix(paper,(170,140,100),.3),220))
                d.polygon([(cx-38*S,cy-16*S),(cx,cy-40*S),(cx+38*S,cy-16*S)], fill=(*mix(ink,(110,80,52),.5),240))
    img = img.filter(ImageFilter.GaussianBlur(.4 * S))
    return img.convert("RGB")


def main():
    for era in ("pre_qin", "han_wei", "tang_song", "ming_qing", "modern"):
        img = make_scene(era, 1050 * S, 1650 * S)
        img = img.resize((1050, 1650), Image.LANCZOS)
        img.save(OUT / f"scene_{era}.webp", "WEBP", quality=90, method=6)
    # 对话面板/纸纹：轻微纸纤维 + 金边留白，作为 CSS 背景
    w, h = 900, 520
    base = vgrad((w, h), (250, 247, 239), (242, 235, 222)).convert("RGB")
    arr = np.array(base).astype(np.int16)
    rng = np.random.default_rng(5)
    arr = np.clip(arr + rng.normal(0, 5, (h, w, 1)).repeat(3, axis=2), 0, 255).astype(np.uint8)
    panel = Image.fromarray(arr, "RGB")
    pd = ImageDraw.Draw(panel, "RGBA")
    pd.rectangle([0, 0, w - 1, h - 1], outline=(177, 139, 80, 80), width=2)
    pd.rectangle([9, 9, w - 10, h - 10], outline=(157, 58, 44, 36), width=1)
    panel.save(OUT / "panel_dialogue.webp", "WEBP", quality=88, method=6)
    print("generated scenes/panel:", sorted(p.name for p in OUT.glob("*")))


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# 角色立绘：透明 sprite + 人物卡
# ---------------------------------------------------------------------------
PORTRAIT = {
    "young": dict(skin=(242, 215, 188), skin2=(216, 174, 140), hair=(36, 28, 22), robe=(94, 112, 91), robe2=(57, 76, 61), inner=(236, 224, 200), gold=(177, 139, 80), accent=(141, 59, 46), eye=(120, 86, 50)),
    "adult": dict(skin=(232, 199, 166), skin2=(203, 156, 120), hair=(31, 24, 18), robe=(122, 88, 63), robe2=(75, 53, 38), inner=(232, 212, 180), gold=(157, 58, 44), accent=(141, 42, 34), eye=(106, 76, 44)),
    "elder": dict(skin=(226, 195, 163), skin2=(189, 146, 110), hair=(214, 208, 197), robe=(89, 98, 110), robe2=(54, 62, 72), inner=(224, 214, 198), gold=(140, 114, 80), accent=(111, 58, 50), eye=(82, 66, 46)),
}


def _poly_mask(size, pts):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def _ellipse_mask(size, box):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse(box, fill=255)
    return m


def _grad(size, top, bottom):
    w, h = size
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        t = y / max(1, h - 1)
        arr[y, :, :] = [int(lerp(top[i], bottom[i], t)) for i in range(3)]
    return Image.fromarray(arr, "RGB")


def _paste_grad(img, mask, top, bottom, offset=(0, 0)):
    g = _grad(img.size, top, bottom)
    img.paste(g, (0, 0), mask)


def _shade(img, mask, color, alpha):
    ov = Image.new("RGBA", img.size, (*color, 0))
    a = Image.new("L", img.size, 0)
    a.paste(mask)
    a = a.point(lambda v: int(v * alpha / 255))
    ov.putalpha(a)
    img.alpha_composite(ov)


def make_portrait(stage, gender, with_bg=False, W=760, H=1140):
    P = PORTRAIT[stage]
    w, h = W * S, H * S
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if with_bg:
        bg = vgrad((w, h), (248, 242, 230), (206, 188, 158)).convert("RGBA")
        # halo + 远山
        bg.alpha_composite(radial_glow((w, h), (int(w*.52), int(h*.30)), int(w*.55), P["gold"], 55))
        d = ImageDraw.Draw(bg, "RGBA")
        for i in range(3):
            y = h*(.55+i*.06)
            pts = [(0,int(y))]
            for x in range(0,w+1,int(w/8)):
                pts.append((x, int(y - h*.05*math.sin(x/w*math.pi*2.2 + i*2.1) - h*.03*i)))
            pts += [(w,h),(0,h)]
            d.polygon(pts, fill=(*mix(P["robe2"], (248,242,230), .55-i*.12), 80))
        # 纸纹
        arr = np.array(bg.convert("RGB")).astype(np.int16)
        arr = np.clip(arr + np.random.default_rng(8).normal(0,5,(h,w,1)).repeat(3,axis=2),0,255).astype(np.uint8)
        img = Image.fromarray(arr,"RGB").convert("RGBA")

    # 身体：肩、袖、袍
    body = [(int(w*.13),h),(int(w*.22),int(h*.68)),(int(w*.34),int(h*.48)),(int(w*.50),int(h*.44)),
            (int(w*.66),int(h*.48)),(int(w*.78),int(h*.68)),(int(w*.87),h)]
    bm = _poly_mask((w,h), body)
    _paste_grad(img, bm, P["robe"], P["robe2"])
    # 大袖
    for side in (-1,1):
        cx = int(w*(.50+side*.30))
        sm = _ellipse_mask((w,h), [cx-int(w*.16),int(h*.56),cx+int(w*.13),int(h*.96)])
        _paste_grad(img,sm, P["robe"], P["robe2"])
    # 内襟
    inner = [(int(w*.34),int(h*.46)),(int(w*.50),int(h*.62)),(int(w*.66),int(h*.46)),
             (int(w*.62),int(h*.44)),(int(w*.50),int(h*.54)),(int(w*.38),int(h*.44))]
    im = _poly_mask((w,h), inner)
    _paste_grad(img, im, P["inner"], mix(P["inner"], P["robe2"], .35))
    # 金色衣缘
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(int(w*.34),int(h*.46)),(int(w*.50),int(h*.62)),(int(w*.66),int(h*.46))], fill=(*P["gold"],230), width=5*S, joint="curve")
    d.line([(int(w*.38),int(h*.44)),(int(w*.50),int(h*.54)),(int(w*.62),int(h*.44))], fill=(*P["accent"],190), width=2*S)
    # 腰带
    d.rectangle([int(w*.29),int(h*.64),int(w*.71),int(h*.68)], fill=(*P["robe2"],235))
    d.rectangle([int(w*.32),int(h*.645),int(w*.68),int(h*.655)], fill=(*P["gold"],180))
    # 袍面暗纹
    for i in range(6):
        cx = int(w*(.28+i*.09)); cy = int(h*(.78+ .02*(i%2)))
        d.arc([cx-16*S,cy-12*S,cx+16*S,cy+12*S], 200, 340, fill=(*P["gold"],45), width=2*S)
    # 项链/玉坠
    d.ellipse([int(w*.47),int(h*.60),int(w*.53),int(h*.65)], fill=(*P["accent"],210))
    d.ellipse([int(w*.49),int(h*.615),int(w*.51),int(h*.64)], fill=(250,240,210,220))
    # 脖子
    neck = [int(w*.43),int(h*.38),int(w*.57),int(h*.38),int(w*.55),int(h*.50),int(w*.45),int(h*.50)]
    nm = _poly_mask((w,h), neck)
    _paste_grad(img,nm,P["skin2"],P["skin"])
    # 后发
    back_hair = [(int(w*.31),int(h*.37)),(int(w*.28),int(h*.22)),(int(w*.36),int(h*.12)),(int(w*.50),int(h*.09)),
                 (int(w*.64),int(h*.12)),(int(w*.72),int(h*.22)),(int(w*.69),int(h*.37)),
                 (int(w*.62),int(h*.30)),(int(w*.50),int(h*.27)),(int(w*.38),int(h*.30))]
    if gender == "female":
        back_hair += [(int(w*.70),int(h*.44)),(int(w*.73),int(h*.52)),(int(w*.68),int(h*.56)),(int(w*.64),int(h*.40))]
    hm = _poly_mask((w,h), back_hair)
    _paste_grad(img,hm,P["hair"],mix(P["hair"],(0,0,0),.35))
    # 脸
    face = [int(w*.36),int(h*.20),int(w*.64),int(h*.42)]
    fm = _ellipse_mask((w,h), face)
    _paste_grad(img,fm,P["skin"],P["skin2"])
    # 脸部侧影
    shade = _ellipse_mask((w,h), [int(w*.54),int(h*.24),int(w*.66),int(h*.40)])
    _shade(img, shade, P["skin2"], 80)
    # 耳朵
    for x in (int(w*.34),int(w*.66)):
        d.ellipse([x-10*S,int(h*.28),x+10*S,int(h*.34)], fill=(*P["skin2"],255))
    # 前发/发型
    if gender == "female":
        front = [(int(w*.33),int(h*.34)),(int(w*.31),int(h*.20)),(int(w*.39),int(h*.13)),(int(w*.50),int(h*.11)),
                 (int(w*.61),int(h*.13)),(int(w*.69),int(h*.20)),(int(w*.67),int(h*.34)),
                 (int(w*.62),int(h*.24)),(int(w*.56),int(h*.21)),(int(w*.50),int(h*.25)),
                 (int(w*.44),int(h*.21)),(int(w*.38),int(h*.24))]
        _paste_grad(img,_poly_mask((w,h),front),P["hair"],mix(P["hair"],(0,0,0),.2))
        # 发髻 + 发簪
        d.ellipse([int(w*.44),int(h*.055),int(w*.56),int(h*.13)], fill=(*P["hair"],255))
        d.line([(int(w*.56),int(h*.10)),(int(w*.70),int(h*.055))], fill=(*P["gold"],230), width=4*S)
        d.ellipse([int(w*.69),int(h*.048),int(w*.715),int(h*.066)], fill=(*P["accent"],230))
        d.line([(int(w*.58),int(h*.13)),(int(w*.66),int(h*.18))], fill=(*P["gold"],180), width=2*S)
        d.ellipse([int(w*.655),int(h*.175),int(w*.67),int(h*.19)], fill=(*P["accent"],220))
    else:
        front = [(int(w*.34),int(h*.33)),(int(w*.34),int(h*.20)),(int(w*.41),int(h*.13)),(int(w*.50),int(h*.12)),
                 (int(w*.59),int(h*.13)),(int(w*.66),int(h*.20)),(int(w*.66),int(h*.33)),
                 (int(w*.60),int(h*.24)),(int(w*.50),int(h*.23)),(int(w*.40),int(h*.24))]
        _paste_grad(img,_poly_mask((w,h),front),P["hair"],mix(P["hair"],(0,0,0),.2))
        # 发冠
        d.polygon([(int(w*.40),int(h*.13)),(int(w*.50),int(h*.055)),(int(w*.60),int(h*.13)),(int(w*.55),int(h*.17)),(int(w*.45),int(h*.17))], fill=(*P["robe2"],245))
        d.rectangle([int(w*.43),int(h*.155),int(w*.57),int(h*.175)], fill=(*P["gold"],190))
        if stage == "elder":
            d.ellipse([int(w*.36),int(h*.33),int(w*.64),int(h*.46)], fill=(*mix(P["hair"],P["skin"],.25),255))
            d.polygon([(int(w*.38),int(h*.38)),(int(w*.42),int(h*.51)),(int(w*.50),int(h*.56)),(int(w*.58),int(h*.51)),(int(w*.62),int(h*.38))], fill=(*P["hair"],235))
            d.arc([int(w*.39),int(h*.34),int(w*.61),int(h*.43)], 200, 340, fill=(*P["hair"],150), width=4*S)
    # 眼睛
    eye_y = int(h*.325)
    for sign in (-1,1):
        ex = int(w*(.50 + sign*.095))
        # 眼白
        d.ellipse([ex-int(w*.052),eye_y-int(h*.018),ex+int(w*.052),eye_y+int(h*.022)], fill=(250,247,240,255))
        # 虹膜
        d.ellipse([ex-int(w*.030),eye_y-int(h*.020),ex+int(w*.030),eye_y+int(h*.026)], fill=(*P["eye"],255))
        d.ellipse([ex-int(w*.014),eye_y-int(h*.012),ex+int(w*.014),eye_y+int(h*.018)], fill=(*mix(P["eye"],(0,0,0),.4),255))
        d.ellipse([ex-int(w*.008),eye_y-int(h*.006),ex+int(w*.004),eye_y+int(h*.004)], fill=(255,255,250,240))
        # 上眼线
        d.arc([ex-int(w*.055),eye_y-int(h*.024),ex+int(w*.055),eye_y+int(h*.020)], 200, 345, fill=(*P["hair"],255), width=4*S)
        # 睫毛
        d.arc([ex-int(w*.062),eye_y-int(h*.030),ex+int(w*.050),eye_y+int(h*.020)], 210, 330, fill=(*P["hair"],220), width=2*S)
        # 眉
        d.arc([ex-int(w*.060),eye_y-int(h*.060),ex+int(w*.060),eye_y-int(h*.032)], 205, 335, fill=(*P["hair"],190), width=3*S)
    # 鼻
    d.arc([int(w*.48),int(h*.335),int(w*.52),int(h*.375)], 250, 290, fill=(*P["skin2"],220), width=2*S)
    d.line([(int(w*.50),int(h*.345)),(int(w*.515),int(h*.372))], fill=(*P["skin2"],120), width=2*S)
    # 唇
    d.arc([int(w*.455),int(h*.385),int(w*.545),int(h*.410)], 200, 340, fill=(*P["accent"],235), width=4*S)
    d.arc([int(w*.470),int(h*.392),int(w*.530),int(h*.405)], 20, 160, fill=(*mix(P["accent"],(255,255,255),.25),200), width=2*S)
    # 腮红
    for sign in (-1,1):
        cx = int(w*(.50+sign*.13)); cy=int(h*.365)
        _shade(img,_ellipse_mask((w,h),[cx-int(w*.04),cy-int(h*.02),cx+int(w*.04),cy+int(h*.02)]),P["accent"],50)
    # 年龄细节
    if stage == "elder":
        d.line([(int(w*.36),int(h*.30)),(int(w*.32),int(h*.34))], fill=(*P["skin2"],120), width=2*S)
        d.line([(int(w*.64),int(h*.30)),(int(w*.68),int(h*.34))], fill=(*P["skin2"],120), width=2*S)
    # 轮廓光
    d.line([(int(w*.34),int(h*.28)),(int(w*.35),int(h*.20)),(int(w*.42),int(h*.14))], fill=(255,250,240,40), width=3*S)
    # 最终降采样
    img = img.resize((W,H), Image.LANCZOS)
    return img


def main():
    for era in ("pre_qin", "han_wei", "tang_song", "ming_qing", "modern"):
        img = make_scene(era, 1050 * S, 1650 * S)
        img = img.resize((1050, 1650), Image.LANCZOS)
        img.save(OUT / f"scene_{era}.webp", "WEBP", quality=90, method=6)
    for terrain in ("capital", "city", "village", "water", "coast", "mountain", "plain", "desert", "steppe"):
        t = make_terrain(terrain)
        t.save(OUT / f"terrain_{terrain}.webp", "WEBP", quality=90, method=6)
    for stage in ("young", "adult", "elder"):
        for gender in ("male", "female"):
            sprite = make_portrait(stage, gender, with_bg=False, W=760, H=1140)
            sprite.save(OUT / f"sprite_{stage}_{gender}.webp", "WEBP", quality=90, method=6)
            card = make_portrait(stage, gender, with_bg=True, W=760, H=1140)
            card.save(OUT / f"card_{stage}_{gender}.webp", "WEBP", quality=90, method=6)
    # 对话面板纸纹
    w, h = 900, 520
    base = vgrad((w, h), (250, 247, 239), (242, 235, 222)).convert("RGB")
    arr = np.array(base).astype(np.int16)
    arr = np.clip(arr + np.random.default_rng(5).normal(0, 5, (h, w, 1)).repeat(3, axis=2), 0, 255).astype(np.uint8)
    panel = Image.fromarray(arr, "RGB")
    pd = ImageDraw.Draw(panel, "RGBA")
    pd.rectangle([0, 0, w - 1, h - 1], outline=(177, 139, 80, 80), width=2)
    pd.rectangle([9, 9, w - 10, h - 10], outline=(157, 58, 44, 36), width=1)
    panel.save(OUT / "panel_dialogue.webp", "WEBP", quality=88, method=6)
    print("generated:", sorted(p.name for p in OUT.glob("*")))

if __name__ == "__main__":
    main()

