"""P2.16 最小地点图：西周王畿三地（丰里/镐京/洛邑）与邻接关系。

不是完整 GIS：只提供 MUD 所需的「当前地点 + 可去邻地 + 显示名」。
后续按 docs/02 世界地图扩表；地点无 DB 表，常量即可，避免迁移负担。
"""

from __future__ import annotations

from typing import Dict, List, Optional

DEFAULT_LOCATION = "li_feng"

LOCATIONS: Dict[str, Dict[str, object]] = {
    "li_feng": {
        "name_zh": "宗周·镐京·丰邑·丰里",
        "name_en": "Feng Hamlet, Haojing",
        "neighbors": ["hao_jing"],
    },
    "hao_jing": {
        "name_zh": "宗周·镐京",
        "name_en": "Haojing, the Royal Capital",
        "neighbors": ["li_feng", "luo_yi"],
    },
    "luo_yi": {
        "name_zh": "成周·洛邑",
        "name_en": "Luoyi, the Eastern Capital",
        "neighbors": ["hao_jing", "qi_yingqiu", "lu_qufu", "jin_tang"],
    },
    "qi_yingqiu": {
        "name_zh": "齐·营丘",
        "name_en": "Yingqiu of Qi",
        "neighbors": ["luo_yi"],
    },
    "lu_qufu": {
        "name_zh": "鲁·曲阜",
        "name_en": "Qufu of Lu",
        "neighbors": ["luo_yi"],
    },
    "jin_tang": {
        "name_zh": "晋·唐",
        "name_en": "Tang of Jin",
        "neighbors": ["luo_yi"],
    },
}


def _open_region(location_id: Optional[str]):
    try:
        from . import openworld_map
        return openworld_map.get_region(str(location_id or ""))
    except Exception:
        return None


def location_label(location_id: Optional[str], locale: str = "zh") -> str:
    region = _open_region(location_id)
    if region is not None:
        return str(region["nameEn"] if locale == "en" else region["nameZh"])
    info = LOCATIONS.get(location_id or DEFAULT_LOCATION) or LOCATIONS[DEFAULT_LOCATION]
    return str(info["name_en"] if locale == "en" else info["name_zh"])


def neighbors_of(location_id: Optional[str]) -> List[str]:
    region = _open_region(location_id)
    if region is not None:
        return list(region["neighbors"])
    info = LOCATIONS.get(location_id or DEFAULT_LOCATION) or LOCATIONS[DEFAULT_LOCATION]
    return list(info["neighbors"])  # type: ignore[arg-type]


def location_payload(location_id: Optional[str], locale: str = "zh") -> dict:
    region = _open_region(location_id)
    if region is not None:
        from . import openworld_map
        rows = openworld_map.module_regions(str(region["moduleId"]))
        return {
            "locationId": region["regionId"],
            "name": location_label(region["regionId"], locale),
            "profile": openworld_map.region_profile(region),
            "neighbors": [
                {"locationId": n, "name": location_label(n, locale)} for n in neighbors_of(region["regionId"])
            ],
            "all": [
                {"locationId": r["regionId"], "name": location_label(r["regionId"], locale), "current": r["regionId"] == region["regionId"]}
                for r in rows
            ],
        }
    loc = location_id if location_id in LOCATIONS else DEFAULT_LOCATION
    return {
        "locationId": loc,
        "name": location_label(loc, locale),
        "neighbors": [
            {"locationId": n, "name": location_label(n, locale)} for n in neighbors_of(loc)
        ],
        "all": [
            {"locationId": k, "name": location_label(k, locale), "current": k == loc}
            for k in LOCATIONS
        ],
    }


# 先秦主要都邑/封国：身份 home_town 映射到实际出生地点，不能所有人都在丰里。
LOCATIONS.update({
    "wei_chaoge": {"name_zh": "卫·朝歌", "name_en": "Chaoge of Wei", "neighbors": ["hao_jing", "luo_yi"]},
    "song_shangqiu": {"name_zh": "宋·商丘", "name_en": "Shangqiu of Song", "neighbors": ["luo_yi"]},
    "chen_wanzhou": {"name_zh": "陈·宛丘", "name_en": "Wanqiu of Chen", "neighbors": ["luo_yi"]},
    "qi_yongqiu": {"name_zh": "杞·雍丘", "name_en": "Yongqiu of Qi", "neighbors": ["luo_yi"]},
    "qin_xichui": {"name_zh": "秦·西垂", "name_en": "Xichui of Qin", "neighbors": ["hao_jing"]},
    "chu_zigui": {"name_zh": "楚·秭归", "name_en": "Zigui of Chu", "neighbors": ["luo_yi"]},
    "kuai_kuaiyi": {"name_zh": "郐·郐邑", "name_en": "Kuaiyi of Kuai", "neighbors": ["luo_yi"]},
    "su_suyi": {"name_zh": "宿·宿邑", "name_en": "Suyi of Su", "neighbors": ["luo_yi"]},
    "xue_xueyi": {"name_zh": "薛·薛邑", "name_en": "Xueyi of Xue", "neighbors": ["luo_yi"]},
})

_BIRTH_MAP = [
    (("丰里", "丰邑", "宗周·镐京·丰"), "li_feng"),
    (("鲁", "曲阜", "阙里"), "lu_qufu"),
    (("齐", "营丘"), "qi_yingqiu"),
    (("晋", "唐"), "jin_tang"),
    (("卫", "朝歌"), "wei_chaoge"),
    (("宋", "商丘"), "song_shangqiu"),
    (("陈", "宛丘"), "chen_wanzhou"),
    (("杞", "雍丘"), "qi_yongqiu"),
    (("秦", "西垂"), "qin_xichui"),
    (("楚", "秭归"), "chu_zigui"),
    (("郐",), "kuai_kuaiyi"),
    (("宿",), "su_suyi"),
    (("薛",), "xue_xueyi"),
    (("洛邑", "成周"), "luo_yi"),
    (("镐京", "宗周"), "hao_jing"),
]


def birth_location_for_home(home_town: str, fallback: str = DEFAULT_LOCATION) -> str:
    """按身份籍贯决定出生地点；未识别的籍贯回落到丰里。"""
    text = str(home_town or "")
    for keys, loc in _BIRTH_MAP:
        if any(k in text for k in keys):
            return loc if loc in LOCATIONS else fallback
    return fallback if fallback in LOCATIONS else DEFAULT_LOCATION

# 后世主要都邑：世界推进到汉/唐/宋/明/清/现代时，出生地不能仍落回丰里。
LOCATIONS.update({
    "changan": {"name_zh": "京兆·长安", "name_en": "Chang'an", "neighbors": ["luo_yang"]},
    "luo_yang": {"name_zh": "河南·洛阳", "name_en": "Luoyang", "neighbors": ["changan", "bei_jing"]},
    "bei_jing": {"name_zh": "顺天·北京", "name_en": "Beijing", "neighbors": ["luo_yang"]},
    "nan_jing": {"name_zh": "应天·南京", "name_en": "Nanjing", "neighbors": ["su_zhou"]},
    "yang_zhou": {"name_zh": "扬州·江都", "name_en": "Yangzhou", "neighbors": ["nan_jing"]},
    "su_zhou": {"name_zh": "苏州·吴县", "name_en": "Suzhou", "neighbors": ["nan_jing", "shang_hai"]},
    "shang_hai": {"name_zh": "上海·虹口", "name_en": "Shanghai", "neighbors": ["su_zhou"]},
    "wu_han": {"name_zh": "武汉·武昌", "name_en": "Wuhan", "neighbors": ["luo_yang"]},
    "cheng_du": {"name_zh": "成都·锦江", "name_en": "Chengdu", "neighbors": ["changan"]},
    "guang_zhou": {"name_zh": "广州·越秀", "name_en": "Guangzhou", "neighbors": []},
})
_BIRTH_MAP.extend([
    (("长安", "京兆"), "changan"),
    (("洛阳", "河南"), "luo_yang"),
    (("北京", "顺天"), "bei_jing"),
    (("南京", "应天"), "nan_jing"),
    (("扬州", "江都"), "yang_zhou"),
    (("苏州", "吴县"), "su_zhou"),
    (("上海", "虹口"), "shang_hai"),
    (("武汉", "武昌"), "wu_han"),
    (("成都", "锦江"), "cheng_du"),
    (("广州", "越秀"), "guang_zhou"),
])
