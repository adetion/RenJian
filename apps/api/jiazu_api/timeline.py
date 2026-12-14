"""穿越史实人生：历史名人的第一世走独立历史时间线，不把当前共享世界拽回过去。"""

from __future__ import annotations

from typing import Any, Dict, Optional

from . import models

YEAR = 31_556_952


def info(char: models.Character) -> Dict[str, Any]:
    attrs = dict(char.attributes or {})
    return dict(attrs.get("privateTimeline") or {})


def is_private(char: models.Character) -> bool:
    data = info(char)
    return bool(data.get("mode") in ("historical", "dynasty") and data.get("birthGs") is not None)


def scene_gs(char: models.Character, fallback: int) -> int:
    """历史回望中，场景时间 = 名人出生年 + 此身年龄。"""
    data = info(char)
    if not is_private(char):
        return int(fallback)
    age = max(0.0, float(char.age_gy or 0.0))
    return int(data.get("birthGs") or 0) + int(age * YEAR)


def label(char: models.Character, locale: str = "zh") -> str:
    data = info(char)
    if not is_private(char):
        return ""
    return str(data.get("label") or ("史实回望" if locale == "zh" else "Historical retrospect"))


def realm_key(char: models.Character) -> str:
    """共世玩家统一为 shared；穿越同朝代为 dynasty:<朝代>；史实回望各自独立。"""
    data = info(char)
    if not is_private(char):
        return "shared"
    if data.get("mode") == "dynasty":
        try:
            from . import stages as stages_mod
            gy = int(scene_gs(char, 0) // YEAR)
            dynasty = stages_mod.module_for(gy).get("dynasty") or data.get("currentDynasty") or data.get("dynasty")
        except Exception:
            dynasty = data.get("currentDynasty") or data.get("dynasty")
        if dynasty:
            return "dynasty:" + str(dynasty)
    return "exclusive:" + str(char.id)


def same_realm(a: models.Character, b: models.Character) -> bool:
    """共世所有人互通；穿越只与同朝代玩家互通；史实回望不与其他玩家互通。"""
    ka, kb = realm_key(a), realm_key(b)
    return ka == kb and (ka == "shared" or ka.startswith("dynasty:"))


def is_historical_private(char: models.Character) -> bool:
    return info(char).get("mode") == "historical"
