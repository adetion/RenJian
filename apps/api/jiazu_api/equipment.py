"""随身装备的确定性数值：只从已装备物品推导，不另建表。

- 器物：劳作减乏（labor）
- 衣物：行路护身（defense）
- 信物：安定心志（resolve）
- 杂物：略增负重/杂项（misc）
数值保守，避免装备变成数值碾压；同时给 UI 一个真实可解释的加成。
"""

from __future__ import annotations

from typing import Any, Dict, Iterable

from . import models

SLOT_LABELS = {
    "hand": ("手中", "in hand"),
    "body": ("身上", "worn"),
    "charm": ("所佩", "keepsake"),
    "other": ("随身", "carried"),
}


def _condition(item: models.Item) -> float:
    try:
        return max(0.0, min(1.0, float(item.condition or 1.0)))
    except (TypeError, ValueError):
        return 1.0


def compute_stats(items: Iterable[models.Item]) -> Dict[str, float]:
    """按类别/品相给出装备加成；返回整数区间的小数，前端可展示。"""
    labor = defense = resolve = 0.0
    for item in items:
        factor = 0.45 + 0.55 * _condition(item)
        kind = str(item.kind or "misc")
        if kind == "tool":
            labor += 1.4 * factor
        elif kind == "cloth":
            defense += 1.2 * factor
        elif kind == "keepsake":
            resolve += 0.8 * factor
        elif kind == "misc":
            resolve += 0.25 * factor
    return {
        "labor": round(labor, 2),
        "defense": round(defense, 2),
        "resolve": round(resolve, 2),
    }


async def stats_for(session, equipment: Dict[str, str]) -> Dict[str, float]:
    """读取装备物品并计算；物品可能已被卖/丢，忽略失效 id。"""
    items = []
    for item_id in (equipment or {}).values():
        if not item_id:
            continue
        item = await session.get(models.Item, item_id)
        if item is not None:
            items.append(item)
    return compute_stats(items)


def stats_of(char: models.Character) -> Dict[str, float]:
    attrs = dict(char.attributes or {})
    raw = dict(attrs.get("equipmentStats") or {})
    return {k: float(raw.get(k) or 0.0) for k in ("labor", "defense", "resolve")}


def effects_label(stats: Dict[str, float], locale: str = "zh") -> str:
    en = locale == "en"
    parts = []
    if stats.get("labor", 0) > 0:
        parts.append(("labour +%.1f" if en else "劳作 +%.1f") % stats["labor"])
    if stats.get("defense", 0) > 0:
        parts.append(("travel guard +%.1f" if en else "行路护身 +%.1f") % stats["defense"])
    if stats.get("resolve", 0) > 0:
        parts.append(("resolve +%.1f" if en else "心志 +%.1f") % stats["resolve"])
    return " · ".join(parts)
