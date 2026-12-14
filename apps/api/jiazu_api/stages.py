"""纪元/朝代/历史阶段三层配置（阶段表首版，后续可替换为数据文件）。

说明：朝代边界按 docs/01 分期表；阶段节点按策划表先落名称，具体年份边界
仍待史料细化，因此 API 标记 provisional=True，不用它改写刚性史实。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

# (id, 名称, 起年, 止年, [阶段节点...])
MODULES: List[Tuple[str, str, int, int, List[str]]] = [
    ("western_zhou", "西周", 0, 275, ["武王克商", "成康", "昭穆", "共懿孝", "夷厉", "共和", "宣王", "幽王"]),
    ("spring_autumn", "春秋", 276, 570, ["齐桓", "晋文", "楚庄", "弭兵", "吴越"]),
    ("warring_states", "战国", 571, 824, ["魏强", "齐秦", "赵武灵", "秦昭襄", "始皇"]),
    ("qin", "秦", 825, 840, ["统一", "始皇末", "秦末"]),
    ("western_han", "西汉", 841, 1070, ["楚汉", "文景", "武帝", "昭宣", "元成", "新莽"]),
    ("eastern_han", "东汉", 1071, 1265, ["光武", "明章", "和殇", "安顺", "桓灵", "黄巾", "献帝"]),
    ("three_kingdoms", "三国", 1266, 1325, ["曹魏", "蜀汉", "孙吴"]),
    ("western_jin", "西晋", 1326, 1361, ["武惠", "八王", "永嘉"]),
    ("eastern_jin", "东晋十六国", 1362, 1465, ["建武", "淝水", "末年"]),
    ("northern_southern", "南北朝", 1466, 1635, ["宋齐", "梁", "陈", "北魏", "东西魏", "北齐周"]),
    ("sui", "隋", 1636, 1663, ["开皇", "大业", "隋末"]),
    ("tang", "唐", 1664, 1953, ["武德", "贞观", "永徽", "武周", "开元", "天宝", "安史", "中晚唐", "唐末"]),
    ("five_dynasties", "五代十国", 1954, 2005, ["后梁", "后唐", "后晋", "后汉", "后周", "十国"]),
    ("northern_song", "北宋", 2006, 2172, ["太祖", "太宗", "真仁", "英神", "哲徽", "靖康"]),
    ("southern_song", "南宋", 2173, 2325, ["建炎", "绍兴", "隆兴", "开禧", "端平", "襄樊", "崖山"]),
    ("liao_jin_xia", "辽金西夏", 2006, 2325, ["辽兴", "辽末", "金兴", "金末", "西夏"]),
    ("yuan", "元", 2326, 2413, ["蒙古", "世祖", "中统", "元末"]),
    ("ming", "明", 2414, 2690, ["洪武", "建文", "永乐", "仁宣", "正统", "成化", "弘治", "正德", "嘉靖", "隆庆", "万历", "泰昌天启", "崇祯", "南明"]),
    ("qing", "清", 2691, 2957, ["入关", "康熙", "雍正", "乾隆", "嘉道", "咸同", "光绪", "宣统"]),
    ("republic", "民国", 2958, 2995, ["民初", "北洋", "北伐", "南京十年", "抗战", "内战"]),
]


# 已考订阶段边界（只填能站住的段落；其余仍返回“待考”）
STAGE_BOUNDS: Dict[str, List[Tuple[str, int, int]]] = {
    "western_zhou": [
        ("武王克商", 0, 3),
        ("成康", 4, 50),
        ("昭穆", 51, 124),
        ("共懿孝", 125, 160),
        ("夷厉", 161, 204),
        ("共和", 205, 218),
        ("宣王", 219, 264),
        ("幽王", 265, 275),
    ],
    "spring_autumn": [
        ("齐桓", 276, 361),
        ("晋文", 362, 432),
        ("楚庄", 433, 499),
        ("弭兵", 500, 549),
        ("吴越", 550, 570),
    ],
}


# 叙事时代档位（与 packages/kernel/jiazu_kernel/calendar._ERA_BOUNDS 对齐）
_ERA_TAG_BOUNDS: List[Tuple[int, Optional[int], str]] = [
    (0, 824, "pre_qin"),
    (825, 1465, "han_wei"),
    (1466, 2324, "tang_song"),
    (2325, 2957, "ming_qing"),
    (2958, None, "modern"),
]


def era_tag_for_year(year: int) -> str:
    y = int(year)
    for start, end, tag in _ERA_TAG_BOUNDS:
        if y >= start and (end is None or y <= end):
            return tag
    return "pre_qin"


def module_for(year: int) -> Dict[str, Any]:
    y = int(year)
    # 该年可能同时属于多个政权（如宋与辽金西夏并列）：取首个为主线，其余入 coModules。
    # 越界（早于 0 或晚于世界末日 2995）就近回退到首/末模块，而非一律回退西周。
    if y > MODULES[-1][3]:
        matches = [MODULES[-1]]
    elif y < MODULES[0][2]:
        matches = [MODULES[0]]
    else:
        matches = [m for m in MODULES if m[2] <= y <= m[3]]
    mid, name, start, end, stages = matches[0]
    n = len(stages)
    bounds = STAGE_BOUNDS.get(mid) or []
    active = next((tuple(x) for x in bounds if x[1] <= y <= x[2]), None)
    if active is not None:
        out: Dict[str, Any] = {
            "moduleId": mid, "dynasty": name, "startYear": start, "endYear": end,
            "stage": active[0], "stageIndex": [x[0] for x in bounds].index(active[0]),
            "stageCount": n, "stageNodes": stages, "provisional": False,
        }
    else:
        # 阶段边界未入史料表前，不按均匀切分伪造“晋文/楚庄”。
        out = {
            "moduleId": mid, "dynasty": name, "startYear": start, "endYear": end,
            "stage": "待考", "stageIndex": -1, "stageCount": n,
            "stageNodes": stages, "provisional": True,
        }
    out["eraTag"] = era_tag_for_year(y)
    out["coModules"] = [
        {"moduleId": m[0], "dynasty": m[1], "startYear": m[2], "endYear": m[3], "stageNodes": m[4]}
        for m in matches[1:]
    ]
    return out


def current(year: int, year_label: str = "", era_tag: str = "", era_id: str = "era_0001", era_name: str = "第一纪元") -> Dict[str, Any]:
    m = module_for(year)
    return {
        **m,
        "eraId": era_id,
        "eraName": era_name,
        "year": int(year),
        "yearLabel": year_label,
        "eraTag": era_tag or m.get("eraTag") or "",
        "stageSummary": "{}·{}：{}。".format(m["dynasty"], m["stage"], "历史阶段内容待细化"),
    }
