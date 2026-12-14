"""开放世界营生：按职业与时代做一件实事，产出粟/物/贝/名望。

不是点击就发的金币雨：有职业、年龄、地点、每日次数和区域状态限制。
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import era_craft, models, openworld, protocol, society
from .repositories import new_id

GS_DAY = 86_400

WORK_BY_OCCUPATION = {
    "nong": "farm",
    "gong": "craft",
    "shang": "peddle",
    "yi": "heal",
    "wu": "rite",
    "shi": "study",
    "li": "clerk",
    "jun": "drill",
    "yi_servant": "serve",
}

ACTION_META = {
    "farm": ("耕作", "Farm"),
    "craft": ("做工", "Craft"),
    "peddle": ("行贩", "Peddle"),
    "heal": ("行医", "Heal"),
    "rite": ("执礼", "Rite"),
    "study": ("治学", "Study"),
    "clerk": ("当差", "Clerk"),
    "drill": ("操练", "Drill"),
    "serve": ("服事", "Serve"),
}

ERA_ITEMS = {
    "pre_qin": ("陶罐", "clay jar", "tool"),
    "han_wei": ("木牍", "wooden tablet", "keepsake"),
    "tang_song": ("纸卷", "paper scroll", "keepsake"),
    "ming_qing": ("棉布", "cotton cloth", "cloth"),
    "modern": ("笔记本", "notebook", "tool"),
}


async def _day_start(session: AsyncSession, char: models.Character, gs: int) -> int:
    return int(gs // GS_DAY) * GS_DAY


async def _worked_today(session: AsyncSession, char: models.Character, gs: int) -> bool:
    start = await _day_start(session, char, gs)
    n = (
        await session.execute(
            select(func.count()).select_from(models.Event).where(
                models.Event.character_id == char.id,
                models.Event.type == "world.work",
                models.Event.game_seconds >= start,
            )
        )
    ).scalar_one()
    return int(n or 0) > 0


def _season_factor(gs: int) -> float:
    month = int(((gs % 31_556_952) / GS_DAY) // 30.44) + 1
    if month in (11, 12, 1):
        return 0.0
    if month in (2, 3):
        return 0.55
    if month in (4, 5, 6, 7):
        return 1.0
    return 0.75


async def work(session: AsyncSession, char: models.Character, activity: str, gs: int) -> Dict[str, Any]:
    wanted = str(activity or "").strip()
    if wanted not in ACTION_META:
        raise ValueError("BAD_ACTIVITY")
    if float(char.age_gy or 0.0) < 7.0:
        raise ValueError("TOO_YOUNG")
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    social = await protocol.social_state(session, char)
    rank = social.get("rank") or "commoner"
    occ = society.current_occupation(char, rank)
    if WORK_BY_OCCUPATION.get(occ) != wanted:
        raise ValueError("NOT_OCCUPATION")
    if await _worked_today(session, char, gs):
        raise ValueError("DAILY_DONE")
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    season_id = await openworld.active_season_id(session)
    state = await openworld._region_state(session, season_id, era, region["regionId"])
    locality = 0.85 + float(state.prosperity or 0.5) * 0.3
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    output: Dict[str, Any] = {}
    if wanted == "farm":
        factor = _season_factor(gs)
        if factor <= 0:
            raise ValueError("OUT_OF_SEASON")
        grain = round(max(0.2, 1.5 * factor * locality), 2)
        household.grain_dou = round(float(household.grain_dou or 0) + grain, 2)
        output = {"grainDou": grain}
    elif wanted == "craft":
        # 工出一件本时代常见器物；按当前朝代模块取，避免把后世瓷器/纸卷穿到先秦。
        name_zh, name_en, kind = era_craft.for_module(str(era.get("moduleId") or ""))
        era_tag = str(era.get("eraTag") or "pre_qin")
        item = models.Item(
            id=new_id("it"), character_id=char.id, name_zh=name_zh, name_en=name_en, kind=kind,
            qty=1, era_tag=era_tag, source="craft",
            provenance="{}在{}亲手所做".format(char.name, region["nameZh"]),
            story="这件{}是你在{}做成的；手上还留着材料的触感。".format(name_zh, region["nameZh"]),
        )
        session.add(item)
        output = {"itemId": item.id, "itemName": name_zh}
    elif wanted == "peddle":
        gain = round(max(0.1, 0.8 * locality), 2)
        household.wealth_bei = round(float(household.wealth_bei or 0) + gain, 2)
        output = {"wealthBei": gain}
    elif wanted == "heal":
        attrs = dict(char.attributes or {})
        body = dict(attrs.get("body") or {})
        body["health"] = round(min(100.0, float(body.get("health", 70)) + 2.0), 1)
        attrs["body"] = body
        char.attributes = attrs
        output = {"health": body["health"]}
    elif wanted in ("rite", "study", "clerk", "drill"):
        attrs = dict(char.attributes or {})
        soc = dict(attrs.get("society") or {})
        rep = dict(soc.get("reputation") or {})
        key = "honor" if wanted == "rite" else ("fame" if wanted == "study" else "local")
        rep[key] = int(rep.get(key, 50)) + 1
        soc["reputation"] = rep
        attrs["society"] = soc
        char.attributes = attrs
        output = {"reputation": key, "value": rep[key]}
    else:
        gain = 0.35
        household.grain_dou = round(float(household.grain_dou or 0) + gain, 2)
        output = {"grainDou": gain}
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="world.work",
        payload={"activity": wanted, "occupation": occ, "regionId": region["regionId"], "output": output},
        game_seconds=int(gs),
    ))
    try:
        from . import causality
        await causality.record_major(
            session, char, source_kind="world_work", source_id=wanted,
            code="world.work.{}".format(wanted), domain="wealth",
            zh="你在{}做了一日{}。".format(region["nameZh"], ACTION_META[wanted][0]),
            en="You worked as a {} in {}.".format(ACTION_META[wanted][1].lower(), region["nameEn"]),
            severity=0.12, game_seconds=int(gs),
        )
    except Exception:
        pass
    await session.flush()
    zh, en = ACTION_META[wanted]
    return {"activity": wanted, "label": zh, "labelEn": en, "occupation": occ, "output": output,
            "message": "你在{}做了一日{}。".format(region["nameZh"], zh)}
