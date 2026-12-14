"""全服当前阶段：纪元/朝代模块/历史阶段（首版阶段表）。"""

from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, stages
from . import clock_labels, game_seconds_now, get_db

router = APIRouter(tags=["stage"])


@router.get("/v1/stage")
async def current_stage() -> dict:
    gs = game_seconds_now()
    labels = clock_labels(gs)
    year = int(labels["gameYear"])
    from jiazu_kernel.calendar import era_tag_of

    data = stages.current(year, labels.get("yearLabel", ""), era_tag_of(gs))
    data["gameSeconds"] = gs
    data["remainingGameYears"] = max(0, int(data["endYear"]) - year + 1)
    bounds = stages.STAGE_BOUNDS.get(data.get("moduleId")) or []
    if data.get("stageIndex", -1) >= 0 and data["stageIndex"] < len(bounds):
        data["stageStartYear"], data["stageEndYear"] = bounds[data["stageIndex"]][1], bounds[data["stageIndex"]][2]
    else:
        data["stageStartYear"], data["stageEndYear"] = data.get("startYear", year), data.get("endYear", year)
    from jiazu_kernel.calendar import four_layer_label

    layers = four_layer_label(gs, "zh")
    layers_en = four_layer_label(gs, "en")
    data["era"] = layers["era"]
    data["reign"] = layers["reign"]
    data["reignVerified"] = layers["reignVerified"]
    data["calendarYear"] = year - 1046
    data["fourLayer"] = {
        "era": layers["era"], "dynasty": layers["dynasty"],
        "stage": data.get("stage"), "reign": layers["reign"],
        "eraEn": layers_en["era"], "dynastyEn": layers_en["dynasty"],
        "stageEn": data.get("dynasty"), "reignEn": layers_en["reign"],
    }
    stage_part = data.get("stage") if data.get("stage") != "待考" else ""
    data["clockLabel"] = "·".join([x for x in (data.get("dynasty"), stage_part, layers["reign"]) if x])
    data["clockLabelEn"] = " · ".join([x for x in (layers_en.get("dynasty"), layers_en.get("reign")) if x])
    return data


@router.get("/v1/timeline")
async def timeline(game_year: Optional[int] = Query(default=None), session: AsyncSession = Depends(get_db)) -> dict:
    """四层时间 + 当年事件：纪元/朝代/阶段/年号纪年。"""
    from jiazu_kernel.calendar import GAME_SECONDS_PER_GAME_YEAR, four_layer_label
    from jiazu_kernel.parallel_reigns import parallel_for_year

    gs = game_seconds_now() if game_year is None else int(game_year) * GAME_SECONDS_PER_GAME_YEAR
    labels = clock_labels(gs)
    year = int(labels["gameYear"])
    data = stages.current(year, labels.get("yearLabel", ""), "")
    layers = four_layer_label(gs, "zh")
    layers_en = four_layer_label(gs, "en")
    events = list((await session.execute(select(models.WorldEvent).where(models.WorldEvent.game_year == year).order_by(models.WorldEvent.game_year))).scalars().all())
    historical = list((await session.execute(select(models.ScriptedEvent).where(models.ScriptedEvent.game_year == year).limit(50))).scalars().all())
    return {
        "year": year, "calendarYear": year - 1046,
        "era": layers["era"], "dynasty": layers["dynasty"], "stage": data.get("stage"),
        "stageProvisional": data.get("provisional"), "reign": layers["reign"],
        "reignVerified": layers["reignVerified"],
        "parallelReigns": parallel_for_year(year),
        "date": labels.get("display"), "dateEn": labels.get("displayEn"),
        "events": [{"id": e.id, "kind": e.kind, "titleZh": e.title_zh, "titleEn": e.title_en,
                    "summaryZh": e.summary_zh, "summaryEn": e.summary_en} for e in events],
        "historicalEvents": [{"id": e.id, "kind": e.kind, "titleZh": e.title_zh, "titleEn": e.title_en} for e in historical],
    }
