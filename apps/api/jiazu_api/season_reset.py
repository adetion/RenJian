"""P0 第一赛季重置：归档旧数据，开启 gy0 第一赛季，可回滚。

这是一个显式的管理员操作，不对玩家路由暴露。
- 不删除任何旧数据；
- 所有旧角色/档案/个人卷指向 archive season；
- 写入 season_reset_logs，rollback 可恢复。
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, season as season_mod, worldclock
from .config import settings
from .repositories import new_id

ARCHIVE_SEASON_ID = "sn_archive_0"


async def plan(session: AsyncSession) -> Dict[str, Any]:
    seasons = list((await session.execute(select(models.Season).order_by(models.Season.index))).scalars().all())
    chars = int((await session.execute(select(func.count()).select_from(models.Character))).scalar_one() or 0)
    archives = int((await session.execute(select(func.count()).select_from(models.LifeArchive))).scalar_one() or 0)
    world = await session.get(models.WorldState, "world")
    return {
        "seasons": [{"index": int(s.index), "code": s.code, "state": s.state} for s in seasons],
        "characters": chars,
        "lifeArchives": archives,
        "worldBaseGameSeconds": int(world.base_game_seconds) if world else None,
        "target": {"startGameYear": 0, "endGameYear": int(settings.season_game_years), "windowCount": int(settings.season_window_count), "oneLife": False},
        "willNotDelete": True,
    }


async def _archive_season(session: AsyncSession) -> models.Season:
    row = await session.get(models.Season, ARCHIVE_SEASON_ID)
    if row is not None:
        return row
    now = datetime.now(timezone.utc)
    row = models.Season(
        id=ARCHIVE_SEASON_ID, index=0, code="era_0000",
        title_zh="归档纪元", title_en="Archived Eras",
        era_tag="archive", start_game_year=0, end_game_year=0,
        start_real_ts=now, end_real_ts=now, state="archived",
        config={"archive": True, "one_life": False},
    )
    session.add(row)
    await session.flush()
    return row


async def apply_reset(session: AsyncSession) -> Dict[str, Any]:
    """执行一次可回滚重置。调用方负责先做数据库备份。"""
    archive = await _archive_season(session)
    seasons = list((await session.execute(select(models.Season).order_by(models.Season.index))).scalars().all())
    chars = list((await session.execute(select(models.Character))).scalars().all())
    archives = list((await session.execute(select(models.LifeArchive))).scalars().all())
    volumes = list((await session.execute(select(models.LifeVolume))).scalars().all())
    scs = list((await session.execute(select(models.SeasonCharacter))).scalars().all())
    world = await session.get(models.WorldState, "world")
    previous = {
        "seasons": [{"id": s.id, "index": int(s.index), "state": s.state} for s in seasons],
        "characters": {c.id: c.season_id for c in chars},
        "archives": {a.id: a.season_id for a in archives},
        "volumes": {v.id: v.season_id for v in volumes},
        "seasonCharacters": {x.id: x.ended_at.isoformat() if x.ended_at else None for x in scs},
        "world": {"baseGameSeconds": int(world.base_game_seconds), "baseRealTs": world.base_real_ts.isoformat(), "clockGeneration": int(world.clock_generation or 1), "volumeId": world.volume_id} if world else None,
    }
    # 旧纪元停止；旧角色/档案/卷进入归档纪元，不删除。
    for s in seasons:
        if s.id != archive.id and s.state in ("active", "ending"):
            s.state = "ended"
    for c in chars:
        c.season_id = archive.id
    for a in archives:
        a.season_id = archive.id
    for v in volumes:
        v.season_id = archive.id
    for x in scs:
        if x.ended_at is None:
            x.ended_at = models.utcnow()
    # 新第一赛季：gy0 → gy3000，90 天，20 窗口；one_life 由 settings.season_one_life 决定（默认 false，可灰度开启）。
    last_idx = max([int(s.index) for s in seasons if int(s.index) > 0] or [0])
    new_index = last_idx + 1
    now = datetime.now(timezone.utc)
    new = models.Season(
        id=new_id("sn"), index=new_index, code="era_{:04d}".format(new_index),
        title_zh="第{}纪元·西周元年".format(new_index), title_en="Era {} · First Year of Zhou".format(new_index),
        era_tag="pre_qin", start_game_year=0, end_game_year=season_mod._season_end(0),
        start_real_ts=now, end_real_ts=now + timedelta(days=int(settings.season_length_days)),
        state="active",
        config={"one_life": bool(settings.season_one_life), "lengthDays": int(settings.season_length_days), "gameYears": int(settings.season_game_years), "windowCount": int(settings.season_window_count), "firstFree": bool(settings.first_season_free)},
    )
    session.add(new)
    await session.flush()
    await season_mod.ensure_windows(session, new)
    if world is None:
        world = models.WorldState(id="world", base_game_seconds=0, base_real_ts=now, clock_generation=1)
        session.add(world)
    else:
        world.base_game_seconds = 0
        world.base_real_ts = now
        world.clock_generation = int(world.clock_generation or 1) + 1
    worldclock.configure(0, now, generation=int(world.clock_generation or 1), volume_id=world.volume_id)
    log = models.SeasonResetLog(
        id=new_id("srl"), status="applied", archive_season_id=archive.id,
        new_season_id=new.id, previous=previous,
    )
    session.add(log)
    await session.flush()
    await session.commit()
    return {"resetLogId": log.id, "newSeasonId": new.id, "newSeasonIndex": new_index, "archiveSeasonId": archive.id, "archivedCharacters": len(chars), "archivedLives": len(archives)}


async def rollback(session: AsyncSession, reset_log_id: str) -> Dict[str, Any]:
    log = await session.get(models.SeasonResetLog, reset_log_id)
    if log is None or log.status != "applied":
        raise ValueError("NO_ACTIVE_RESET")
    prev = dict(log.previous or {})
    # 新赛季不删除，只标记 rolled_back；旧数据恢复绑定与状态。
    new = await session.get(models.Season, log.new_season_id) if log.new_season_id else None
    if new is not None:
        new.state = "rolled_back"
    for item in prev.get("seasons") or []:
        row = await session.get(models.Season, item["id"])
        if row is not None:
            row.state = item["state"]
    for cid, sid in (prev.get("characters") or {}).items():
        row = await session.get(models.Character, cid)
        if row is not None:
            row.season_id = sid
    for aid, sid in (prev.get("archives") or {}).items():
        row = await session.get(models.LifeArchive, aid)
        if row is not None:
            row.season_id = sid
    for vid, sid in (prev.get("volumes") or {}).items():
        row = await session.get(models.LifeVolume, vid)
        if row is not None:
            row.season_id = sid
    for scid, ended in (prev.get("seasonCharacters") or {}).items():
        row = await session.get(models.SeasonCharacter, scid)
        if row is not None:
            row.ended_at = datetime.fromisoformat(ended) if ended else None
    wprev = prev.get("world")
    if wprev:
        world = await session.get(models.WorldState, "world")
        if world is not None:
            world.base_game_seconds = int(wprev.get("baseGameSeconds") or 0)
            try:
                world.base_real_ts = datetime.fromisoformat(wprev.get("baseRealTs"))
            except Exception:
                world.base_real_ts = models.utcnow()
            world.clock_generation = int(wprev.get("clockGeneration") or 1)
            world.volume_id = wprev.get("volumeId")
            worldclock.configure(world.base_game_seconds, world.base_real_ts, generation=world.clock_generation, volume_id=world.volume_id)
    log.status = "rolled_back"
    log.rolled_back_at = models.utcnow()
    await session.commit()
    return {"resetLogId": log.id, "status": "rolled_back"}
