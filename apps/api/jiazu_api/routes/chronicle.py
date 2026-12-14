"""史册类接口：/v1/chronicle（这一世的私人年表）与 /v1/volumes（卷）。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, repositories
from . import clock_labels, game_seconds_now, get_db, require_any_character

router = APIRouter(tags=["chronicle"])


@router.get("/v1/chronicle")
async def chronicle(
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
    year: Optional[int] = Query(default=None, ge=0, le=4000, description="世界历游戏年；缺省=全部"),
    limit: int = Query(default=60, ge=1, le=200),
) -> dict:
    scene_repo = repositories.SceneRepo(session)
    events = await scene_repo.list_events(char.id, limit=limit)
    scenes = await scene_repo.list_scenes(char.id, limit=min(limit, 30))

    def year_of(gs: int) -> int:
        return int(int(gs or 0) // 31_556_952)

    entries: List[Dict[str, Any]] = []
    for e in events:
        gy = year_of(int(e.game_seconds or 0))
        if year is not None and gy != year:
            continue
        entries.append(
            {
                "eventId": e.id,
                "type": e.type,
                "gameYear": gy,
                "gameSeconds": e.game_seconds,
                "label": clock_labels(int(e.game_seconds or 0))["display"],
                "payload": dict(e.payload or {}),
            }
        )
    scene_entries: List[Dict[str, Any]] = []
    for s in scenes:
        gy = year_of(int(s.game_seconds or 0))
        if year is not None and gy != year:
            continue
        scene_entries.append(
            {
                "sceneId": s.id,
                "kind": s.kind,
                "gameYear": gy,
                "gameSeconds": s.game_seconds,
                "label": clock_labels(int(s.game_seconds or 0))["display"],
                "placeLabel": s.place_label,
                "excerpt": _excerpt(s.blocks),
            }
        )
    try:
        from sqlalchemy import select

        rows = list(
            (
                await session.execute(
                    select(models.ChronicleEntry)
                    .where(
                        (models.ChronicleEntry.character_id == char.id)
                        | (models.ChronicleEntry.scope == "locality")
                    )
                    .order_by(models.ChronicleEntry.created_at.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        lore_entries = [{"id": r.id, "scope": r.scope, "title": r.title, "body": r.body, "gameYear": r.game_year} for r in rows]
    except Exception:
        lore_entries = []
    try:
        from .. import chronicle_digest

        digest = await chronicle_digest.build_digest(session, char, game_seconds_now(), "zh")
    except Exception:
        digest = {}
    return {
        "characterId": char.id,
        "year": year,
        "digest": digest,
        "generatedAt": game_seconds_now(),
        "eventCount": len(entries),
        "sceneCount": len(scene_entries),
        "events": entries,
        "scenes": scene_entries,
        "loreEntries": lore_entries,
        "note": "私人年表；《人间纪》正史（C6 刚性史实）由史官子系统在 P1 生成。",
    }


def _excerpt(blocks: Any) -> str:
    for blk in list(blocks or []):
        body = (blk or {}).get("body") or []
        if body:
            return str(body[0].get("text", ""))[:80]
    return ""


@router.get("/v1/volumes")
async def volumes(session: AsyncSession = Depends(get_db)) -> dict:
    repo = repositories.VolumeRepo(session)
    vols = await repo.list_all()
    current = await repo.current()
    return {
        "current": (
            {
                "volumeId": current.id,
                "seq": current.seq,
                "titleZh": current.title_zh,
                "titleEn": current.title_en,
                "state": current.state,
                "eraLabel": current.era_label,
                "startGameYear": current.start_game_year,
                "endGameYear": current.end_game_year,
            }
            if current is not None
            else None
        ),
        "volumes": [
            {
                "volumeId": v.id,
                "seq": v.seq,
                "titleZh": v.title_zh,
                "titleEn": v.title_en,
                "state": v.state,
                "eraLabel": v.era_label,
                "startGameYear": v.start_game_year,
                "endGameYear": v.end_game_year,
                "isCurrent": bool(current is not None and v.id == current.id),
            }
            for v in vols
        ],
    }


@router.get("/v1/chronicle/entries")
async def chronicle_entries(
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
    scope: Optional[str] = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
) -> dict:
    from sqlalchemy import select

    stmt = select(models.ChronicleEntry).order_by(models.ChronicleEntry.created_at.desc()).limit(limit)
    if scope:
        stmt = stmt.where(models.ChronicleEntry.scope == scope)
    else:
        stmt = stmt.where(
            (models.ChronicleEntry.scope == "locality")
            | (models.ChronicleEntry.character_id == char.id)
        )
    rows = list((await session.execute(stmt)).scalars().all())
    return {"entries": [{"id": r.id, "scope": r.scope, "title": r.title, "body": r.body, "placeId": r.place_id, "gameYear": r.game_year} for r in rows]}
