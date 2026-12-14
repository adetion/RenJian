"""纪元/生命档案 API：一命一史的公开入口。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import life_archive, models, season as season_mod
from ..config import settings
from . import current_player, game_seconds_now, get_db

router = APIRouter(tags=["season"])


@router.get("/v1/season")
async def current_season(session: AsyncSession = Depends(get_db)) -> dict:
    gs = game_seconds_now()
    row = await season_mod.current(session, game_year=int(gs // 31_556_952))
    await session.commit()
    total = int((await session.execute(select(func.count()).select_from(models.SeasonCharacter))).scalar_one() or 0)
    archived = int((await session.execute(select(func.count()).select_from(models.LifeArchive))).scalar_one() or 0)
    payload = season_mod.summary(row)
    win_rows = await season_mod.windows(session, row)
    now = datetime.now(timezone.utc)
    current_win = None
    for w in win_rows:
        start = w.start_real_ts if w.start_real_ts.tzinfo else w.start_real_ts.replace(tzinfo=timezone.utc)
        end = w.end_real_ts if w.end_real_ts.tzinfo else w.end_real_ts.replace(tzinfo=timezone.utc)
        if start <= now < end:
            current_win = w
            break
    payload.update({
        "characters": total, "archivedLives": archived, "gameSeconds": int(gs),
        "currentWindow": (
            {"windowIndex": int(current_win.window_index), "state": current_win.state,
             "startGameYear": int(current_win.start_game_year), "endGameYear": int(current_win.end_game_year),
             "startRealTs": current_win.start_real_ts.isoformat(), "endRealTs": current_win.end_real_ts.isoformat()}
            if current_win is not None else None
        ),
        "windows": [
            {"windowIndex": int(w.window_index), "state": w.state, "startGameYear": int(w.start_game_year), "endGameYear": int(w.end_game_year)}
            for w in win_rows
        ],
    })
    await session.commit()
    return payload


@router.post("/v1/season/windows/{direction}")
async def shift_season_window(
    direction: str,
    x_admin_token: str = Header(default="", alias="X-Admin-Token"),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无管理权限")
    if direction not in ("advance", "rollback"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="direction 只能是 advance/rollback")
    gs = game_seconds_now()
    row = await season_mod.current(session, game_year=int(gs // 31_556_952))
    result = await season_mod.shift_window(session, row, direction)
    await session.commit()
    return {"window": ({"windowIndex": int(result.window_index), "state": result.state} if result else None), "season": season_mod.summary(row)}


@router.get("/v1/season/identity-pool")
async def identity_pool(session: AsyncSession = Depends(get_db)) -> dict:
    from .. import identity_pool as pool_mod
    return await pool_mod.stats(session)


class RestartIn(BaseModel):
    backupConfirmed: bool = Field(default=False)


@router.post("/v1/season/restart")
async def restart_season(
    body: RestartIn,
    x_admin_token: str = Header(default="", alias="X-Admin-Token"),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """管理员谢幕/重启执行器；必须声明已备份。"""
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无管理权限")
    if not body.backupConfirmed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="必须确认已备份：backupConfirmed=true")
    from .. import season_reset
    result = await season_reset.apply_reset(session)
    return result


@router.get("/v1/lives")
async def public_lives(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db),
) -> dict:
    rows = await life_archive.list_public(session, limit=limit, offset=offset)
    return {"count": len(rows), "lives": [life_archive.payload(a) for a in rows]}


@router.get("/v1/lives/{archive_id}")
async def public_life(archive_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    row = await session.get(models.LifeArchive, archive_id)
    from fastapi import HTTPException, status

    if row is None or row.visibility != "public":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此列传不在公共史册中")
    return life_archive.payload(row)


@router.get("/v1/lives/mine/current")
async def my_life_archive(
    player: models.Player = Depends(current_player),
    session: AsyncSession = Depends(get_db),
) -> dict:
    from ..repositories import CharacterRepo

    char = await CharacterRepo(session).get_by_player(player.id)
    if char is None:
        return {"archive": None}
    row = (
        await session.execute(select(models.LifeArchive).where(models.LifeArchive.character_id == char.id))
    ).scalar_one_or_none()
    return {"archive": life_archive.payload(row) if row else None, "characterId": char.id, "lifeState": char.life_state}


@router.get("/v1/era/{season_id}")
async def era_page(season_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    """纪元表彰页：本纪元公共列传 + 乡贤记述（只增、定性、不排名）。"""
    from fastapi import HTTPException, status

    row = await session.get(models.Season, season_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="没有这个纪元")
    archives = list(
        (
            await session.execute(
                select(models.LifeArchive)
                .where(models.LifeArchive.season_id == season_id, models.LifeArchive.visibility == "public")
                .order_by(models.LifeArchive.created_at.desc())
                .limit(100)
            )
        )
        .scalars()
        .all()
    )
    worthies = list(
        (
            await session.execute(
                select(models.HonorRecord)
                .where(models.HonorRecord.scope == "locality", models.HonorRecord.era_tag == row.era_tag)
                .order_by(models.HonorRecord.created_at.asc())
                .limit(60)
            )
        )
        .scalars()
        .all()
    )
    return {
        "season": season_mod.summary(row),
        "lives": [life_archive.payload(a) for a in archives],
        "worthies": [
            {"honorId": w.id, "title": w.title, "text": w.text, "placeId": w.place_id, "witness": w.witness}
            for w in worthies
        ],
    }
