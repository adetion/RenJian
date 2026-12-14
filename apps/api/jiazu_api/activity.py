"""个人活动时钟（场景时泡）：让命令有时间代价、日夜作息与疲惫。

世界钟仍是全服共享的；这里推进的是「此身此刻」的场景时间/疲劳，属于 C2 时泡。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from . import models

DAY = 86_400
SHICHEN = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]


def _attrs(char: models.Character) -> Dict[str, Any]:
    return dict(char.attributes or {})


def _raw(char: models.Character, world_seconds: int) -> Dict[str, Any]:
    attrs = _attrs(char)
    act = dict(attrs.get("activity") or {})
    if not act.get("sceneSeconds"):
        act["sceneSeconds"] = int(world_seconds)
        act["fatigue"] = 0
        attrs["activity"] = act
        char.attributes = attrs
    return act


def _phase(hour: int, en: bool) -> str:
    if 5 <= hour < 7:
        return "dawn" if en else "清晨"
    if 7 <= hour < 11:
        return "morning" if en else "上午"
    if 11 <= hour < 13:
        return "noon" if en else "正午"
    if 13 <= hour < 17:
        return "afternoon" if en else "午后"
    if 17 <= hour < 19:
        return "dusk" if en else "黄昏"
    if 19 <= hour < 23:
        return "evening" if en else "入夜"
    return "deep night" if en else "深夜"


def state(char: models.Character, world_seconds: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    act = _raw(char, world_seconds)
    sec = int(act.get("sceneSeconds") or world_seconds)
    hour = int((sec % DAY) // 3600)
    fatigue = int(act.get("fatigue") or 0)
    return {
        "sceneSeconds": sec,
        "worldSeconds": int(world_seconds),
        "hour": hour,
        "shichen": SHICHEN[(hour + 1) // 2 % 12],
        "shichenEn": ["Zi", "Chou", "Yin", "Mao", "Chen", "Si", "Wu", "Wei", "Shen", "You", "Xu", "Hai"][(hour + 1) // 2 % 12],
        "phase": _phase(hour, en),
        "fatigue": fatigue,
        "tired": fatigue >= 80,
        "exhausted": fatigue >= 99,
        "night": hour >= 19 or hour < 5,
        "label": ("%s时 · %s" % (SHICHEN[(hour + 1) // 2 % 12], _phase(hour, False))) if not en else ("%s · %s" % (["Zi", "Chou", "Yin", "Mao", "Chen", "Si", "Wu", "Wei", "Shen", "You", "Xu", "Hai"][(hour + 1) // 2 % 12], _phase(hour, True))),
    }


def _next_hour(sec: int, target_hour: int) -> int:
    day = sec - (sec % DAY)
    target = day + target_hour * 3600
    if target <= sec:
        target += DAY
    return target


def advance(char: models.Character, action: Dict[str, Any], world_seconds: int) -> Dict[str, Any]:
    """推进个人场景时间。sleep/wait_dawn 用特殊落点，其余按 action.costSeconds。"""
    attrs = _attrs(char)
    act = dict(attrs.get("activity") or {})
    sec = int(act.get("sceneSeconds") or world_seconds)
    fatigue = int(act.get("fatigue") or 0)
    kind = str(action.get("id") or "")
    if kind in ("sleep", "wait_dawn"):
        sec = _next_hour(sec, 6)
        fatigue = 0
    elif kind == "wait_dusk":
        sec = _next_hour(sec, 17)
        fatigue = min(100, fatigue + 8)
    else:
        cost = int(action.get("costSeconds") or action.get("timeCost") or 0)
        sec += cost
        raw_fatigue = max(1, cost // 900) * 3
        # 手中器物按品相减轻劳作疲劳；只影响 work 组，看/问/礼数不受装备污染。
        if str(action.get("group") or "") == "work":
            stats = dict(attrs.get("equipmentStats") or {})
            raw_fatigue = max(1, round(raw_fatigue - min(6.0, float(stats.get("labor") or 0) * 1.6)))
        fatigue = min(100, fatigue + raw_fatigue)
    act["sceneSeconds"] = sec
    act["fatigue"] = fatigue
    attrs["activity"] = act
    char.attributes = attrs
    return act
