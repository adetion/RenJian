"""P1.28 世界况味：年景/天气/物价/卷，供前端与叙事引用。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import environment
from .. import market as market_mod
from .. import repositories
from . import game_seconds_now, get_db, request_locale

router = APIRouter(tags=["world"])


@router.get("/v1/world")
async def world(session: AsyncSession = Depends(get_db), locale: str = Depends(request_locale)) -> dict:
    from jiazu_kernel.calendar import dynasty_label, era_tag_of, season_label, year_label

    gs = game_seconds_now()
    volume = await repositories.VolumeRepo(session).current()
    weather = "雨" if environment.rain_now(gs) else "晴"
    return {
        "gameSeconds": gs,
        "yearLabel": year_label(gs, locale),
        "dynastyLabel": dynasty_label(gs, locale),
        "eraTag": era_tag_of(gs),
        "season": season_label(gs, locale),
        "weather": weather,
        "marketState": market_mod.harvest_label(gs),
        "priceFactor": market_mod.price_factor(gs),
        "yearLabelEn": year_label(gs, "en"),
        "dynastyLabelEn": dynasty_label(gs, "en"),
        "seasonEn": season_label(gs, "en"),
        "weatherEn": "Rain" if weather == "雨" else "Clear",
        "marketStateEn": market_mod.harvest_label_en(gs),
        "volume": (
            {
                "volumeId": volume.id, "seq": volume.seq, "titleZh": volume.title_zh,
                "titleEn": volume.title_en, "eraLabel": volume.era_label,
                "startGameYear": volume.start_game_year, "endGameYear": volume.end_game_year,
                "inRange": int(volume.start_game_year) <= int(gs // 31_556_952) <= int(volume.end_game_year),
            }
            if volume is not None
            else None
        ),
    }
