"""一命一史 · 纪元赛季。

一季一个历史时空：新角色绑定赛季；角色死亡后入《生命档案》；
在 one_life 模式下，同一赛季内不得原地重生，必须等下一纪元。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .config import settings
from .repositories import new_id

ERA_TITLES = {
    "pre_qin": ("成康之世", "The Chengkang Age"),
    "han_wei": ("汉魏之际", "Han–Wei"),
    "tang_song": ("唐宋之间", "Tang–Song"),
    "ming_qing": ("明清易代", "Ming–Qing"),
    "modern": ("近代", "Modern"),
}

# 世界末日（含端点）：民国止于 2995，之后无剧本年。
WORLD_END_GY = models.WORLD_END_GY


def _season_end(start_gy: int) -> int:
    """赛季终点（含端点），封顶于世界末日，避免 end_game_year 越界。"""
    return min(int(start_gy) + int(settings.season_game_years) - 1, WORLD_END_GY)


async def _active(session: AsyncSession) -> Optional[models.Season]:
    return (
        await session.execute(
            select(models.Season)
            .where(models.Season.state.in_(["active", "ending"]))
            .order_by(models.Season.index.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def active_or_none(session: AsyncSession) -> Optional[models.Season]:
    """当前活跃纪元；不存在时不创建。"""
    return await _active(session)


def label_of(season: Optional[models.Season], locale: str) -> Dict[str, str]:
    """纪元的叙事标签（标题/纪年标签），供 FactPack 使用。"""
    if season is None:
        return {}
    zh = str(locale) != "en"
    return {
        "title": str((season.title_zh if zh else season.title_en) or season.title_zh or ""),
        "era": str(season.era_tag or ""),
        "index": str(season.index or ""),
    }


async def current(session: AsyncSession, *, game_year: int = 0) -> models.Season:
    """获取/创建当前赛季；过期则封存并开启下一纪元。"""
    season = await _active(session)
    now = datetime.now(timezone.utc)
    if season is not None and season.end_real_ts is not None:
        end = season.end_real_ts
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        if now >= end:
            season.state = "ended"
            season = None
    if season is None:
        last = (
            await session.execute(select(models.Season).order_by(models.Season.index.desc()).limit(1))
        ).scalar_one_or_none()
        idx = int(last.index or 0) + 1 if last is not None else 1
        # 第一赛季从西周元年（gy0）开始；后续纪元接上一纪元终点（端点含端点，故 +1 避免边界年双属）。
        start_gy = int(last.end_game_year) + 1 if last is not None else 0
        era_tag = "pre_qin"
        try:
            from .stages import module_for

            era_tag = str(module_for(start_gy).get("eraTag") or era_tag)
        except Exception:
            pass
        title_zh, title_en = ERA_TITLES.get(era_tag, ("纪元", "An Era"))
        season = models.Season(
            id=new_id("sn"),
            index=idx,
            code="era_{:04d}".format(idx),
            title_zh="第{}纪元·{}".format(idx, title_zh),
            title_en="Era {} · {}".format(idx, title_en),
            era_tag=era_tag,
            start_game_year=start_gy,
            end_game_year=_season_end(start_gy),
            start_real_ts=now,
            end_real_ts=now + timedelta(days=int(settings.season_length_days)),
            state="active",
            config={
                "one_life": bool(settings.season_one_life),
                "lengthDays": int(settings.season_length_days),
                "gameYears": int(settings.season_game_years),
                "windowCount": int(settings.season_window_count),
                "firstFree": bool(settings.first_season_free),
            },
        )
        session.add(season)
        await session.flush()
    await ensure_windows(session, season)
    return season


async def register_character(
    session: AsyncSession,
    *,
    season: Optional[models.Season],
    char: models.Character,
    player: models.Player,
    mode: str = "season",
    one_life: Optional[bool] = None,
) -> Optional[models.SeasonCharacter]:
    if season is None or not settings.season_mode:
        return None
    row = (
        await session.execute(
            select(models.SeasonCharacter).where(models.SeasonCharacter.character_id == char.id)
        )
    ).scalar_one_or_none()
    if row is not None:
        return row
    char.season_id = season.id
    await session.flush()
    row = models.SeasonCharacter(
        id=new_id("sc"),
        season_id=season.id,
        character_id=char.id,
        player_id=player.id,
        soul_id=char.soul_id,
        mode=mode,
        one_life=bool(settings.season_one_life if one_life is None else one_life),
    )
    session.add(row)
    await session.flush()
    return row


async def ensure_for_character(
    session: AsyncSession,
    *,
    season: models.Season,
    char: models.Character,
    player: models.Player,
) -> Optional[models.SeasonCharacter]:
    """老角色也纳入当前纪元；新角色由降生/转世注册。"""
    return await register_character(
        session, season=season, char=char, player=player, mode="season",
        one_life=bool(settings.season_one_life),
    )


async def character_season(session: AsyncSession, char: models.Character) -> Optional[models.Season]:
    row = (
        await session.execute(
            select(models.SeasonCharacter).where(models.SeasonCharacter.character_id == char.id).limit(1)
        )
    ).scalar_one_or_none()
    if row is None:
        return await session.get(models.Season, char.season_id) if char.season_id else None
    return await session.get(models.Season, row.season_id)


async def block_rebirth(session: AsyncSession, last: models.Character) -> Optional[Dict[str, str]]:
    """一命制：同赛季角色已死，不允许同季重生。返回阻断说明或 None。"""
    if not (settings.season_mode and settings.season_one_life):
        return None
    row = (
        await session.execute(
            select(models.SeasonCharacter).where(models.SeasonCharacter.character_id == last.id).limit(1)
        )
    ).scalar_one_or_none()
    if row is None or not row.one_life:
        return None
    season = await session.get(models.Season, row.season_id)
    if season is None or season.state == "ended":
        return None
    return {
        "seasonId": season.id,
        "title": season.title_zh,
        "titleEn": season.title_en,
        "index": int(season.index),
        "state": season.state,
        "reason": "此身已入史。本纪元内不能重生；请等纪元结束，或在史册中查看这一生。",
        "reasonEn": "This life has entered the archive. Rebirth waits for the next era; read this life in the chronicle.",
    }


async def mark_dead(session: AsyncSession, char: models.Character) -> None:
    row = (
        await session.execute(
            select(models.SeasonCharacter).where(models.SeasonCharacter.character_id == char.id).limit(1)
        )
    ).scalar_one_or_none()
    if row is not None and row.ended_at is None:
        row.ended_at = models.utcnow()


def phase_of(season: models.Season, now: Optional[datetime] = None) -> Dict[str, Any]:
    """90 天四段：开卷/谢幕前/封卷/重启。"""
    now = now or datetime.now(timezone.utc)
    start = season.start_real_ts
    end = season.end_real_ts
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    total = max(1.0, (end - start).total_seconds())
    ratio = max(0.0, min(1.0, (now - start).total_seconds() / total))
    if now >= end:
        phase = "reset"
    elif ratio >= 0.94:
        phase = "archive"
    elif ratio >= 0.90:
        phase = "finale"
    else:
        phase = "playing"
    labels = {
        "playing": ("开卷", "In play"),
        "finale": ("谢幕前", "Finale"),
        "archive": ("封卷", "Archive"),
        "reset": ("重启", "Reset"),
    }
    zh, en = labels[phase]
    return {"phase": phase, "phaseZh": zh, "phaseEn": en, "progress": round(ratio, 4)}


async def ensure_windows(session: AsyncSession, season: models.Season) -> list:
    """按 20 个窗口切分赛季；每窗默认 4.5 现实日。"""
    rows = list(
        (
            await session.execute(
                select(models.SeasonWindow)
                .where(models.SeasonWindow.season_id == season.id)
                .order_by(models.SeasonWindow.window_index)
            )
        ).scalars().all()
    )
    if rows:
        return rows
    count = max(1, int((season.config or {}).get("windowCount") or settings.season_window_count))
    start = season.start_real_ts
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    end = season.end_real_ts
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    total_seconds = max(1.0, (end - start).total_seconds())
    span = total_seconds / count
    gy_span = (int(season.end_game_year) - int(season.start_game_year) + 1) / count
    now = datetime.now(timezone.utc)
    made = []
    for i in range(1, count + 1):
        ws = start + timedelta(seconds=span * (i - 1))
        we = start + timedelta(seconds=span * i)
        state = "active" if ws <= now < we else ("ended" if we <= now else "pending")
        if state == "active" and any(r.state == "active" for r in made):
            state = "pending"
        gy_start = int(season.start_game_year + gy_span * (i - 1))
        gy_end = int(season.end_game_year) if i == count else int(season.start_game_year + gy_span * i) - 1
        row = models.SeasonWindow(
            id=new_id("sw"), season_id=season.id, window_index=i,
            start_real_ts=ws, end_real_ts=we,
            start_game_year=gy_start,
            end_game_year=gy_end,
            state=state,
        )
        session.add(row)
        made.append(row)
    await session.flush()
    return made


async def windows(session: AsyncSession, season: models.Season) -> list:
    return await ensure_windows(session, season)


async def shift_window(session: AsyncSession, season: models.Season, direction: str) -> Optional[models.SeasonWindow]:
    """管理员手动推进/回滚一个 20 窗口（P0 dry-run 控制）。"""
    rows = await ensure_windows(session, season)
    rows = sorted(rows, key=lambda r: int(r.window_index))
    active = next((r for r in rows if r.state == "active"), None)
    if direction == "advance":
        if active is None:
            nxt = next((r for r in rows if r.state == "pending"), None)
            if nxt is None:
                return None
            nxt.state = "active"
            await session.flush()
            return nxt
        active.state = "ended"
        nxt = next((r for r in rows if r.window_index > active.window_index), None)
        if nxt is not None:
            nxt.state = "active"
        await session.flush()
        return nxt
    if direction == "rollback":
        if active is None:
            return None
        prev = next((r for r in reversed(rows) if r.window_index < active.window_index), None)
        active.state = "pending"
        if prev is not None:
            prev.state = "active"
        await session.flush()
        return prev
    raise ValueError("BAD_DIRECTION")


def summary(season: models.Season) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    end = season.end_real_ts
    if end is not None and end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    days_left = max(0, int((end - now).total_seconds() // 86400)) if end is not None else 0
    return {
        "seasonId": season.id,
        "index": int(season.index),
        "code": season.code,
        "title": season.title_zh,
        "titleEn": season.title_en,
        "eraTag": season.era_tag,
        "startGameYear": int(season.start_game_year),
        "endGameYear": int(season.end_game_year),
        "state": season.state,
        "oneLife": bool((season.config or {}).get("one_life", settings.season_one_life)),
        "daysLeft": days_left,
        "lengthDays": int((season.config or {}).get("lengthDays", settings.season_length_days)),
        "gameYears": int((season.config or {}).get("gameYears", settings.season_game_years)),
        "windowCount": int((season.config or {}).get("windowCount", settings.season_window_count)),
        "firstFree": bool((season.config or {}).get("firstFree", settings.first_season_free)),
        **phase_of(season),
    }


__all__ = ["current", "register_character", "ensure_for_character", "character_season", "block_rebirth", "mark_dead", "summary", "ensure_windows", "windows", "shift_window"]
