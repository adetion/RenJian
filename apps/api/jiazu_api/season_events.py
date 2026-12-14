"""90 天赛季世界事件：每个 20 窗口一件，所有玩家各自出一份力。

事件只取真实季节/制度中的公共事务（春耕、春社、夏潦、时疫、秋收、秋赋、冬赈、征役、驿路、市集），
不伪造具体历史事件，不改年表。
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from . import era_events, models, openworld, openworld_map, season as season_mod, stages
from .repositories import new_id

TEMPLATES = [
    ("spring_plough", "春耕", "开春下种，里中缺人缺牛；今年第一场雨来得早。", ["labor", "grain", "voice"]),
    ("spring_rite", "春社", "社日将至，里中要凑祭品、修社树。", ["grain", "labor", "voice"]),
    ("summer_flood", "夏潦", "入夏暴雨，渠口被冲开，低处的田正在进水。", ["labor", "grain", "wait"]),
    ("summer_fever", "时疫", "暑气重，里中病倒的人多了，药不够分。", ["medicine", "close", "pray"]),
    ("autumn_harvest", "秋收", "秋雨将至，里中几户的粟还在地里，人手不够。", ["labor", "grain", "self"]),
    ("autumn_levy", "秋赋", "秋收刚过，里正拿着赋册挨家走。", ["grain", "voice", "hide"]),
    ("winter_relief", "冬赈", "大雪压塌了几户草棚，里中要凑粮凑人。", ["grain", "labor", "wait"]),
    ("winter_corvee", "征役", "冬闲时节，县里来文要征人修路。", ["labor", "grain", "voice"]),
    ("post_road", "驿路", "驿路被雨水冲坏，公文与商旅都滞在路上。", ["labor", "grain", "voice"]),
    ("market_fair", "市集", "节令将至，市上人多了，里中要维持秩序与秤量。", ["labor", "grain", "voice"]),
]

CHOICE_LABEL = {
    "grain": ("出粮", "give grain"), "labor": ("出力", "give labour"),
    "medicine": ("施药", "give medicine"), "voice": ("去说理", "speak to the clerk"),
    "wait": ("再等等", "wait"), "close": ("闭户", "close the doors"),
    "pray": ("求巫祝", "ask the diviner"), "self": ("先顾自家", "look to one's own"),
    "hide": ("藏一点", "hide a little"),
}


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def payload(row: models.SeasonWorldEvent, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    return {
        "eventId": row.id,
        "seasonId": row.season_id,
        "windowIndex": int(row.window_index),
        "moduleId": row.module_id,
        "regionId": row.region_id,
        "kind": row.kind,
        "title": row.title,
        "body": row.body,
        "choices": [
            {"id": c.get("id"), "label": (c.get("labelEn") if en else c.get("label"))}
            for c in (row.choices or [])
        ],
        "status": row.status,
        "contributions": dict(row.contributions or {}),
        "contributionCount": len(row.contributions or {}),
        "result": row.result,
        "endsAt": _aware(row.ends_at).isoformat() if _aware(row.ends_at) else None,
    }


async def _current_window(session: AsyncSession, season: models.Season) -> Optional[models.SeasonWindow]:
    rows = await season_mod.windows(session, season)
    now = datetime.now(timezone.utc)
    for w in rows:
        start = _aware(w.start_real_ts)
        end = _aware(w.end_real_ts)
        if start and end and start <= now < end:
            return w
    return rows[0] if rows else None


async def ensure_event(session: AsyncSession, char: models.Character, game_seconds: int) -> Optional[models.SeasonWorldEvent]:
    season = await season_mod.active_or_none(session)
    if season is None:
        return None
    window = await _current_window(session, season)
    if window is None:
        return None
    row = (
        await session.execute(
            select(models.SeasonWorldEvent).where(
                models.SeasonWorldEvent.season_id == season.id,
                models.SeasonWorldEvent.window_index == int(window.window_index),
            )
        )
    ).scalar_one_or_none()
    if row is not None:
        return row
    module = stages.module_for(int(window.start_game_year))
    regions = openworld_map.module_regions(str(module["moduleId"]))
    region = regions[0] if regions else openworld_map.REGIONS["li_feng"]
    seed = int(hashlib.sha256("{}:{}:{}".format(season.id, window.window_index, module["moduleId"]).encode()).hexdigest()[:8], 16)
    templates = era_events.templates_for(str(module["moduleId"]))
    kind, title, body, choices = templates[seed % len(templates)]
    row = models.SeasonWorldEvent(
        id=new_id("swe"), season_id=season.id, window_index=int(window.window_index),
        module_id=str(module["moduleId"]), region_id=region["regionId"],
        kind=kind, title=title, body=body, status="open",
        starts_at=_aware(window.start_real_ts) or models.utcnow(),
        ends_at=_aware(window.end_real_ts) or models.utcnow(),
        choices=[{"id": c, "label": CHOICE_LABEL.get(c, (c, c))[0], "labelEn": CHOICE_LABEL.get(c, (c, c))[1]} for c in choices],
    )
    try:
        async with session.begin_nested():
            session.add(row)
            await session.flush()
    except IntegrityError:
        row = (
            await session.execute(
                select(models.SeasonWorldEvent).where(
                    models.SeasonWorldEvent.season_id == season.id,
                    models.SeasonWorldEvent.window_index == int(window.window_index),
                )
            )
        ).scalar_one()
    return row


async def contribute(
    session: AsyncSession, char: models.Character, event_id: str, choice: str, game_seconds: int
) -> Dict[str, Any]:
    row = await session.get(models.SeasonWorldEvent, event_id)
    if row is None or row.status != "open":
        raise ValueError("NO_EVENT")
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    allowed = {c.get("id") for c in (row.choices or [])}
    if choice not in allowed:
        raise ValueError("BAD_CHOICE")
    contributions = dict(row.contributions or {})
    if char.id in contributions:
        raise ValueError("ALREADY")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    if choice in ("grain", "medicine"):
        cost = 1.0
        if float(household.wealth_bei or 0.0) < cost:
            raise ValueError("NO_MONEY")
        household.wealth_bei = round(float(household.wealth_bei or 0.0) - cost, 2)
    contributions[char.id] = {"choice": choice, "name": char.name}
    row.contributions = contributions
    if len(contributions) >= 3:
        labels = [str(v.get("choice")) for v in contributions.values()]
        if labels.count("labor") >= 2 or labels.count("grain") >= 2:
            row.result = "众人把这件事办成了；里中与邻邑都得了好处。"
            effects_note = "success"
        elif labels.count("voice") >= 2:
            row.result = "话被递到了县里；事情没有全成，但有人记下了。"
            effects_note = "voice"
        else:
            row.result = "事情拖了过去；各有各的说法。"
            effects_note = "stalled"
        row.status = "resolved"
        row.resolved_at = models.utcnow()
        era = {"moduleId": row.module_id, "eraTag": ""}
        season_id = row.season_id
        await openworld.adjust_region_state(
            session, season_id=season_id, era=era, region_id=row.region_id,
            prosperity=0.03 if effects_note == "success" else 0.01,
            security=0.02 if effects_note == "success" else 0.0,
            mood=0.03 if effects_note == "success" else 0.0,
        )
        session.add(models.ChronicleEntry(
            id=new_id("ce"), scope="world", place_id=row.region_id, title="天下公事·{}".format(row.title),
            body=row.result, game_year=int(game_seconds // 31_556_952),
        ))
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="season.event.contribute",
        payload={"eventId": row.id, "choice": choice, "windowIndex": row.window_index},
        game_seconds=int(game_seconds),
    ))
    await session.flush()
    return {"event": payload(row), "message": "你为「{}」出了一份力。".format(row.title)}
