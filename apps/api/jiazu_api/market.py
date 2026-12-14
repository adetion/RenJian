"""P2.19 市集：按时代出售的常见货物与买卖（贝为一般等价物，便于跨时代测试与 UI）。"""

from __future__ import annotations

from typing import Dict, List

MARKET_GOODS: Dict[str, List[dict]] = {
    "pre_qin": [
        {"goodsId": "pot", "name": "陶罐", "kind": "tool", "price": 2},
        {"goodsId": "hemp", "name": "麻布", "kind": "cloth", "price": 3},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
        {"goodsId": "millet", "name": "粟一斗", "kind": "food", "price": 1},
    ],
    "han_wei": [
        {"goodsId": "tablet", "name": "木牍", "kind": "tool", "price": 2},
        {"goodsId": "plough", "name": "铁犁", "kind": "tool", "price": 12},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
    ],
    "tang_song": [
        {"goodsId": "paper", "name": "纸卷", "kind": "keepsake", "price": 2},
        {"goodsId": "tea", "name": "茶饼", "kind": "food", "price": 3},
        {"goodsId": "silk", "name": "绢帛", "kind": "cloth", "price": 10},
    ],
    "ming_qing": [
        {"goodsId": "bookchest", "name": "书箱", "kind": "tool", "price": 8},
        {"goodsId": "cotton", "name": "棉布", "kind": "cloth", "price": 4},
        {"goodsId": "ink", "name": "墨锭", "kind": "keepsake", "price": 2},
    ],
    "modern": [
        {"goodsId": "notebook", "name": "笔记本", "kind": "tool", "price": 5},
        {"goodsId": "tea", "name": "茶", "kind": "food", "price": 3},
        {"goodsId": "umbrella", "name": "雨伞", "kind": "tool", "price": 6},
    ],
}


GOODS_EN = {
    "pot": "Clay jar", "hemp": "Hemp cloth", "salt": "Salt", "millet": "A peck of millet",
    "tablet": "Wooden tablet", "plough": "Iron plough", "paper": "Paper scroll",
    "tea": "Tea cake", "silk": "Bolt of silk", "bookchest": "Book chest",
    "cotton": "Cotton cloth", "ink": "Ink cake", "notebook": "Notebook",
    "umbrella": "Umbrella",
}


# 按朝代模块的开市货品：只放该时代常见、可考的日常物事。
MODULE_GOODS: Dict[str, List[dict]] = {
    "western_zhou": [
        {"goodsId": "millet", "name": "粟一斗", "kind": "food", "price": 1},
        {"goodsId": "hemp", "name": "麻布", "kind": "cloth", "price": 3},
        {"goodsId": "pot", "name": "陶罐", "kind": "tool", "price": 2},
    ],
    "spring_autumn": [
        {"goodsId": "millet", "name": "粟一斗", "kind": "food", "price": 1},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
        {"goodsId": "hemp", "name": "麻布", "kind": "cloth", "price": 3},
    ],
    "warring_states": [
        {"goodsId": "millet", "name": "粟一斗", "kind": "food", "price": 1},
        {"goodsId": "iron_plough", "name": "铁犁", "kind": "tool", "price": 12},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
    ],
    "qin": [
        {"goodsId": "millet", "name": "粟一斗", "kind": "food", "price": 1},
        {"goodsId": "iron_spade", "name": "铁臿", "kind": "tool", "price": 6},
        {"goodsId": "bamboo_slip", "name": "竹简", "kind": "keepsake", "price": 3},
    ],
    "western_han": [
        {"goodsId": "plough", "name": "铁犁", "kind": "tool", "price": 12},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
        {"goodsId": "tablet", "name": "木牍", "kind": "tool", "price": 2},
    ],
    "eastern_han": [
        {"goodsId": "paper", "name": "纸卷", "kind": "keepsake", "price": 2},
        {"goodsId": "plough", "name": "铁犁", "kind": "tool", "price": 12},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
    ],
    "three_kingdoms": [
        {"goodsId": "millet", "name": "屯田粟", "kind": "food", "price": 1},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
        {"goodsId": "iron_knife", "name": "铁刀", "kind": "tool", "price": 8},
    ],
    "western_jin": [
        {"goodsId": "silk", "name": "绢帛", "kind": "cloth", "price": 10},
        {"goodsId": "paper", "name": "纸卷", "kind": "keepsake", "price": 2},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
    ],
    "eastern_jin": [
        {"goodsId": "paper", "name": "纸卷", "kind": "keepsake", "price": 2},
        {"goodsId": "tea", "name": "茶饼", "kind": "food", "price": 3},
        {"goodsId": "silk", "name": "绢帛", "kind": "cloth", "price": 10},
    ],
    "northern_southern": [
        {"goodsId": "silk", "name": "绢帛", "kind": "cloth", "price": 10},
        {"goodsId": "paper", "name": "纸卷", "kind": "keepsake", "price": 2},
        {"goodsId": "celadon", "name": "青瓷", "kind": "keepsake", "price": 6},
    ],
    "sui": [
        {"goodsId": "silk", "name": "绢帛", "kind": "cloth", "price": 10},
        {"goodsId": "paper", "name": "纸卷", "kind": "keepsake", "price": 2},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
    ],
    "tang": [
        {"goodsId": "silk", "name": "绢帛", "kind": "cloth", "price": 10},
        {"goodsId": "tea", "name": "茶饼", "kind": "food", "price": 3},
        {"goodsId": "paper", "name": "纸卷", "kind": "keepsake", "price": 2},
    ],
    "five_dynasties": [
        {"goodsId": "silk", "name": "绢帛", "kind": "cloth", "price": 10},
        {"goodsId": "tea", "name": "茶饼", "kind": "food", "price": 3},
        {"goodsId": "celadon", "name": "青瓷", "kind": "keepsake", "price": 6},
    ],
    "northern_song": [
        {"goodsId": "paper", "name": "纸卷", "kind": "keepsake", "price": 2},
        {"goodsId": "tea", "name": "茶饼", "kind": "food", "price": 3},
        {"goodsId": "celadon", "name": "青瓷", "kind": "keepsake", "price": 6},
    ],
    "southern_song": [
        {"goodsId": "celadon", "name": "青瓷", "kind": "keepsake", "price": 6},
        {"goodsId": "tea", "name": "茶饼", "kind": "food", "price": 3},
        {"goodsId": "rice", "name": "稻米一斗", "kind": "food", "price": 2},
    ],
    "liao_jin_xia": [
        {"goodsId": "fur", "name": "皮毛", "kind": "cloth", "price": 6},
        {"goodsId": "salt", "name": "盐", "kind": "food", "price": 1},
        {"goodsId": "silk", "name": "绢帛", "kind": "cloth", "price": 10},
    ],
    "yuan": [
        {"goodsId": "cotton", "name": "棉布", "kind": "cloth", "price": 4},
        {"goodsId": "celadon", "name": "青瓷", "kind": "keepsake", "price": 6},
        {"goodsId": "tea", "name": "茶饼", "kind": "food", "price": 3},
    ],
    "ming": [
        {"goodsId": "cotton", "name": "棉布", "kind": "cloth", "price": 4},
        {"goodsId": "bookchest", "name": "书箱", "kind": "tool", "price": 8},
        {"goodsId": "ink", "name": "墨锭", "kind": "keepsake", "price": 2},
    ],
    "qing": [
        {"goodsId": "cotton", "name": "棉布", "kind": "cloth", "price": 4},
        {"goodsId": "celadon", "name": "青瓷", "kind": "keepsake", "price": 6},
        {"goodsId": "tea", "name": "茶饼", "kind": "food", "price": 3},
    ],
    "republic": [
        {"goodsId": "foreign_cloth", "name": "洋布", "kind": "cloth", "price": 5},
        {"goodsId": "matches", "name": "火柴", "kind": "tool", "price": 1},
        {"goodsId": "newspaper", "name": "报纸", "kind": "keepsake", "price": 1},
    ],
}

GOODS_EN.update({
    "qi_wang": "Qi fine silk", "shu_brocade": "Shu brocade", "yangzhou_mirror": "Yangzhou mirror",
    "aromatics": "Aromatics", "export_porcelain": "Export porcelain", "hang_silk": "Hangzhou satin",
    "ginseng": "Liaodong ginseng", "iron_plough": "Iron plough", "iron_spade": "Iron spade", "bamboo_slip": "Bamboo slips",
    "iron_knife": "Iron knife", "celadon": "Celadon", "rice": "A peck of rice",
    "fur": "Fur", "foreign_cloth": "Foreign cloth", "matches": "Matches", "newspaper": "Newspaper",
})


# 区域名物：只在对应地点入市，作为地方经济的差异，不冒充全国统一物价。
REGION_SPECIALTY: Dict[str, dict] = {
    "sa_linzi": {"goodsId": "qi_wang", "name": "齐纨", "kind": "cloth", "price": 14},
    "ws_linzi": {"goodsId": "qi_wang", "name": "齐纨", "kind": "cloth", "price": 14},
    "qin_linzi": {"goodsId": "qi_wang", "name": "齐纨", "kind": "cloth", "price": 14},
    "wh_chengdu": {"goodsId": "shu_brocade", "name": "蜀锦", "kind": "cloth", "price": 18},
    "eh_chengdu": {"goodsId": "shu_brocade", "name": "蜀锦", "kind": "cloth", "price": 18},
    "tk_chengdu": {"goodsId": "shu_brocade", "name": "蜀锦", "kind": "cloth", "price": 18},
    "wj_chengdu": {"goodsId": "shu_brocade", "name": "蜀锦", "kind": "cloth", "price": 18},
    "ns_chengdu": {"goodsId": "shu_brocade", "name": "蜀锦", "kind": "cloth", "price": 18},
    "tang_chengdu": {"goodsId": "shu_brocade", "name": "蜀锦", "kind": "cloth", "price": 18},
    "tang_yangzhou": {"goodsId": "yangzhou_mirror", "name": "扬州铜镜", "kind": "keepsake", "price": 7},
    "tang_guangzhou": {"goodsId": "aromatics", "name": "香药", "kind": "keepsake", "price": 9},
    "ssong_quanzhou": {"goodsId": "export_porcelain", "name": "外销瓷", "kind": "keepsake", "price": 8},
    "yuan_quanzhou": {"goodsId": "export_porcelain", "name": "外销瓷", "kind": "keepsake", "price": 8},
    "ssong_linan": {"goodsId": "hang_silk", "name": "杭缎", "kind": "cloth", "price": 12},
    "nsong_hangzhou": {"goodsId": "hang_silk", "name": "杭缎", "kind": "cloth", "price": 12},
    "ming_hangzhou": {"goodsId": "hang_silk", "name": "杭缎", "kind": "cloth", "price": 12},
    "qing_hangzhou": {"goodsId": "hang_silk", "name": "杭缎", "kind": "cloth", "price": 12},
    "qing_shengjing": {"goodsId": "ginseng", "name": "辽东人参", "kind": "keepsake", "price": 10},
}


def goods_for(era_tag: str, module_id: str = "", region_id: str = "") -> List[dict]:
    if module_id and module_id in MODULE_GOODS:
        rows = [dict(g) for g in MODULE_GOODS[module_id]]
    else:
        rows = [dict(g) for g in MARKET_GOODS.get(era_tag, MARKET_GOODS["pre_qin"])]
    special = REGION_SPECIALTY.get(str(region_id or ""))
    if special is not None and not any(g["goodsId"] == special["goodsId"] for g in rows):
        rows.append(dict(special))
    return rows


def good_name(goods: dict, locale: str = "zh") -> str:
    if locale == "en":
        return GOODS_EN.get(str(goods.get("goodsId")), str(goods.get("name", "")))
    return str(goods.get("name", ""))


def find_goods(era_tag: str, goods_id: str, module_id: str = "", region_id: str = ""):
    for g in goods_for(era_tag, module_id, region_id):
        if g["goodsId"] == goods_id:
            return g
    return None


def find_goods_any(name_zh: str):
    for rows in list(MODULE_GOODS.values()) + list(MARKET_GOODS.values()):
        for g in rows:
            if g["name"] == name_zh:
                return g
    return None


def _base_factor(year: int) -> float:
    """灾年/丰年的基准系数（不含节庆乘数）。"""
    if year % 13 == 4:
        return 1.5
    if year % 17 == 2:
        return 0.8
    return 1.0


def price_factor(game_seconds: int) -> float:
    """物价系数：灾年/丰年 × 节庆市集。"""
    year = int(game_seconds // 31_556_952)
    base = _base_factor(year)
    try:
        from .festival_effects import price_multiplier

        return round(base * price_multiplier(game_seconds), 3)
    except Exception:
        return base


def harvest_label(game_seconds: int) -> str:
    return {1.5: "灾年", 0.8: "丰年"}.get(_base_factor(int(game_seconds // 31_556_952)), "平年")


def harvest_label_en(game_seconds: int) -> str:
    return {1.5: "Famine year", 0.8: "Bumper year"}.get(_base_factor(int(game_seconds // 31_556_952)), "Ordinary year")


def priced_goods(era_tag: str, game_seconds: int, module_id: str = "", region_id: str = "") -> List[dict]:
    f = price_factor(game_seconds)
    out = []
    for g in goods_for(era_tag, module_id, region_id):
        item = dict(g)
        item["basePrice"] = g["price"]
        item["price"] = round(float(g["price"]) * f, 2)
        out.append(item)
    return out
