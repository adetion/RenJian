"""节庆的实际制度效果：市集开闭/物价与婚配窗口。"""

from __future__ import annotations

from typing import Any, Dict, Optional

from . import society

RULES = {
    "chunshe": {"marketOpen": True, "priceMultiplier": 1.10, "marriage": False, "labelZh": "春社", "labelEn": "Spring Earth Rite"},
    "shangsi": {"marketOpen": True, "priceMultiplier": 1.00, "marriage": False, "labelZh": "上巳", "labelEn": "Shangsi"},
    "changxin": {"marketOpen": True, "priceMultiplier": 1.05, "marriage": False, "labelZh": "尝新", "labelEn": "First Harvest"},
    "qiushe": {"marketOpen": True, "priceMultiplier": 1.15, "marriage": True, "labelZh": "秋社", "labelEn": "Autumn Earth Rite"},
    "laji": {"marketOpen": False, "priceMultiplier": 1.00, "marriage": False, "labelZh": "腊祭", "labelEn": "La Rite"},
}


def current(gs: int, locale: str = "zh") -> Optional[Dict[str, Any]]:
    f = society.festival(gs, locale)
    if not f:
        return None
    rule = dict(RULES.get(str(f.get("id")), {}))
    rule.update({
        "id": f.get("id"),
        "label": f.get("en" if locale == "en" else "zh"),
        "effect": f.get("effect"),
        "marketOpen": bool(rule.get("marketOpen", True)),
        "priceMultiplier": float(rule.get("priceMultiplier", 1.0)),
        "marriage": bool(rule.get("marriage", False)),
    })
    return rule


def market_open(gs: int) -> bool:
    f = current(gs)
    return True if f is None else bool(f.get("marketOpen", True))


def price_multiplier(gs: int) -> float:
    f = current(gs)
    return float(f.get("priceMultiplier", 1.0)) if f else 1.0


def marriage_season(gs: int) -> bool:
    f = current(gs)
    return bool(f and f.get("marriage"))
