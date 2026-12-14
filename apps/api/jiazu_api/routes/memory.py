"""宿忆全录（P1.33）：导出这一魂/角色所有历世的场景、事件与记忆。

对应「主人公任何一世的宿忆都要有历史记录并可随时导出」。
"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models
from .. import timeline as timeline_mod
from . import (
    clock_labels,
    game_seconds_now,
    get_db,
    request_locale,
    require_any_character,
)

router = APIRouter(tags=["memory"])


def _block_text(b: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for p in b.get("body") or []:
        if p.get("text"):
            out.append(str(p["text"]))
    for d in b.get("dialogue") or []:
        if d.get("text"):
            out.append("〔{}〕「{}」".format(d.get("speaker", ""), d["text"]))
    if b.get("inner"):
        out.append("〔内心〕{}".format(b["inner"]))
    return out


async def _export_markdown(session: AsyncSession, char: models.Character, locale: str) -> str:
    en = locale == "en"
    # 同一魂的所有角色；若魂缺失则至少当前角色
    chars: List[models.Character] = []
    if char.soul_id:
        chars = list(
            (
                await session.execute(
                    select(models.Character)
                    .where(models.Character.soul_id == char.soul_id)
                    .order_by(models.Character.incarnation_index, models.Character.birth_game_seconds)
                )
            )
            .scalars()
            .all()
        )
    if not chars:
        chars = [char]

    lines: List[str] = []
    lines.append("# 人间 · 宿忆全录" if not en else "# Mortal World · Memory Archive")
    lines.append("")
    lines.append(
        "> {}：{}\n".format("魂" if not en else "Soul", char.soul_id or "—")
    )
    lines.append(
        "> {}：{}\n".format("导出时世界钟" if not en else "Exported at world time", clock_labels(game_seconds_now())["display" if not en else "displayEn"])
    )
    lines.append(
        "> {}：{}\n".format("历世" if not en else "Lives", len(chars))
    )

    for ch in chars:
        ident = await session.get(models.Identity, ch.identity_id)
        lines.append("")
        lines.append(
            "## {} {} · {}".format(
                "第" + str(ch.incarnation_index) + "世" if not en else "Life " + str(ch.incarnation_index),
                ch.name,
                ("女" if ch.gender == "female" else "男") if not en else ("female" if ch.gender == "female" else "male"),
            )
        )
        lines.append("")
        lines.append(
            "- {}：{}".format("生" if not en else "Born", clock_labels(int(ch.birth_game_seconds or 0))["display" if not en else "displayEn"])
        )
        if ch.death_game_seconds:
            lines.append(
                "- {}：{}".format("卒" if not en else "Died", clock_labels(int(ch.death_game_seconds))["display" if not en else "displayEn"])
            )
        if ident:
            lines.append("- {}：{} / {}".format("籍贯" if not en else "Home", ident.home_town, ident.father_name or "—"))

        scenes = list(
            (
                await session.execute(
                    select(models.Scene)
                    .where(models.Scene.character_id == ch.id)
                    .order_by(models.Scene.game_seconds)
                )
            )
            .scalars()
            .all()
        )
        lines.append("")
        lines.append("### {}（{}）".format("场景" if not en else "Scenes", len(scenes)))
        for sc in scenes:
            stamp = clock_labels(int(sc.game_seconds or 0))["display" if not en else "displayEn"]
            lines.append("")
            lines.append("#### {} · {}".format(stamp, sc.place_label or ""))
            if sc.command_text:
                lines.append("> {}：{}".format("行止" if not en else "Action", sc.command_text))
            for b in sc.blocks or []:
                for paragraph in _block_text(b):
                    lines.append("")
                    lines.append(paragraph)

        events = list(
            (
                await session.execute(
                    select(models.Event)
                    .where(models.Event.character_id == ch.id)
                    .order_by(models.Event.game_seconds)
                )
            )
            .scalars()
            .all()
        )
        lines.append("")
        lines.append("### {}（{}）".format("历事" if not en else "Events", len(events)))
        for ev in events:
            stamp = clock_labels(int(ev.game_seconds or 0))["display" if not en else "displayEn"]
            payload = dict(ev.payload or {})
            summary = payload.get("text") or payload.get("title") or ev.type
            lines.append("- {} · {}：{}".format(stamp, ev.type, str(summary)[:160]))

        memories = list(
            (
                await session.execute(
                    select(models.Memory)
                    .where(models.Memory.character_id == ch.id)
                    .order_by(models.Memory.game_seconds)
                )
            )
            .scalars()
            .all()
        )
        lines.append("")
        lines.append("### {}（{}）".format("宿忆" if not en else "Memories", len(memories)))
        for m in memories:
            lines.append("- [{}] {}".format(round(float(m.clarity or 0), 2), m.summary))

    lines.append("")
    lines.append("---")
    lines.append("《人间》宿忆导出 · {}".format("Mortal World Memory Archive" if en else "人间"))
    return "\n".join(lines)


@router.get("/v1/memory/export")
async def export_memory(
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
    format: str = Query(default="md", pattern="^(md|json)$"),
) -> Response:
    if format == "json":
        import json

        text = await _export_markdown(session, char, locale)
        body = json.dumps({"format": "md", "content": text}, ensure_ascii=False, indent=2)
        media = "application/json; charset=utf-8"
        filename = "renjian-memory.json"
    else:
        body = await _export_markdown(session, char, locale)
        media = "text/markdown; charset=utf-8"
        filename = "renjian-memory.md"
    return Response(
        content=body.encode("utf-8"),
        media_type=media,
        headers={"Content-Disposition": 'attachment; filename="{}"'.format(filename)},
    )


class MemorySealIn(BaseModel):
    sealed: bool = True
    locale: str = "zh"


@router.get("/v1/memory/{memory_id}")
async def memory_detail(
    memory_id: str,
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    m = await session.get(models.Memory, memory_id)
    if m is None or m.character_id != char.id:
        raise HTTPException(status_code=404, detail="查无此忆")
    return {
        "memoryId": m.id,
        "summary": m.summary,
        "kind": m.kind,
        "clarity": round(float(m.clarity or 0), 3),
        "sealState": m.seal_state,
        "gameSeconds": int(m.game_seconds or 0),
        "label": clock_labels(int(m.game_seconds or 0))["display" if locale != "en" else "displayEn"],
    }


@router.post("/v1/memory/{memory_id}/seal")
async def seal_memory(
    memory_id: str,
    body: MemorySealIn,
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    m = await session.get(models.Memory, memory_id)
    if m is None or m.character_id != char.id:
        raise HTTPException(status_code=404, detail="查无此忆")
    if m.kind not in ("this_life", "past_life"):
        raise HTTPException(status_code=409, detail="此忆不可封")
    m.seal_state = "sealed" if body.sealed else "fresh"
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="memory", source_id=m.id, code="memory.seal", domain="inner", zh="你{}了一段记忆：{}".format("封存" if body.sealed else "解封", (m.summary or "")[:120]), en="You sealed or unsealed a memory.", severity=0.15, due_in_days=5, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return {"memoryId": m.id, "sealState": m.seal_state}
