"""按朝代模块的工门产出：同一件“做工”在不同时代出不同的器物。"""

from __future__ import annotations

from typing import Dict, Tuple

MODULE_CRAFT: Dict[str, Tuple[str, str, str]] = {
    "western_zhou": ("陶鬲", "pottery li", "tool"),
    "spring_autumn": ("青铜剑", "bronze sword", "tool"),
    "warring_states": ("铁农具", "iron farm tool", "tool"),
    "qin": ("竹简", "bamboo slips", "keepsake"),
    "western_han": ("漆耳杯", "lacquer ear-cup", "keepsake"),
    "eastern_han": ("纸卷", "paper scroll", "keepsake"),
    "three_kingdoms": ("铁刀", "iron knife", "tool"),
    "western_jin": ("青瓷", "celadon", "keepsake"),
    "eastern_jin": ("纸卷", "paper scroll", "keepsake"),
    "northern_southern": ("青瓷", "celadon", "keepsake"),
    "sui": ("绢帛", "silk bolt", "cloth"),
    "tang": ("唐三彩", "sancai ware", "keepsake"),
    "five_dynasties": ("青瓷", "celadon", "keepsake"),
    "northern_song": ("纸卷", "paper scroll", "keepsake"),
    "southern_song": ("青瓷", "celadon", "keepsake"),
    "liao_jin_xia": ("皮毛", "fur", "cloth"),
    "yuan": ("棉布", "cotton cloth", "cloth"),
    "ming": ("书箱", "book chest", "tool"),
    "qing": ("青瓷", "celadon", "keepsake"),
    "republic": ("洋布", "foreign cloth", "cloth"),
}


def for_module(module_id: str) -> Tuple[str, str, str]:
    return MODULE_CRAFT.get(str(module_id or ""), ("陶罐", "clay jar", "tool"))


def validate() -> list:
    from .stages import MODULES
    errors = []
    for m in MODULES:
        if m[0] not in MODULE_CRAFT:
            errors.append("missing craft item for {}".format(m[0]))
    return errors
