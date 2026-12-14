"""岁时日历：当前游戏日的下几个节庆与倒计时。"""

from __future__ import annotations

import math
from typing import Any, Dict, List

from . import society

GS_DAY = 86_400
GS_YEAR = 31_556_952
MONTH_DAYS = 30.44


def current_month_day(gs: int) -> tuple:
    rem = int(gs) % GS_YEAR
    doy = (rem / GS_DAY) % (MONTH_DAYS * 12)
    month = int(doy // MONTH_DAYS) + 1
    day = int(doy - (month - 1) * MONTH_DAYS) + 1
    return month, day


def next_festivals(gs: int, locale: str = "zh", limit: int = 3) -> List[Dict[str, Any]]:
    en = locale == "en"
    month, day = current_month_day(gs)
    current = (month - 1) * MONTH_DAYS + (day - 1)
    rows: List[Dict[str, Any]] = []
    for f in society.FESTIVALS:
        target = (int(f["month"]) - 1) * MONTH_DAYS + (int(f["day"]) - 1)
        delta = target - current
        if delta < 0:
            delta += MONTH_DAYS * 12
        rows.append({
            "id": f["id"],
            "label": f["en"] if en else f["zh"],
            "month": f["month"],
            "day": f["day"],
            "daysUntil": max(0, int(math.ceil(delta))),
            "effect": f["effect"],
        })
    rows.sort(key=lambda x: x["daysUntil"])
    return rows[:limit]


def overview(gs: int, locale: str = "zh") -> Dict[str, Any]:
    month, day = current_month_day(gs)
    return {"month": month, "day": day, "next": next_festivals(gs, locale, 3), "locale": locale}
