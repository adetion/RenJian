"""GET /v1/bootstrap：移动端首屏「一次拉齐」（08.10.6）。

返回世界钟（含双 rate 派生值）、当前卷、玩家角色摘要（可为 null）、UI 默认、locale。
前端不得硬编码时间参数（docs/16 §2.3）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, repositories
from ..config import settings
from . import (
    character_summary,
    clock_labels,
    current_player,
    game_seconds_now,
    get_db,
    scene_rate_gd_per_hour,
    world_rate_gd_per_second,
)

router = APIRouter(tags=["bootstrap"])

UI_DEFAULTS = {
    "lang": "zh",
    "theme": "paper",
    "fontFamily": "song",
    "fontScale": 1.0,
    "lineHeight": 1.6,
    "readingMode": "prose",
    "ttsEnabled": True,
    "reduceMotion": False,
    "highContrast": False,
    "commandMode": "both",
}

BOOKS = ["family", "relations", "chronicle", "memory"]


@router.get("/v1/bootstrap")
async def bootstrap(
    player: models.Player = Depends(current_player),
    session: AsyncSession = Depends(get_db),
) -> dict:
    from .. import timeline as timeline_mod

    gs = game_seconds_now()
    display_gs = gs

    try:
        from ..history_beats import tick as _tick_beats
        from ..history_beats import tick_world_events as _tick_world_events

        await _tick_beats(session, gs)
        await _tick_world_events(session, gs)
    except Exception:
        pass

    vol_repo = repositories.VolumeRepo(session)
    volume = await vol_repo.current()

    char_repo = repositories.CharacterRepo(session)
    char = await char_repo.get_by_player(player.id)
    causal_ctx = {}
    season_payload = None
    if char is not None:
        from ..lifeclock import ensure_current_age
        from ..history_engine import apply_due

        await ensure_current_age(session, char)
        display_gs = timeline_mod.scene_gs(char, gs)
        from .life import enforce_historical_death

        await enforce_historical_death(session, char, display_gs)
        await apply_due(session, char, display_gs)
        from .. import causality

        await causality.apply_due(session, char, display_gs)
        causal_ctx = await causality.context(session, char, display_gs)
    season_row = None
    try:
        from .. import season as season_mod

        season_row = await season_mod.current(session, game_year=int(display_gs // 31_556_952))
        if char is not None and settings.season_mode:
            await season_mod.ensure_for_character(session, season=season_row, char=char, player=player)
        season_payload = season_mod.summary(season_row)
    except Exception:
        season_payload = None
    await session.commit()
    labels = clock_labels(display_gs)
    char_summary = character_summary(char) if char is not None else None

    rate_per_sec = world_rate_gd_per_second()
    from .. import stages as stages_mod, locations as locations_mod

    stage_now = stages_mod.current(
        int(labels.get("gameYear") or 0), labels.get("yearLabel", ""), labels.get("eraTag", ""),
        era_id=str(season_row.code or "era_0001") if season_row is not None else "era_0001",
        era_name=str(season_row.title_zh or "第一纪元") if season_row is not None else "第一纪元",
    )
    stage_now["gameSeconds"] = display_gs
    stage_now["remainingGameYears"] = max(0, int(stage_now["endYear"]) - int(stage_now["year"]) + 1)
    try:
        from .. import era_economy, era_institutions
        economy_now = era_economy.for_module(str(stage_now.get("moduleId") or ""))
        institutions_now = era_institutions.module_institutions(str(stage_now.get("moduleId") or ""))
    except Exception:
        economy_now = {}
        institutions_now = {}
    return {
        "player": {
            "playerId": player.id,
            "name": player.name,
            "locale": player.locale,
            "device": player.device,
        },
        "worldClock": {
            "gameSeconds": display_gs,
            "gameYear": labels["gameYear"],
            "yearLabel": labels["yearLabel"],
            "yearLabelEn": labels["yearLabelEn"],
            "displayEn": labels["displayEn"],
            "month": labels["month"],
            "day": labels["day"],
            "hour": labels["hour"],
            "shichen": labels["shichen"],
            "display": labels["display"],
            "displayEn": labels["displayEn"],
            "generation": 1,
            # 双时钟（docs/16 §2）：世界历 ≈10.1456 gd/h；场景历 = 1 gd/h
            "rateWorldGdPerHour": round(rate_per_sec * 3600.0, 4),
            "rateSceneGdPerHour": scene_rate_gd_per_hour(),
            "realSecondsPerGameDay": round(1.0 / rate_per_sec, 2) if rate_per_sec > 0 else 0.0,
            "quotaRealHoursPerDay": 6.0,
        },
        "stage": stage_now,
        "economy": economy_now,
        "institutions": institutions_now,
        "volume": (
            {
                "volumeId": volume.id,
                "seq": volume.seq,
                "titleZh": volume.title_zh,
                "titleEn": volume.title_en,
                "state": volume.state,
                "eraLabel": volume.era_label,
                "startGameYear": volume.start_game_year,
                "endGameYear": volume.end_game_year,
                "inRange": int(volume.start_game_year) <= int(labels.get("gameYear") or 0) <= int(volume.end_game_year),
            }
            if volume is not None
            else None
        ),
        "character": char_summary,
        "season": season_payload,
        "causality": causal_ctx,
        "location": locations_mod.location_payload(char.location_id if char is not None else settings.default_location_id, player.locale or "zh"),
        "books": BOOKS,
        "ui": dict(UI_DEFAULTS, lang=player.locale or "zh"),
        "locale": player.locale or "zh",
        "features": {
            "firstSeasonFree": bool(settings.first_season_free),
            "shop": not bool(settings.first_season_free),
            "payment": not bool(settings.first_season_free),
        },
        "server": {
            "shardId": settings.shard_id,
            "mockLlm": settings.use_mock_llm,
            "defaultLocation": {
                "locationId": settings.default_location_id,
                "label": settings.default_location_label,
            },
        },
    }
