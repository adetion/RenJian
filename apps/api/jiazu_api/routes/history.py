"""刷新/重开时的「前情」：最近场景与经历摘要。

解决「一刷新就空白、曾经活过的一生像没发生过」：前端启动时读取最近场景，
渲染一段「前情提要」，而不是只依赖上一次页面 DOM。
"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models
from . import clock_labels, get_db, request_locale, require_character

router = APIRouter(tags=["history"])


def _block_text(block: Dict[str, Any]) -> str:
    parts: List[str] = []
    for p in block.get("body") or []:
        if isinstance(p, dict) and p.get("text"):
            parts.append(str(p["text"]))
        elif isinstance(p, str):
            parts.append(p)
    for d in block.get("dialogue") or []:
        if isinstance(d, dict) and d.get("text"):
            parts.append("〔{}〕「{}」".format(d.get("speaker", ""), d["text"]))
    if block.get("inner"):
        parts.append(str(block["inner"]))
    return " ".join(parts).strip()


def _excerpt(blocks: List[Dict[str, Any]], limit: int = 120) -> str:
    text = " ".join(t for t in (_block_text(b) for b in blocks or []) if t)
    text = " ".join(text.split())
    return text[:limit] + ("…" if len(text) > limit else "")


@router.get("/v1/scene/recent")
async def recent_scenes(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
    limit: int = Query(default=3, ge=1, le=8),
) -> dict:
    total = int(
        (
            await session.execute(
                select(func.count()).select_from(models.Scene).where(models.Scene.character_id == char.id)
            )
        ).scalar_one()
        or 0
    )
    rows = list(
        (
            await session.execute(
                select(models.Scene)
                .where(models.Scene.character_id == char.id)
                .order_by(models.Scene.game_seconds.desc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    rows.reverse()  # 按时间正序呈现「前情」
    items = []
    for s in rows:
        labels = clock_labels(int(s.game_seconds or 0))
        items.append(
            {
                "sceneId": s.id,
                "gameSeconds": int(s.game_seconds or 0),
                "timeLabel": labels["displayEn"] if locale == "en" else labels["display"],
                "place": s.place_label,
                "command": s.command_text,
                "excerpt": _excerpt(list(s.blocks or [])),
            }
        )
    last = rows[-1] if rows else None
    return {
        "count": len(items),
        "total": total,
        "scenes": items,
        "lastScene": (
            {
                "sceneId": last.id,
                "gameSeconds": int(last.game_seconds or 0),
                "timeLabel": clock_labels(int(last.game_seconds or 0))["displayEn" if locale == "en" else "display"],
                "place": last.place_label,
                "command": last.command_text,
                "blocks": list(last.blocks or []),
            }
            if last is not None
            else None
        ),
        "note": "Recent scenes are loaded on refresh so a life is not lost with the page." if locale == "en" else "刷新/重开时加载最近经历，人生不会随页面消失。",
    }
