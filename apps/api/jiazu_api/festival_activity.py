"""岁时节庆公共活动：庙会、社戏、踏青、观灯。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from . import festival_effects, models, society
from .repositories import new_id

COST_BEI = 1.0


def _soc(char: models.Character) -> Dict[str, Any]:
    return dict((char.attributes or {}).get("society") or {})


def _save(char: models.Character, soc: Dict[str, Any]) -> None:
    attrs = dict(char.attributes or {})
    attrs["society"] = soc
    char.attributes = attrs


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    fest = festival_effects.current(int(gs), locale)
    soc = _soc(char)
    joined = str(soc.get("festivalJoined") or "")
    fid = str((fest or {}).get("id") or "")
    reason = ""
    if fest is None:
        reason = "近日无节。" if not en else "No festival now."
    elif joined == fid:
        reason = "此节已参与过。" if not en else "Already joined this festival."
    return {
        "festival": fest,
        "joined": bool(fest and joined == fid),
        "costBei": COST_BEI,
        "canJoin": fest is not None and joined != fid,
        "reason": reason,
        "locale": locale,
    }


async def join(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    data = await current(session, char, gs, locale)
    if not data["canJoin"]:
        raise ValueError("NOT_AVAILABLE")
    fest = data["festival"] or {}
    attrs = dict(char.attributes or {})
    soc = dict(attrs.get("society") or {})
    soc["festivalJoined"] = str(fest.get("id") or "")
    rep = dict(soc.get("reputation") or {})
    rep["local"] = min(100, int(rep.get("local", 50) or 50) + 1)
    soc["reputation"] = rep
    attrs["society"] = soc
    act = dict(attrs.get("activity") or {})
    act["fatigue"] = min(100, int(act.get("fatigue") or 0) + 5)
    attrs["activity"] = act
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="festival.join", payload={"festival": fest.get("id")}, game_seconds=int(gs)))
    custom = "庙会" if not en else "temple fair"
    if fest.get("id") == "shangsi":
        custom = "踏青祓禊" if not en else "spring outing"
    elif fest.get("id") == "qiushe":
        custom = "社戏" if not en else "village opera"
    return {
        "text": ("You joined the {}; the crowd, the incense and the noise did their work.".format(custom) if en else "你去了{}；人声、香火与锣鼓混在一处，乡里热闹了一日。".format(custom)),
        "state": await current(session, char, gs, locale),
    }
