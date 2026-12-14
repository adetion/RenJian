"""城内/乡里细分区划：给 151 个真实节点生成可复用的「坊市/官署/里巷」层。

原则：
- 只使用城市制度的概括性空间类型，不声称对某一具体遗址的考古复原；
- 名称按朝代/地形选择通用词，不写真实墓葬、未公开文物；
- 区划为确定性生成，同一节点每季/每世稳定；角色当前区划存 attributes.worldDistrict。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from . import models
from . import openworld_map

DEFAULT_KEY = "ward"

# 通用城市空间。order 用于确定默认区划。
CITY = [
    {"key": "ward", "zh": "坊巷", "en": "Ward lanes", "kind": "residential", "note": "民居、邻舍、里正与日常烟火。"},
    {"key": "market", "zh": "市集", "en": "Market", "kind": "market", "note": "行商、摊铺、物价与吆喝声。"},
    {"key": "office", "zh": "官署", "en": "Office", "kind": "office", "note": "吏役、文牍、诉讼与迎送。"},
    {"key": "school", "zh": "学宫", "en": "School", "kind": "school", "note": "士子、讲学、抄书与科名。"},
    {"key": "temple", "zh": "寺观", "en": "Temple", "kind": "temple", "note": "香火、僧道、庙会与祈愿。"},
    {"key": "granary", "zh": "仓场", "en": "Granary", "kind": "granary", "note": "粮价、赋税、转运与饥荒。"},
    {"key": "post", "zh": "驿亭", "en": "Post station", "kind": "post", "note": "旅人、书信、驿马与远客。"},
    {"key": "gate", "zh": "城门", "en": "City gate", "kind": "gate", "note": "守卒、往来、盘查与出入。"},
    {"key": "garden", "zh": "园林", "en": "Garden", "kind": "garden", "note": "游赏、私会、宴饮与闲愁。"},
]

CAPITAL = [
    {"key": "palace", "zh": "宫城", "en": "Palace", "kind": "palace", "note": "宫墙、朝会、诏令与不可言说的权力。"},
    {"key": "office", "zh": "官署", "en": "Office", "kind": "office", "note": "百官、文牍、考课与倾轧。"},
    {"key": "market", "zh": "市集", "en": "Market", "kind": "market", "note": "行商、货栈、物价与四方风物。"},
    {"key": "school", "zh": "太学", "en": "Academy", "kind": "school", "note": "士子、经义、清议与科名。"},
    {"key": "temple", "zh": "寺观", "en": "Temple", "kind": "temple", "note": "香火、斋醮、庙会与祈愿。"},
    {"key": "granary", "zh": "仓场", "en": "Granary", "kind": "granary", "note": "粮价、漕运、赋税与赈济。"},
    {"key": "post", "zh": "驿亭", "en": "Post station", "kind": "post", "note": "驿马、书信、远客与消息。"},
    {"key": "barracks", "zh": "军营", "en": "Barracks", "kind": "military", "note": "兵甲、操练、军令与边报。"},
    {"key": "garden", "zh": "园林", "en": "Garden", "kind": "garden", "note": "游赏、私会、宴饮与闲愁。"},
    {"key": "ward", "zh": "坊巷", "en": "Ward lanes", "kind": "residential", "note": "民居、邻舍、里正与日常烟火。"},
]

PORT = [
    {"key": "dock", "zh": "码头", "en": "Wharf", "kind": "port", "note": "船工、货担、潮声与离人。"},
    {"key": "ferry", "zh": "津渡", "en": "Ferry", "kind": "port", "note": "渡船、旅人、风波与远行。"},
    {"key": "market", "zh": "市舶", "en": "Maritime market", "kind": "market", "note": "海货、番货、牙人与关税。"},
    {"key": "shipyard", "zh": "船坞", "en": "Shipyard", "kind": "workshop", "note": "木料、船匠、修造与海损。"},
    {"key": "temple", "zh": "海神庙", "en": "Sea shrine", "kind": "temple", "note": "香火、祈风、出海与归航。"},
    {"key": "granary", "zh": "仓场", "en": "Granary", "kind": "granary", "note": "粮价、赋税、转运与饥荒。"},
    {"key": "ward", "zh": "坊巷", "en": "Ward lanes", "kind": "residential", "note": "民居、邻舍、里正与日常烟火。"},
]

VILLAGE = [
    {"key": "lane", "zh": "里门", "en": "Hamlet gate", "kind": "residential", "note": "里门、邻舍、里正与日常烟火。"},
    {"key": "well", "zh": "井台", "en": "Well", "kind": "water", "note": "汲水、闲话、消息与口舌。"},
    {"key": "shrine", "zh": "社庙", "en": "Village shrine", "kind": "temple", "note": "社祭、香火、祈年与乡约。"},
    {"key": "threshing", "zh": "场院", "en": "Threshing yard", "kind": "field", "note": "晒谷、农具、收成与租赋。"},
    {"key": "field", "zh": "田埂", "en": "Field paths", "kind": "field", "note": "田土、沟渠、庄稼与地界。"},
    {"key": "bridge", "zh": "溪桥", "en": "Creek bridge", "kind": "water", "note": "溪水、木桥、洗衣与远路。"},
    {"key": "school", "zh": "村塾", "en": "Village school", "kind": "school", "note": "蒙童、塾师、识字与科名。"},
    {"key": "mulberry", "zh": "桑林", "en": "Mulberry grove", "kind": "field", "note": "桑蚕、女红、林间与私语。"},
]

MOUNTAIN = [
    {"key": "pass", "zh": "山口", "en": "Mountain pass", "kind": "military", "note": "关隘、守卒、盘查与行旅。"},
    {"key": "plank", "zh": "栈道", "en": "Plank road", "kind": "road", "note": "崖壁、栈道、险处与脚夫。"},
    {"key": "shrine", "zh": "山祠", "en": "Mountain shrine", "kind": "temple", "note": "香火、山神、祈愿与传说。"},
    {"key": "hunt", "zh": "猎径", "en": "Hunting trail", "kind": "field", "note": "兽迹、猎户、山货与意外。"},
    {"key": "hamlet", "zh": "山坞", "en": "Mountain hollow", "kind": "residential", "note": "山民、梯田、柴薪与避世。"},
]

STEPPE = [
    {"key": "camp", "zh": "帐落", "en": "Camp", "kind": "residential", "note": "毡帐、牧人、炊烟与迁徙。"},
    {"key": "horse", "zh": "马市", "en": "Horse market", "kind": "market", "note": "马匹、牙人、边贸与讨价。"},
    {"key": "altar", "zh": "祭台", "en": "Altar", "kind": "temple", "note": "祭天、萨满、誓约与敬畏。"},
    {"key": "pasture", "zh": "牧地", "en": "Pasture", "kind": "field", "note": "水草、畜群、风雪与边警。"},
    {"key": "well", "zh": "井泉", "en": "Spring", "kind": "water", "note": "水源、歇脚、争水与消息。"},
]

DESERT = [
    {"key": "post", "zh": "驿亭", "en": "Post station", "kind": "post", "note": "驿马、商旅、风沙与消息。"},
    {"key": "well", "zh": "井泉", "en": "Oasis well", "kind": "water", "note": "水源、驼队、歇脚与争水。"},
    {"key": "camel", "zh": "驼市", "en": "Camel market", "kind": "market", "note": "驼队、货担、牙人与关津。"},
    {"key": "fort", "zh": "关垒", "en": "Frontier fort", "kind": "military", "note": "烽燧、戍卒、关防与边报。"},
]

TERRAIN_SETS = {
    "mountain": MOUNTAIN,
    "steppe": STEPPE,
    "desert": DESERT,
    "water": PORT,
    "coast": PORT,
    "plain": VILLAGE,
    "village": VILLAGE,
}


def _terrain(node: openworld_map.Node) -> str:
    try:
        return str(openworld_map.region_profile(node).get("terrain") or "plain")
    except Exception:
        return "plain"


ERA_NAMES = {
    "western_zhou": {"ward": ("里巷", "Lane"), "school": ("学舍", "School"), "office": ("宫庙", "Temple office")},
    "spring_autumn": {"ward": ("里巷", "Lane"), "school": ("学舍", "School"), "office": ("宫庙", "Temple office")},
    "warring_states": {"ward": ("里巷", "Lane"), "school": ("学舍", "School"), "office": ("宫庙", "Temple office")},
    "qin": {"ward": ("里巷", "Lane"), "office": ("官寺", "Office")},
    "western_han": {"ward": ("里巷", "Lane"), "office": ("府寺", "Office")},
    "eastern_han": {"ward": ("里巷", "Lane"), "office": ("府寺", "Office")},
    "three_kingdoms": {"ward": ("里巷", "Lane"), "office": ("府寺", "Office")},
    "western_jin": {"ward": ("里巷", "Lane"), "office": ("府寺", "Office")},
    "eastern_jin": {"ward": ("里巷", "Lane"), "office": ("府寺", "Office")},
    "northern_southern": {"ward": ("里坊", "Ward"), "office": ("台省", "Office")},
    "sui_tang": {"ward": ("坊", "Ward"), "market": ("市", "Market"), "school": ("州学", "Prefectural school")},
    "tang_song": {"ward": ("坊", "Ward"), "market": ("市", "Market"), "school": ("州学", "Prefectural school")},
    "song": {"ward": ("厢坊", "Ward"), "market": ("瓦市", "Market"), "school": ("州学", "Prefectural school")},
    "yuan": {"ward": ("坊巷", "Ward"), "office": ("官署", "Office")},
    "ming_qing": {"ward": ("街巷", "Street lanes"), "office": ("衙署", "Yamen office"), "school": ("书院", "Academy"), "post": ("驿站", "Post station"), "garden": ("园亭", "Garden")},
    "republic": {"ward": ("街巷", "Street lanes"), "office": ("公署", "Public office"), "school": ("学堂", "School"), "post": ("邮局", "Post office")},
    "modern": {"ward": ("街巷", "Street lanes"), "office": ("公署", "Public office"), "school": ("学堂", "School"), "post": ("车站", "Station")},
}



# 少数最重要的都城做「历史通名」覆盖；仍是概括性空间，不是具体遗址复原。
CITY_OVERRIDES = {
    "wh_changan": [
        {"key": "weiyang", "zh": "未央宫", "en": "Weiyang Palace", "kind": "palace", "note": "西汉宫城核心；宫墙、朝会与诏令。"},
        {"key": "changle", "zh": "长乐宫", "en": "Changle Palace", "kind": "palace", "note": "太后所居的宫城；外戚与内廷。"},
        {"key": "east_market", "zh": "东市", "en": "East Market", "kind": "market", "note": "长安东市；行商、货栈与物价。"},
        {"key": "west_market", "zh": "西市", "en": "West Market", "kind": "market", "note": "长安西市；胡商、异货与牙人。"},
        {"key": "taixue", "zh": "太学", "en": "Imperial Academy", "kind": "school", "note": "太学；经义、清议与科名。"},
        {"key": "office", "zh": "官署", "en": "Office", "kind": "office", "note": "公卿府寺；文牍、考课与倾轧。"},
        {"key": "granary", "zh": "太仓", "en": "Granary", "kind": "granary", "note": "京仓；漕运、粮价与赈济。"},
        {"key": "post", "zh": "驿亭", "en": "Post station", "kind": "post", "note": "驿马、书信与远客。"},
        {"key": "ward", "zh": "里巷", "en": "Ward lanes", "kind": "residential", "note": "民居、邻舍、里正与日常烟火。"},
    ],
    "eh_luoyang": [
        {"key": "south_palace", "zh": "南宫", "en": "Southern Palace", "kind": "palace", "note": "东汉宫城；朝会、诏令与内廷。"},
        {"key": "north_palace", "zh": "北宫", "en": "Northern Palace", "kind": "palace", "note": "东汉北宫；后妃、外戚与宿卫。"},
        {"key": "jinshi", "zh": "金市", "en": "Gold Market", "kind": "market", "note": "洛阳金市；商旅、物价与牙人。"},
        {"key": "taixue", "zh": "太学", "en": "Imperial Academy", "kind": "school", "note": "太学；经义、清议与士子。"},
        {"key": "baima", "zh": "白马寺", "en": "White Horse Temple", "kind": "temple", "note": "佛教东传的重要寺院；香火与译经。"},
        {"key": "office", "zh": "台省", "en": "Offices", "kind": "office", "note": "尚书台与公卿府寺；文牍与倾轧。"},
        {"key": "granary", "zh": "太仓", "en": "Granary", "kind": "granary", "note": "京仓；漕运、粮价与赈济。"},
        {"key": "post", "zh": "驿亭", "en": "Post station", "kind": "post", "note": "驿马、书信与远客。"},
        {"key": "ward", "zh": "里巷", "en": "Ward lanes", "kind": "residential", "note": "民居、邻舍、里正与日常烟火。"},
    ],
    "tk_luoyang": [
        {"key": "palace", "zh": "宫城", "en": "Palace", "kind": "palace", "note": "曹魏宫城；朝会、诏令与宿卫。"},
        {"key": "jinshi", "zh": "金市", "en": "Gold Market", "kind": "market", "note": "洛阳金市；商旅、物价与牙人。"},
        {"key": "taixue", "zh": "太学", "en": "Imperial Academy", "kind": "school", "note": "太学；经义、清议与科名。"},
        {"key": "baima", "zh": "白马寺", "en": "White Horse Temple", "kind": "temple", "note": "洛阳佛寺；香火与译经。"},
        {"key": "office", "zh": "台省", "en": "Offices", "kind": "office", "note": "台省官署；文牍与权争。"},
        {"key": "granary", "zh": "太仓", "en": "Granary", "kind": "granary", "note": "京仓；粮价、军粮与赈济。"},
        {"key": "barracks", "zh": "军营", "en": "Barracks", "kind": "military", "note": "宿卫与中军；兵甲、操练与军令。"},
        {"key": "ward", "zh": "里坊", "en": "Wards", "kind": "residential", "note": "民居、邻舍与里正。"},
    ],
    "tang_changan": [
        {"key": "palace", "zh": "宫城", "en": "Palace", "kind": "palace", "note": "唐长安宫城；朝会、诏令与内廷。"},
        {"key": "imperial_city", "zh": "皇城", "en": "Imperial City", "kind": "office", "note": "官署集中之地；文牍、考课与倾轧。"},
        {"key": "east_market", "zh": "东市", "en": "East Market", "kind": "market", "note": "长安东市；行商、货栈与物价。"},
        {"key": "west_market", "zh": "西市", "en": "West Market", "kind": "market", "note": "长安西市；胡商、异货与牙人。"},
        {"key": "taixue", "zh": "国子监", "en": "Imperial Academy", "kind": "school", "note": "国子监与太学；经义、科名与清议。"},
        {"key": "cien", "zh": "慈恩寺", "en": "Ci'en Temple", "kind": "temple", "note": "长安佛寺；香火、庙会与题名。"},
        {"key": "granary", "zh": "太仓", "en": "Granary", "kind": "granary", "note": "京仓；漕运、粮价与赈济。"},
        {"key": "post", "zh": "驿亭", "en": "Post station", "kind": "post", "note": "驿马、书信与远客。"},
        {"key": "qujiang", "zh": "曲江", "en": "Qujiang", "kind": "garden", "note": "游赏、宴饮、科举放榜后的聚散。"},
    ],
    "nsong_kaifeng": [
        {"key": "palace", "zh": "宫城", "en": "Palace", "kind": "palace", "note": "北宋宫城；朝会、诏令与内廷。"},
        {"key": "zhouqiao", "zh": "州桥", "en": "Zhou Bridge", "kind": "market", "note": "汴河州桥一带；市声、货担与夜禁之外的热闹。"},
        {"key": "xiangguo", "zh": "相国寺", "en": "Xiangguo Temple", "kind": "temple", "note": "东京大相国寺；香火、庙会与万人交易。"},
        {"key": "taixue", "zh": "太学", "en": "Imperial Academy", "kind": "school", "note": "太学；经义、科名与清议。"},
        {"key": "wazi", "zh": "瓦子", "en": "Wazi", "kind": "market", "note": "瓦舍勾栏；说书、百戏与市井消息。"},
        {"key": "office", "zh": "官署", "en": "Office", "kind": "office", "note": "台省寺监；文牍、考课与倾轧。"},
        {"key": "granary", "zh": "仓场", "en": "Granary", "kind": "granary", "note": "汴河漕运与京仓；粮价与赈济。"},
        {"key": "ward", "zh": "街巷", "en": "Street lanes", "kind": "residential", "note": "民居、邻舍、厢吏与日常烟火。"},
    ],
    "ssong_linan": [
        {"key": "palace", "zh": "宫城", "en": "Palace", "kind": "palace", "note": "南宋宫城；朝会、诏令与内廷。"},
        {"key": "imperial_street", "zh": "御街", "en": "Imperial Street", "kind": "market", "note": "临安御街；商铺、货担与市声。"},
        {"key": "west_lake", "zh": "西湖", "en": "West Lake", "kind": "garden", "note": "游赏、宴饮、诗会与离愁。"},
        {"key": "taixue", "zh": "太学", "en": "Imperial Academy", "kind": "school", "note": "太学；经义、科名与清议。"},
        {"key": "lingyin", "zh": "灵隐", "en": "Lingyin", "kind": "temple", "note": "佛寺；香火、游山与祈愿。"},
        {"key": "wazi", "zh": "瓦子", "en": "Wazi", "kind": "market", "note": "瓦舍勾栏；说书、百戏与市井消息。"},
        {"key": "office", "zh": "官署", "en": "Office", "kind": "office", "note": "台省寺监；文牍、考课与倾轧。"},
        {"key": "ward", "zh": "街巷", "en": "Street lanes", "kind": "residential", "note": "民居、邻舍、厢吏与日常烟火。"},
    ],
    "qing_beijing": [
        {"key": "forbidden_city", "zh": "紫禁城", "en": "Forbidden City", "kind": "palace", "note": "宫城；朝会、诏令与内廷。"},
        {"key": "qipan", "zh": "棋盘街", "en": "Qipan Street", "kind": "market", "note": "正阳门内街市；商铺、货担与市声。"},
        {"key": "guozijian", "zh": "国子监", "en": "Guozijian", "kind": "school", "note": "国子监；经义、科名与士子。"},
        {"key": "liulichang", "zh": "琉璃厂", "en": "Liulichang", "kind": "market", "note": "书肆、古董、纸墨与人情往来。"},
        {"key": "temple", "zh": "寺观", "en": "Temples", "kind": "temple", "note": "香火、庙会与祈愿。"},
        {"key": "office", "zh": "衙署", "en": "Yamen", "kind": "office", "note": "六部衙署；文牍、考课与倾轧。"},
        {"key": "granary", "zh": "仓场", "en": "Granary", "kind": "granary", "note": "京仓；漕运、粮价与赈济。"},
        {"key": "gate", "zh": "城门", "en": "City gate", "kind": "gate", "note": "城门、守卒、往来与盘查。"},
        {"key": "ward", "zh": "胡同", "en": "Hutongs", "kind": "residential", "note": "民居、邻舍、保甲与日常烟火。"},
    ],
    "ming_yingtian": [
        {"key": "palace", "zh": "宫城", "en": "Palace", "kind": "palace", "note": "明南京宫城；朝会、诏令与内廷。"},
        {"key": "qinhuai", "zh": "秦淮", "en": "Qinhuai", "kind": "market", "note": "秦淮河畔；画舫、市声与人情。"},
        {"key": "fuzimiao", "zh": "夫子庙", "en": "Confucius Temple", "kind": "temple", "note": "文庙与学宫；香火、科名与士子。"},
        {"key": "guozijian", "zh": "国子监", "en": "Guozijian", "kind": "school", "note": "国子监；经义、科名与清议。"},
        {"key": "office", "zh": "衙署", "en": "Yamen", "kind": "office", "note": "部院衙署；文牍、考课与倾轧。"},
        {"key": "granary", "zh": "仓场", "en": "Granary", "kind": "granary", "note": "漕运与京仓；粮价与赈济。"},
        {"key": "gate", "zh": "城门", "en": "City gate", "kind": "gate", "note": "城门、守卒、往来与盘查。"},
        {"key": "ward", "zh": "街巷", "en": "Street lanes", "kind": "residential", "note": "民居、邻舍、保甲与日常烟火。"},
    ],
}

# 城外：官道、草市、田庄、渡口、山麓、滩涂等，解决「只有城内」的狭隘。
OUTER_PLAIN = [
    {"key": "road", "zh": "官道", "en": "High road", "kind": "road", "note": "车马、脚夫、驿传与远行。"},
    {"key": "grass_market", "zh": "草市", "en": "Country market", "kind": "market", "note": "城外草市；乡民、货担与物价。"},
    {"key": "manor", "zh": "田庄", "en": "Manor fields", "kind": "field", "note": "田土、佃户、收成与租赋。"},
    {"key": "creek_crossing", "zh": "溪渡", "en": "Creek crossing", "kind": "water", "note": "溪水、渡石、洗衣与远路。"},
]
OUTER_WATER = [
    {"key": "road", "zh": "官道", "en": "High road", "kind": "road", "note": "车马、脚夫、驿传与远行。"},
    {"key": "grass_market", "zh": "草市", "en": "Country market", "kind": "market", "note": "城外草市；乡民、货担与物价。"},
    {"key": "fishing", "zh": "渔村", "en": "Fishing hamlet", "kind": "residential", "note": "渔户、炊烟、潮汐与风浪。"},
    {"key": "shore", "zh": "滩涂", "en": "Tidal flats", "kind": "water", "note": "潮水、贝壳、渔网与海风。"},
]
OUTER_MOUNTAIN = [
    {"key": "road", "zh": "官道", "en": "High road", "kind": "road", "note": "车马、脚夫、驿传与远行。"},
    {"key": "grass_market", "zh": "草市", "en": "Country market", "kind": "market", "note": "城外草市；乡民、货担与物价。"},
    {"key": "foot_hill", "zh": "山麓", "en": "Foot hills", "kind": "field", "note": "樵采、猎户、山货与岔路。"},
    {"key": "woodland", "zh": "林地", "en": "Woodland", "kind": "field", "note": "林木、兽迹、私语与迷路。"},
]
OUTER_STEPPE = [
    {"key": "road", "zh": "驿路", "en": "Post road", "kind": "road", "note": "驿马、商旅、风沙与边报。"},
    {"key": "grass_market", "zh": "草市", "en": "Border market", "kind": "market", "note": "边贸、马匹、货担与牙人。"},
    {"key": "pasture", "zh": "牧地", "en": "Pasture", "kind": "field", "note": "水草、畜群、风雪与边警。"},
    {"key": "spring", "zh": "井泉", "en": "Spring", "kind": "water", "note": "水源、歇脚、争水与消息。"},
]
OUTER_DESERT = [
    {"key": "road", "zh": "驿路", "en": "Post road", "kind": "road", "note": "驿马、商旅、风沙与关津。"},
    {"key": "grass_market", "zh": "驼市", "en": "Camel market", "kind": "market", "note": "驼队、货担、牙人与关津。"},
    {"key": "oasis", "zh": "绿洲", "en": "Oasis", "kind": "field", "note": "井泉、枣树、歇脚与争水。"},
    {"key": "ruins", "zh": "旧垒", "en": "Old fort", "kind": "military", "note": "残垣、烽燧、戍卒与旧事。"},
]
OUTER_VILLAGE = [
    {"key": "road", "zh": "官道", "en": "High road", "kind": "road", "note": "车马、脚夫、驿传与远行。"},
    {"key": "grass_market", "zh": "草市", "en": "Country market", "kind": "market", "note": "乡民、货担、庙会与物价。"},
    {"key": "neighbor", "zh": "邻村", "en": "Neighbouring hamlet", "kind": "residential", "note": "邻村、亲眷、争水与口舌。"},
    {"key": "creek_crossing", "zh": "溪渡", "en": "Creek crossing", "kind": "water", "note": "溪水、渡石、洗衣与远路。"},
]


def _outer_for(node: openworld_map.Node, terrain: str, kind: str) -> List[Dict[str, Any]]:
    if kind == "port" or terrain in ("water", "coast"):
        base = OUTER_WATER
    elif terrain == "mountain" or kind == "mountain":
        base = OUTER_MOUNTAIN
    elif terrain == "steppe":
        base = OUTER_STEPPE
    elif terrain == "desert":
        base = OUTER_DESERT
    elif kind == "hamlet":
        base = OUTER_VILLAGE
    else:
        base = OUTER_PLAIN
    return [{**item, "scope": "outer"} for item in base]
CITY_SOURCES = {
    "roc_nanjing": '民国南京公署、街巷、学堂、邮局等为近代城市通名，不作具体街区复原。',
    "roc_beijing": '民国北京公署、街巷、学堂、邮局等为近代城市通名，不作具体街区复原。',
    "yuan_shangdu": '《元史·地理志》；元上都宫城、官署、市为概括性空间。',
    "ljx_xingqing": '《宋史·夏国传》《西夏书事》；兴庆宫城、市、寺观为概括性空间。',
    "ljx_huining": '《金史·地理志》；金会宁宫城、市、寺观为概括性空间。',
    "ljx_shangjing": '《辽史·地理志》；辽上京宫城、市、寺观为概括性空间。',
    "ns_ye": '《魏书·地形志》《北齐书》；邺城宫城、市、学舍为概括性空间。',
    "ns_pingcheng": '《魏书·地形志》；北魏平城宫城、市、学舍为概括性空间。',
    "ns_luoyang": '《魏书·地形志》《洛阳伽蓝记》；北魏洛阳宫城、台省、金市、太学为史书通名。',
    "wj_luoyang": '《晋书·地理志》《洛阳伽蓝记》；西晋洛阳宫城、台省、金市、太学为史书通名。',
    "fd_luoyang": '《旧五代史·郡县志》《洛阳伽蓝记》追述；五代洛阳宫城、市为概括。',
    "fd_kaifeng": '《旧五代史·郡县志》《东京梦华录》追述；五代开封宫城、市、太学为概括。',
    "sui_luoyang": '《隋书·地理志》《河南志》；隋洛阳宫城、皇城、市、国子监为史书通名。',
    "qing_shengjing": '《清会典》《盛京通志》；盛京宫城、衙署、市、胡同为概括。',
    "ljx_yanjing": '《辽史·地理志》《金史·地理志》；燕京宫城、市、寺观为概括性空间。',
    "ming_shuntian": '《明宫史》《大明会典》；明北京宫城、棋盘街、国子监、胡同为概括。',
    "tk_chengdu": '《三国志·蜀书》《华阳国志》；蜀汉成都宫室、市、学舍为概括性空间。',
    "tk_jianye": '《三国志·吴书》；孙吴建业宫城、市、太学为概括性空间。',
    "ns_jiankang": '《建康实录》《南史》；南朝建康宫城、台省、太学、市为史书通名。',
    "ej_jiankang": '《建康实录》《宋书·州郡志》；东晋建康宫城、台省、太学、市为史书通名。',
    "wh_changan": '《史记·高祖本纪》《汉书·地理志》；汉长安城宫室、东市西市与太学为史书通名。',
    "eh_luoyang": '《后汉书·光武帝纪》《后汉书·百官志》；东汉洛阳南宫北宫、金市、太学与白马寺为史书通名。',
    "tk_luoyang": '《三国志·魏书》《洛阳伽蓝记》追述；曹魏洛阳宫城、金市、太学为史书通名。',
    "tang_changan": '《唐两京城坊考》《长安志》；唐长安宫城、皇城、东市西市、国子监、慈恩寺、曲江为史书通名。',
    "tang_luoyang": '《唐两京城坊考》《河南志》；唐洛阳宫城、皇城、南市北市、国子监为史书通名。',
    "nsong_kaifeng": '《东京梦华录》《宋史·地理志》；北宋开封宫城、州桥、相国寺、太学、瓦子为史书通名。',
    "ssong_linan": '《梦粱录》《武林旧事》《宋史·地理志》；南宋临安宫城、御街、西湖、太学、瓦子为史书通名。',
    "qing_beijing": '《明宫史》《清会典》及北京旧城空间通名；紫禁城、棋盘街、国子监、琉璃厂、胡同为概括。',
    "ming_yingtian": '《洪武京城图志》；明南京宫城、秦淮、夫子庙、国子监为史书通名。',
    "hao_jing": '《史记·周本纪》《诗经·文王有声》；镐京宗庙、宫室、市、学宫为概括性空间。',
    "luo_yi": '《尚书·洛诰》《左传》；成周王城、太庙、市、学宫为概括性空间。',
    "sa_linzi": '《史记·齐太公世家》《管子》；临淄齐宫、稷下学宫、市为史书通名。',
    "sa_qufu": '《史记·鲁周公世家》《左传》；曲阜鲁宫、太庙、泮宫为概括性空间。',
    "ws_xianyang": '《史记·秦本纪》《商君书》；咸阳宫、官署、市为史书通名。',
    "ws_handan": '《史记·赵世家》；邯郸赵宫、丛台、市为史书通名。',
    "sui_daxing": '《隋书·地理志》《长安志》；隋大兴宫城、皇城、市、国子监为史书通名。',
    "yuan_dadu": '《元史·地理志》《析津志》；元大都宫城、官署、市、国子监为史书通名。',
}


def for_region(node: openworld_map.Node) -> List[Dict[str, Any]]:
    kind = str(node.get("kind") or "city")
    terrain = _terrain(node)
    override = CITY_OVERRIDES.get(str(node.get("regionId") or ""))
    if override:
        city = [
            {**item, "scope": "city", "districtId": "{}:{}".format(node["regionId"], item["key"]), "regionId": node["regionId"],
             "regionNameZh": node.get("nameZh"), "sourceNote": CITY_SOURCES.get(str(node.get("regionId") or ""), "据史书所载都城空间通名概括生成，非具体遗址复原。")}
            for item in override
        ]
        return city + [
            {**item, "districtId": "{}:{}".format(node["regionId"], item["key"]), "regionId": node["regionId"],
             "regionNameZh": node.get("nameZh"), "sourceNote": "据古代城郊空间类型概括生成，非具体遗址复原。"}
            for item in _outer_for(node, terrain, kind)
        ]
    if kind == "capital":
        base = CAPITAL
    elif kind == "port":
        base = PORT
    elif kind == "hamlet":
        base = VILLAGE
    elif kind in ("city", "commandery", "county", "kingdom"):
        base = CITY
    elif kind == "mountain":
        base = MOUNTAIN
    else:
        base = TERRAIN_SETS.get(terrain) or CITY
    era_names = ERA_NAMES.get(str(node.get("moduleId") or ""), {})
    out = []
    for item in base:
        zh, en = item["zh"], item["en"]
        if item["key"] in era_names:
            zh, en = era_names[item["key"]]
        out.append({
            **item,
            "scope": "city",
            "zh": zh,
            "en": en,
            "districtId": "{}:{}".format(node["regionId"], item["key"]),
            "regionId": node["regionId"],
            "regionNameZh": node.get("nameZh"),
            "sourceNote": "据古代城市/乡里空间类型概括生成，非具体遗址复原；名称按朝代制度作通名调整。",
        })
    for item in _outer_for(node, terrain, kind):
        out.append({
            **item,
            "districtId": "{}:{}".format(node["regionId"], item["key"]),
            "regionId": node["regionId"],
            "regionNameZh": node.get("nameZh"),
            "sourceNote": "据古代城郊空间类型概括生成，非具体遗址复原。",
        })
    return out


def for_region_id(region_id: str) -> List[Dict[str, Any]]:
    node = openworld_map.get_region(region_id)
    if node is None:
        return []
    return for_region(node)


def current(char: models.Character, node: openworld_map.Node) -> Dict[str, Any]:
    districts = for_region(node)
    if not districts:
        return {}
    current_id = str((char.attributes or {}).get("worldDistrict") or "")
    for d in districts:
        if d["districtId"] == current_id:
            return d
    return districts[0]


def set_current(char: models.Character, node: openworld_map.Node, district_id: str) -> Dict[str, Any]:
    districts = for_region(node)
    found = next((d for d in districts if d["districtId"] == district_id), None)
    if found is None:
        raise ValueError("NO_DISTRICT")
    attrs = dict(char.attributes or {})
    attrs["worldDistrict"] = found["districtId"]
    char.attributes = attrs
    return found


# 区划里的日常风声；不是任务，只给场景提供可写的烟火细节。
AMBIENT = {
    "market": [
        ("米价又涨了两文，牙人正与粮商低声争执。", "Rice has risen two coins; a broker argues quietly with a grain merchant."),
        ("摊主把新到的货往棚下挪，怕一阵雨浇湿了。", "A stallkeeper moves new goods under the awning against the rain."),
    ],
    "office": [
        ("衙前新贴了一张告示，几个吏员正把旧榜揭下来。", "A new notice is pasted before the office; clerks peel down the old one."),
        ("廊下有人抱着一摞文牍等签字，鞋底在石阶上蹭了又蹭。", "A man waits with a stack of documents, shifting his feet on the stone steps."),
    ],
    "school": [
        ("学舍里传出诵书声，廊下晾着几卷新抄的经义。", "Recitation drifts from the school; fresh-copied classics dry in the corridor."),
        ("两个士子在檐下争一句注疏，谁也不肯先让。", "Two scholars argue over a commentary under the eaves, neither yielding."),
    ],
    "temple": [
        ("香炉里的灰积了半寸，庙祝正给一盏长明灯添油。", "Ash sits thick in the censer; the keeper adds oil to a votive lamp."),
        ("有人跪在蒲团上低声许愿，檐角的风铃响了一下。", "Someone kneels and whispers a vow; a wind-bell rings once."),
    ],
    "granary": [
        ("仓门半开，霉味混着谷香，账房在门口拨算盘。", "The granary door stands half open; grain and damp mix as a clerk works an abacus."),
        ("几辆粮车堵在仓场外，车夫蹲在墙根等验。", "Grain carts crowd the yard; drivers squat by the wall waiting for inspection."),
    ],
    "post": [
        ("驿马刚换过掌，驿卒蹲在门槛上啃干粮。", "A post horse has just been shod; a courier eats dry rations on the threshold."),
        ("一封没有署名的信搁在案上，封泥已经裂了。", "An unsigned letter lies on the desk, its clay seal cracked."),
    ],
    "gate": [
        ("守卒盘查一个挑担的外乡人，担里露出几截竹简。", "Guards question a porter; bamboo slips show from his load."),
        ("城门下人来人往，一个孩子踮脚看墙上的榜文。", "A child stands on tiptoe to read the notice by the gate."),
    ],
    "garden": [
        ("池面浮着落叶，有人在亭中低声说话。", "Leaves float on the pond; voices murmur in the pavilion."),
        ("花匠剪去一截枯枝，顺手把落在石径上的花瓣扫开。", "A gardener prunes dead wood and sweeps petals from the path."),
    ],
    "residential": [
        ("巷口晾着新洗的衣裳，孩童追着一只鸡跑。", "Laundry hangs at the lane mouth; children chase a hen."),
        ("邻家灶上飘出饭香，有人隔着墙问今晚谁家点灯。", "Cooking smells drift from next door; someone asks over the wall who will light a lamp tonight."),
    ],
    "field": [
        ("田埂上有人看水，沟渠里漂着几片草叶。", "Someone watches the water on the ridge; grass floats in the ditch."),
        ("佃户蹲在田头数穗，盘算今年的租子。", "A tenant counts ears at the field edge, reckoning this year's rent."),
    ],
    "water": [
        ("井台边排着两只木桶，妇人正把绳结往井栏上绕。", "Two buckets wait by the well; a woman loops the rope around the rail."),
        ("打水的人刚走，井面还晃着一圈圈影子。", "The drawer has just left; rings still tremble on the water."),
    ],
    "military": [
        ("营门紧闭，远处传来操练的鼓点。", "The camp gate is shut; drill drums sound in the distance."),
        ("几个兵卒坐在墙根磨刀，谁也不说话。", "Soldiers sit against the wall sharpening blades in silence."),
    ],
    "port": [
        ("潮水刚退，码头石阶上留着湿痕，船工在补网。", "The tide has ebbed; wet marks linger on the steps as boatmen mend nets."),
        ("一船货刚卸下，脚夫们喊着号子往仓里搬。", "A cargo has just landed; porters chant as they carry it to the warehouse."),
    ],
    "ferry": [
        ("渡船在对岸，艄公把篙横在船头打盹。", "The ferry waits across the water; the boatman dozes with his pole across the bow."),
        ("有人站在津渡边等船，脚边放着一只旧箱。", "Someone waits by the crossing, an old chest at their feet."),
    ],
    "palace": [
        ("宫墙高处有旗影，门外禁军按刀而立。", "Banners move above the palace wall; guards stand with hands on their swords."),
        ("一队内侍从侧门进出，脚步很快，没人抬头。", "Attendants pass through a side door quickly, no one looking up."),
    ],
    "workshop": [
        ("船坞里斧凿声不断，木屑落在潮湿的泥地上。", "Axes and chisels ring in the shipyard; sawdust falls on wet mud."),
        ("匠人把一根新木料翻过来，眯眼看了许久。", "A craftsman turns a new timber and squints at it for a long while."),
    ],
    "shrine": [
        ("社树下的香灰还是热的，供台上摆着新麦。", "Ash under the shrine tree is still warm; new wheat lies on the altar."),
        ("有人往社树根上系了一根红绳，风一吹就贴住树皮。", "A red cord is tied to the shrine tree, pressed to the bark by the wind."),
    ],
    "road": [
        ("官道上车辙很深，几辆牛车正往城外慢慢挪。", "Ruts run deep on the high road; ox carts creak slowly out of the city."),
        ("路旁茶棚坐满脚夫，有人正打听前面的关津。", "Porters crowd a roadside tea shed; someone asks about the checkpoint ahead."),
    ],
    "palace_office": [
        ("宫城外有官员候见，袖着手站在风里。", "Officials wait outside the palace, hands tucked in sleeves against the wind."),
    ],
}


def ambient(node: openworld_map.Node, district: Dict[str, Any], game_seconds: int = 0, locale: str = "zh") -> str:
    kind = str(district.get("kind") or "")
    lines = AMBIENT.get(kind) or AMBIENT.get("residential") or []
    if not lines:
        return ""
    seed = 0
    for ch in str(node.get("regionId") or "") + ":" + str(district.get("districtId") or "") + ":" + str(int(game_seconds) // 86400):
        seed = (seed * 131 + ord(ch)) & 0x7FFFFFFF
    zh, en = lines[seed % len(lines)]
    return en if locale == "en" else zh


# 给场景模型的一句「可写入的区划生活线索」；不是命令，只是可用细节。
DIRECTIVE = {
    "market": ("若场景需要，可让市声、米价、牙人或摊贩进入这一段。", "If useful, let market noise, grain prices, brokers or stallkeepers enter the scene."),
    "office": ("若场景需要，可让文牍、吏役、告示或候见的人进入这一段。", "If useful, let documents, clerks, notices or petitioners enter the scene."),
    "school": ("若场景需要，可让诵书声、士子清议或科名话题进入这一段。", "If useful, let recitation, scholarly debate or examination talk enter the scene."),
    "temple": ("若场景需要，可让香火、庙会、祈愿或僧道进入这一段。", "If useful, let incense, temple fairs, vows or clergy enter the scene."),
    "granary": ("若场景需要，可让粮价、赋税、漕运或饥荒消息进入这一段。", "If useful, let grain prices, taxes, transport or famine news enter the scene."),
    "post": ("若场景需要，可让驿马、书信、远客或等待的人进入这一段。", "If useful, let post horses, letters, travellers or waiting people enter the scene."),
    "gate": ("若场景需要，可让守卒盘查、往来行人或榜文进入这一段。", "If useful, let guards, travellers or public notices enter the scene."),
    "garden": ("若场景需要，可让游赏、宴饮、私会或闲愁进入这一段。", "If useful, let outings, banquets, private meetings or melancholy enter the scene."),
    "residential": ("若场景需要，可让邻舍、灶烟、孩童或里巷闲话进入这一段。", "If useful, let neighbours, cooking smoke, children or lane gossip enter the scene."),
    "field": ("若场景需要，可让田水、农具、佃户或收成话题进入这一段。", "If useful, let field water, tools, tenants or harvest talk enter the scene."),
    "water": ("若场景需要，可让打水、洗衣、闲话或争水进入这一段。", "If useful, let water drawing, washing, gossip or water disputes enter the scene."),
    "military": ("若场景需要，可让操练、兵甲、军令或边报进入这一段。", "If useful, let drill, armour, orders or frontier news enter the scene."),
    "port": ("若场景需要，可让潮声、船工、海货或离人进入这一段。", "If useful, let tides, boatmen, sea goods or departing people enter the scene."),
    "palace": ("若场景需要，可让宫墙、朝会、诏令或不可言说的权力进入这一段。", "If useful, let palace walls, court, edicts or unspoken power enter the scene."),
    "workshop": ("若场景需要，可让匠作、木料、斧凿或工期进入这一段。", "If useful, let craftsmen, timber, tools or deadlines enter the scene."),
    "shrine": ("若场景需要，可让社祭、香火、祈年或乡约进入这一段。", "If useful, let village rites, incense, harvest prayers or local covenants enter the scene."),
    "road": ("若场景需要，可让车马、脚夫、关津或远行的人进入这一段。", "If useful, let carts, porters, checkpoints or travellers enter the scene."),
}


def directive(node: openworld_map.Node, district: Dict[str, Any], locale: str = "zh") -> str:
    zh, en = DIRECTIVE.get(str(district.get("kind") or ""), ("", ""))
    return en if locale == "en" else zh


def _ov(key: str, zh: str, en: str, kind: str, note: str) -> Dict[str, Any]:
    return {"key": key, "zh": zh, "en": en, "kind": kind, "note": note}


CITY_OVERRIDES.update({
    "hao_jing": [
        _ov("ancestral", "宗庙", "Ancestral temple", "temple", "周室宗庙；祭祀、朝聘与礼制。"),
        _ov("palace", "宫室", "Palace", "palace", "镐京宫室；朝会、诏令与内廷。"),
        _ov("market", "市", "Market", "market", "都邑之市；货担、物价与牙人。"),
        _ov("school", "学宫", "School", "school", "贵族子弟习礼乐之地；讲学与清议。"),
        _ov("granary", "仓廪", "Granary", "granary", "粟米、赋税与荒年赈济。"),
        _ov("post", "驿", "Post station", "post", "驿马、书信与远方来客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "里", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
        _ov("garden", "园囿", "Garden", "garden", "游赏、射猎与宴饮。"),
    ],
    "luo_yi": [
        _ov("king_city", "王城", "Royal city", "palace", "成周王城；朝会、诏令与礼制。"),
        _ov("ancestral", "太庙", "Ancestral temple", "temple", "周室太庙；祭祀与朝聘。"),
        _ov("market", "市", "Market", "market", "都邑之市；货担、物价与牙人。"),
        _ov("school", "学宫", "School", "school", "礼乐讲学；士子与清议。"),
        _ov("granary", "仓廪", "Granary", "granary", "粟米、赋税与荒年赈济。"),
        _ov("post", "驿", "Post station", "post", "驿马、书信与远方来客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "里", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
        _ov("river", "洛水", "Luo River", "water", "渡口、洗衣、汲水与远方消息。"),
    ],
    "sa_luoyi": [
        _ov("king_city", "王城", "Royal city", "palace", "春秋周王室所居；朝会与礼制。"),
        _ov("ancestral", "太庙", "Ancestral temple", "temple", "周室太庙；祭祀与朝聘。"),
        _ov("market", "市", "Market", "market", "都邑之市；货担、物价与牙人。"),
        _ov("school", "学宫", "School", "school", "礼乐讲学；士子与清议。"),
        _ov("granary", "仓廪", "Granary", "granary", "粟米、赋税与荒年赈济。"),
        _ov("post", "驿", "Post station", "post", "驿马、书信与远方来客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "里", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
        _ov("river", "洛水", "Luo River", "water", "渡口、洗衣、汲水与远方消息。"),
    ],
    "sa_linzi": [
        _ov("palace", "齐宫", "Qi palace", "palace", "齐国宫室；朝会、诏令与内廷。"),
        _ov("jixia", "稷下学宫", "Jixia Academy", "school", "稷下讲学；百家争鸣与士人清议。"),
        _ov("market", "市", "Market", "market", "临淄之市；货担、物价与牙人。"),
        _ov("ward", "里", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
        _ov("granary", "仓廪", "Granary", "granary", "粟米、赋税与荒年赈济。"),
        _ov("post", "驿", "Post station", "post", "驿马、书信与远方来客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("garden", "园囿", "Garden", "garden", "游赏、宴饮与私会。"),
    ],
    "sa_qufu": [
        _ov("palace", "鲁宫", "Lu palace", "palace", "鲁国宫室；朝会、诏令与内廷。"),
        _ov("ancestral", "太庙", "Ancestral temple", "temple", "鲁室太庙；祭祀与礼制。"),
        _ov("pan", "泮宫", "Pan Palace school", "school", "泮宫讲学；礼乐与士子。"),
        _ov("market", "市", "Market", "market", "曲阜之市；货担、物价与牙人。"),
        _ov("ward", "里", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
        _ov("granary", "仓廪", "Granary", "granary", "粟米、赋税与荒年赈济。"),
        _ov("post", "驿", "Post station", "post", "驿马、书信与远方来客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
    ],
    "ws_xianyang": [
        _ov("palace", "咸阳宫", "Xianyang Palace", "palace", "秦宫；朝会、诏令与内廷。"),
        _ov("office", "官署", "Office", "office", "秦制官署；文牍、考课与军令。"),
        _ov("market", "市", "Market", "market", "咸阳之市；货担、物价与牙人。"),
        _ov("school", "学室", "School", "school", "吏民习字学令；文法与仕进。"),
        _ov("granary", "仓廪", "Granary", "granary", "军粮、赋税与转运。"),
        _ov("post", "驿", "Post station", "post", "驿马、书信与远方来客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "里", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
    "ws_handan": [
        _ov("palace", "赵宫", "Zhao palace", "palace", "赵国宫室；朝会、诏令与内廷。"),
        _ov("congtai", "丛台", "Cong Terrace", "garden", "赵武灵王所筑丛台；游赏、阅兵与宴饮。"),
        _ov("market", "市", "Market", "market", "邯郸之市；货担、物价与牙人。"),
        _ov("ward", "里", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
        _ov("school", "学舍", "School", "school", "士人讲学；纵横与清议。"),
        _ov("granary", "仓廪", "Granary", "granary", "军粮、赋税与转运。"),
        _ov("post", "驿", "Post station", "post", "驿马、书信与远方来客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
    ],
    "sui_daxing": [
        _ov("palace", "宫城", "Palace", "palace", "隋大兴宫城；朝会、诏令与内廷。"),
        _ov("imperial_city", "皇城", "Imperial City", "office", "官署集中之地；文牍、考课与倾轧。"),
        _ov("market", "市", "Market", "market", "大兴城之市；行商、货栈与物价。"),
        _ov("guozijian", "国子监", "Imperial Academy", "school", "国子监；经义、科名与清议。"),
        _ov("temple", "寺观", "Temples", "temple", "佛寺道观；香火、庙会与祈愿。"),
        _ov("granary", "太仓", "Granary", "granary", "京仓；漕运、粮价与赈济。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "坊", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
    "yuan_dadu": [
        _ov("palace", "宫城", "Palace", "palace", "元大都宫城；朝会、诏令与内廷。"),
        _ov("office", "官署", "Office", "office", "中书省等官署；文牍、考课与倾轧。"),
        _ov("market", "市", "Market", "market", "大都之市；行商、货栈与物价。"),
        _ov("guozijian", "国子监", "Imperial Academy", "school", "国子监；经义、科名与清议。"),
        _ov("temple", "寺观", "Temples", "temple", "佛寺道观；香火、庙会与祈愿。"),
        _ov("granary", "仓场", "Granary", "granary", "京仓；漕运、粮价与赈济。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "坊巷", "Ward lanes", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
    "tang_luoyang": [
        _ov("palace", "宫城", "Palace", "palace", "唐东都宫城；朝会、诏令与内廷。"),
        _ov("imperial_city", "皇城", "Imperial City", "office", "东都官署；文牍、考课与倾轧。"),
        _ov("south_market", "南市", "South Market", "market", "洛阳南市；行商、货栈与物价。"),
        _ov("north_market", "北市", "North Market", "market", "洛阳北市；舟车、货担与牙人。"),
        _ov("guozijian", "国子监", "Imperial Academy", "school", "国子监；经义、科名与清议。"),
        _ov("temple", "寺观", "Temples", "temple", "佛寺道观；香火、庙会与祈愿。"),
        _ov("granary", "太仓", "Granary", "granary", "京仓；漕运、粮价与赈济。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("ward", "坊", "Ward", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
})


# 区划小事：不进入任务系统，只给玩家一个当场可做的场景引子。
AFFAIRS = {
    "market": ("粮价争执", "A quarrel over grain prices", "两个粮商在摊前争一杆秤，牙人夹在中间，谁也不肯先让。", "Two grain merchants argue over a scale; the broker stands between them.", "替粮商看秤", "Check the scale", "去市集替粮商看一秤", "go to the market and check the grain scale for the merchants"),
    "office": ("送错的文书", "A misdelivered document", "衙前一个书吏抱着文牍发急，说有一页送错了门。", "A clerk at the office clutches a stack of papers, one page sent to the wrong door.", "替书吏送一纸", "Carry the document", "去官署替书吏送一纸文书", "go to the office and deliver a document for the clerk"),
    "school": ("缺页的经义", "A missing page", "学舍里有人翻来覆去对一册经义，说中间缺了一页。", "Someone at the school keeps turning a volume of classics, saying a page is missing.", "替学舍补一页", "Help copy the page", "去学舍替他们补抄一页经义", "go to the school and help copy a missing page of the classics"),
    "temple": ("积灰的香案", "A dusty altar", "庙祝说香案几天没擦了，今日香客多，怕怠慢。", "The keeper says the altar has not been wiped for days, and pilgrims are many today.", "替庙祝扫香案", "Wipe the altar", "去寺观替庙祝扫一扫香案", "go to the temple and wipe the altar for the keeper"),
    "granary": ("对不上的账", "An account that does not add up", "仓场账房把算盘拨了三遍，数目还是差一斗。", "The granary clerk has worked the abacus three times; the count is still one dou short.", "帮账房对账", "Check the ledger", "去仓场帮账房对一页账", "go to the granary and help check a page of the ledger"),
    "post": ("无主的信", "A letter without an owner", "驿亭案上搁着一封信，封皮上没有收信人的名字。", "A letter lies on the post station desk with no recipient's name on it.", "问那封无主的信", "Ask about the letter", "去驿亭问那封没有收信人的信", "go to the post station and ask about the letter without a recipient"),
    "gate": ("挑担的外乡人", "A stranger with a carrying pole", "城门守卒拦住一个挑担的外乡人，担里露出几截竹简。", "Guards stop a stranger at the gate; bamboo slips show from his load.", "看那个外乡人", "Look at the stranger", "去城门看看那个挑担的外乡人", "go to the city gate and look at the stranger with the carrying pole"),
    "field": ("被截的田水", "Field water cut off", "田埂上两家人为一段水渠争执，水正往低处流。", "Two households argue over a ditch on the ridge; water runs toward the low field.", "去田埂看水", "Check the field water", "去田埂看看是谁截了田水", "go to the field ridge and see who cut off the water"),
    "water": ("断了的井绳", "A broken well rope", "井台边一个妇人攥着半截井绳，桶还沉在井里。", "A woman at the well holds half a rope; her bucket is still down in the well.", "帮邻家接井绳", "Fix the well rope", "去井台帮邻家把井绳接上", "go to the well and help mend the rope for a neighbour"),
    "road": ("断轴的车", "A broken cart axle", "官道上一辆牛车歪在路边，车轴断了一截，车夫蹲着发愁。", "An ox cart leans by the high road, its axle broken; the driver squats in worry.", "看那辆断轴的车", "Look at the broken cart", "去官道看看那辆断了轴的车", "go to the high road and look at the cart with the broken axle"),
    "garden": ("亭中的争论", "An argument in the pavilion", "园中亭子里两个人压低声音争一件事，见有人来便停住。", "Two people argue in a low voice in the garden pavilion; they stop when someone approaches.", "去亭中听一听", "Listen in the pavilion", "去园中亭子附近听一听他们在争什么", "go near the garden pavilion and listen to what they argue about"),
    "port": ("误期的船", "A late boat", "码头上的船工说有一条船误了潮，货主正等得发急。", "Boatmen say a boat missed the tide; the owner waits anxiously.", "问误期的船", "Ask about the late boat", "去码头问问那条误了潮的船", "go to the wharf and ask about the boat that missed the tide"),
    "ferry": ("不见的渡船", "A missing ferry", "津渡边等船的人说艄公把船撑到对岸去了，半天没回来。", "People at the crossing say the ferryman took the boat across and has not returned.", "找渡船", "Find the ferry", "去津渡找那个半天没回来的艄公", "go to the crossing and look for the ferryman who has not returned"),
    "palace": ("宫门外的候见", "Waiting outside the palace", "宫门外有几个官员袖着手候见，其中一个来回踱步。", "Officials wait outside the palace gates, one pacing back and forth.", "看宫门外候见的人", "Watch the petitioners", "去宫门外看看那些候见的官员", "go outside the palace gate and watch the waiting officials"),
    "military": ("乱了的鼓点", "Drums out of rhythm", "营中操练的鼓点忽然乱了一阵，随即又压了下去。", "The drill drums falter for a moment, then fall back into rhythm.", "打听营中鼓点", "Ask about the drums", "去军营外打听操练鼓点为何乱了一阵", "go outside the camp and ask why the drill drums faltered"),
    "workshop": ("裂了的船板", "A cracked plank", "船坞里匠人围着一块新船板，说木纹裂了，不能用。", "Craftsmen gather around a new plank in the shipyard; the grain has cracked and it cannot be used.", "看那块裂船板", "Look at the cracked plank", "去船坞看看那块裂了的船板", "go to the shipyard and look at the cracked plank"),
    "shrine": ("社树上的红绳", "A red cord on the shrine tree", "社树上系了一根新红绳，树下有人低声议论是谁系的。", "A new red cord is tied to the shrine tree; people whisper about who tied it.", "去社树看看", "Look at the shrine tree", "去社庙看看社树上那根新红绳", "go to the shrine and look at the new red cord on the tree"),
    "residential": ("邻家丢的鸡", "A neighbour's lost hen", "邻家妇人在巷口骂偷鸡的人，说昨夜少了一只下蛋的母鸡。", "A neighbour curses a chicken thief at the lane mouth; a laying hen went missing last night.", "帮邻家找鸡", "Help find the hen", "在里巷帮邻家找那只丢了的母鸡", "help a neighbour look for the missing hen in the lanes"),
}


def affair(node: openworld_map.Node, district: Dict[str, Any], locale: str = "zh") -> Optional[Dict[str, Any]]:
    item = AFFAIRS.get(str(district.get("kind") or ""))
    if not item:
        return None
    if locale == "en":
        return {"title": item[1], "body": item[3], "label": item[5], "command": item[7]}
    return {"title": item[0], "body": item[2], "label": item[4], "command": item[6]}


CITY_OVERRIDES.update({
    "ej_jiankang": [
        _ov("palace", "宫城", "Palace", "palace", "东晋建康宫城；朝会、诏令与内廷。"),
        _ov("office", "官署", "Office", "office", "台省官署；文牍、考课与倾轧。"),
        _ov("market", "市", "Market", "market", "建康之市；行商、货栈与物价。"),
        _ov("taixue", "太学", "Imperial Academy", "school", "太学；经义、清议与科名。"),
        _ov("temple", "寺观", "Temples", "temple", "佛寺道观；香火、庙会与祈愿。"),
        _ov("granary", "仓场", "Granary", "granary", "京仓；漕运、粮价与赈济。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "里巷", "Ward lanes", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
    "ns_jiankang": [
        _ov("palace", "宫城", "Palace", "palace", "南朝建康宫城；朝会、诏令与内廷。"),
        _ov("office", "台省", "Offices", "office", "台省官署；文牍、考课与倾轧。"),
        _ov("market", "市", "Market", "market", "建康之市；行商、货栈与物价。"),
        _ov("taixue", "太学", "Imperial Academy", "school", "太学；经义、清议与科名。"),
        _ov("temple", "寺观", "Temples", "temple", "佛寺道观；香火、庙会与祈愿。"),
        _ov("granary", "仓场", "Granary", "granary", "京仓；漕运、粮价与赈济。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "里巷", "Ward lanes", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
    "tk_jianye": [
        _ov("palace", "宫城", "Palace", "palace", "孙吴建业宫城；朝会、诏令与内廷。"),
        _ov("market", "市", "Market", "market", "建业之市；行商、货栈与物价。"),
        _ov("taixue", "太学", "Imperial Academy", "school", "太学；经义、清议与科名。"),
        _ov("temple", "寺观", "Temples", "temple", "佛寺道观；香火、庙会与祈愿。"),
        _ov("granary", "仓场", "Granary", "granary", "京仓；江运、粮价与赈济。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "里巷", "Ward lanes", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
    "tk_chengdu": [
        _ov("palace", "蜀宫", "Shu palace", "palace", "蜀汉宫室；朝会、诏令与内廷。"),
        _ov("office", "官署", "Office", "office", "蜀汉官署；文牍、考课与军令。"),
        _ov("market", "市", "Market", "market", "成都之市；行商、货栈与物价。"),
        _ov("school", "学舍", "School", "school", "学舍；经义、士子与清议。"),
        _ov("temple", "寺观", "Temples", "temple", "佛寺道观；香火、庙会与祈愿。"),
        _ov("granary", "仓场", "Granary", "granary", "蜀中仓廪；粮价、赋税与赈济。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "里巷", "Ward lanes", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
    "ming_shuntian": [
        _ov("palace", "宫城", "Palace", "palace", "明北京宫城；朝会、诏令与内廷。"),
        _ov("office", "衙署", "Yamen", "office", "六部衙署；文牍、考课与倾轧。"),
        _ov("qipan", "棋盘街", "Qipan Street", "market", "正阳门内街市；商铺、货担与市声。"),
        _ov("guozijian", "国子监", "Guozijian", "school", "国子监；经义、科名与士子。"),
        _ov("temple", "寺观", "Temples", "temple", "香火、庙会与祈愿。"),
        _ov("granary", "仓场", "Granary", "granary", "京仓；漕运、粮价与赈济。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒、往来与盘查。"),
        _ov("ward", "胡同", "Hutongs", "residential", "民居、邻舍、保甲与日常烟火。"),
    ],
    "ljx_yanjing": [
        _ov("palace", "宫城", "Palace", "palace", "辽金燕京宫城；朝会、诏令与内廷。"),
        _ov("market", "市", "Market", "market", "燕京之市；行商、货栈与物价。"),
        _ov("temple", "寺观", "Temples", "temple", "佛寺道观；香火、庙会与祈愿。"),
        _ov("office", "官署", "Office", "office", "燕京官署；文牍、考课与边务。"),
        _ov("granary", "仓场", "Granary", "granary", "仓场；漕运、粮价与军粮。"),
        _ov("post", "驿亭", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "坊巷", "Ward lanes", "residential", "民居、邻舍、里正与日常烟火。"),
    ],
    "qing_shengjing": [
        _ov("palace", "宫城", "Palace", "palace", "盛京宫城；朝会、诏令与内廷。"),
        _ov("office", "衙署", "Yamen", "office", "盛京衙署；文牍、旗务与边务。"),
        _ov("market", "市", "Market", "market", "盛京之市；行商、货栈与物价。"),
        _ov("school", "书院", "Academy", "school", "书院；经义、科名与士子。"),
        _ov("temple", "寺观", "Temples", "temple", "香火、庙会与祈愿。"),
        _ov("granary", "仓场", "Granary", "granary", "仓场；粮价、赋税与军粮。"),
        _ov("post", "驿站", "Post station", "post", "驿马、书信与远客。"),
        _ov("gate", "城门", "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", "胡同", "Hutongs", "residential", "民居、邻舍、保甲与日常烟火。"),
    ],
})


def _capital_block(palace: str = "宫城", office: str = "官署", market: str = "市",
                   school: str = "太学", temple: str = "寺观", granary: str = "仓场",
                   post: str = "驿亭", gate: str = "城门", ward: str = "坊") -> List[Dict[str, Any]]:
    return [
        _ov("palace", palace, "Palace", "palace", "{}；朝会、诏令与内廷。".format(palace)),
        _ov("office", office, "Office", "office", "{}；文牍、考课与倾轧。".format(office)),
        _ov("market", market, "Market", "market", "{}；行商、货栈与物价。".format(market)),
        _ov("school", school, "Academy", "school", "{}；经义、科名与清议。".format(school)),
        _ov("temple", temple, "Temples", "temple", "{}；香火、庙会与祈愿。".format(temple)),
        _ov("granary", granary, "Granary", "granary", "{}；漕运、粮价与赈济。".format(granary)),
        _ov("post", post, "Post station", "post", "{}；驿马、书信与远客。".format(post)),
        _ov("gate", gate, "City gate", "gate", "城门、守卒与往来盘查。"),
        _ov("ward", ward, "Ward lanes", "residential", "{}；民居、邻舍、里正与日常烟火。".format(ward)),
    ]


CITY_OVERRIDES.update({
    "sui_luoyang": _capital_block(palace="宫城", office="皇城", market="市", school="国子监", temple="寺观", granary="太仓", post="驿亭", ward="坊"),
    "fd_kaifeng": _capital_block(palace="宫城", office="官署", market="市", school="太学", temple="寺观", granary="仓场", post="驿亭", ward="街巷"),
    "fd_luoyang": _capital_block(palace="宫城", office="官署", market="市", school="太学", temple="寺观", granary="仓场", post="驿亭", ward="坊巷"),
    "wj_luoyang": _capital_block(palace="宫城", office="台省", market="金市", school="太学", temple="白马寺", granary="太仓", post="驿亭", ward="里巷"),
    "ns_luoyang": _capital_block(palace="宫城", office="台省", market="金市", school="太学", temple="白马寺", granary="太仓", post="驿亭", ward="里坊"),
    "ns_pingcheng": _capital_block(palace="宫城", office="官署", market="市", school="学舍", temple="寺观", granary="仓场", post="驿亭", ward="里坊"),
    "ns_ye": _capital_block(palace="宫城", office="官署", market="市", school="学舍", temple="寺观", granary="仓场", post="驿亭", ward="里坊"),
    "ljx_shangjing": _capital_block(palace="宫城", office="官署", market="市", school="学舍", temple="寺观", granary="仓场", post="驿亭", ward="帐落"),
    "ljx_huining": _capital_block(palace="宫城", office="官署", market="市", school="学舍", temple="寺观", granary="仓场", post="驿亭", ward="坊巷"),
    "ljx_xingqing": _capital_block(palace="宫城", office="官署", market="市", school="学舍", temple="寺观", granary="仓场", post="驿亭", ward="坊巷"),
    "yuan_shangdu": _capital_block(palace="宫城", office="官署", market="市", school="国子监", temple="寺观", granary="仓场", post="驿亭", ward="坊巷"),
    "roc_beijing": _capital_block(palace="宫城", office="公署", market="市", school="学堂", temple="寺观", granary="仓场", post="邮局", gate="城门", ward="街巷"),
    "roc_nanjing": _capital_block(palace="宫城", office="公署", market="市", school="学堂", temple="寺观", granary="仓场", post="邮局", gate="城门", ward="街巷"),
})
