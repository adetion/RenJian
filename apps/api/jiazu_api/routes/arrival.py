"""新玩家入人间：上古纪元末年倒计时（演示入口，不写共享世界状态）。"""

from __future__ import annotations

from fastapi import APIRouter

from ..config import settings

router = APIRouter(tags=["arrival"])


@router.get("/v1/arrival")
async def arrival() -> dict:
    seconds = int(getattr(settings, "arrival_demo_seconds", 8) or 8)
    return {
        "era": "上一纪元",
        "dynasty": "上古",
        "stage": "纪元末年",
        "title": "【人间】上古纪元末年",
        "countdownSeconds": max(3, min(60, seconds)),
        "lines": [
            "你赶到时，上古纪元已经走到末页。",
            "碑还在，族谱残缺，许多人已经走了。",
            "倒计时归零后，人间重启；你将在新纪元降生。",
            "这一次，你只是普通人。",
        ],
        "note": "演示入口：不改变共享世界钟，不写入当前世界。",
    }
