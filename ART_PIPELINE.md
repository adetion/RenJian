# 画师级美术资产接入规范

## 1. 用途

当前线上美术是程序生成资产（地形、HUD 金线框、立绘）。本规范给外部画师/美术团队一个**可直接替换**的接入口：文件放进 `web/assets/artist/`，更新 `manifest.json`，前端自动优先使用画师资产；缺失时回退程序化资产。

**没有真实画师文件时，不得宣称“画师级美术已完成”。**

## 2. 目录

```text
web/assets/artist/
  manifest.json
  hud_frame.webp          # 1400×280 透明，HUD 金线框/云纹
  dialogue_frame.webp     # 1600×900 透明，对话框双层框
  portrait_frame.webp     # 900×1200 透明，人物卡框
  scenes/pre_qin.webp     # 1600×900，场景插画
  scenes/tang_song.webp
  scenes/han_wei.webp
  scenes/ming_qing.webp
  scenes/modern.webp
  portraits/portrait_pre_qin.webp  # 900×1200，立绘
  ...
```

## 3. manifest 示例

```json
{
  "version": 1,
  "assets": {
    "hudFrame": "hud_frame.webp",
    "dialogueFrame": "dialogue_frame.webp",
    "portraitFrame": "portrait_frame.webp",
    "sceneIllustration": "scenes/pre_qin.webp",
    "portraits": {
      "pre_qin": "portraits/portrait_pre_qin.webp"
    }
  }
}
```

## 4. 规范

- 立绘：900×1200，透明背景，人物膝上半身，头部占上 1/3；
- 场景：1600×900，无文字，低饱和水墨/工笔；
- HUD：1400×280，中间透明，边框不遮挡文字；
- 对话框：1600×900，四角装饰，中央透明；
- 禁止：真实墓葬、未公开文物、盗掘、现代政治符号、真实名人肖像。

## 5. 校验

```bash
.venv/bin/python scripts/validate_artist_assets.py
```

检查 manifest 引用文件存在、格式 WebP/PNG、尺寸符合规范。缺失文件只警告，不阻断线上回退。

## 6. 当前状态

```text
manifest 为空
线上使用 assets/generated 程序化资产
```
