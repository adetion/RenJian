"""日常 mock 模板库（>=300 种），按初始人设/年龄/地点/在家与否选择。

不是把同一段“打水买盐”复制 300 次：每个模板由
场景 × 人设取向 × 细节 组合而成，文本不同；选择时按角色初始志愿匹配。
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Tuple

# 16 个日常局面：base / middle / close 三屏，hook 是下一步。
SCENES: List[Dict[str, Any]] = [
    {"id": "well", "min": 7, "home": True, "base": "井台边的木桶排成一列，轮到你时，井绳已经湿透。", "middle": "你把桶提上来，水面上晃着天光；旁边的人接过绳，没有催你。", "close": "水倒进缸里，缸底的声音变沉了。", "hook": "先喝一口，还是先给屋里送去？"},
    {"id": "roof", "min": 7, "home": True, "base": "昨夜的风掀开了屋顶一角，雨顺着梁滴在粮囤边。", "middle": "你搬来梯子，草束在手里扎得发痒；有人在下面扶梯，没有说话。", "close": "修好一处，另一处还漏着。", "hook": "先补粮囤，还是先上屋顶？"},
    {"id": "field", "min": 7, "home": True, "base": "田里的土刚翻过，草根还带着湿气，日头一晒就卷起来。", "middle": "你弯下腰，把草一根根拔掉；腰背酸的时候，远处有人唱起田歌。", "close": "垄沟里的水慢慢渗下去，土色变深了。", "hook": "今日先做完这一垄，还是回去看看水？"},
    {"id": "market", "min": 12, "home": False, "base": "市上的摊子挤在道边，盐、粟、麻布的气味混在一起。", "middle": "你问了价，摊主先看你，再看你手里的贝；旁边有人插嘴，说前头更便宜。", "close": "你把手里的贝数了一遍，又数了一遍。", "hook": "先买最急的，还是再走一家？"},
    {"id": "letter", "min": 7, "home": True, "base": "里门送来一封旧信，封泥裂了，寄信人的名字你没有听过。", "middle": "你把信翻过来，背面有一道折痕；屋里的人看见信，停了一下。", "close": "信纸很薄，展开时发出一点脆响。", "hook": "先拆开，还是先问这信是谁送来的？"},
    {"id": "guest", "min": 3, "home": True, "base": "一个远亲天没亮就到了，肩上落着露水，说只住一晚。", "middle": "家里把仅有的一张席子让出来；客人坐在门边，鞋上全是泥。", "close": "灶间多添了一把粟，锅里的声音比平日稀。", "hook": "先问来意，还是先让他歇脚？"},
    {"id": "debt", "min": 15, "home": True, "base": "里正站在门外，手里拿着一卷旧账，说今日要把去年的数结清。", "middle": "他把账念了一遍，声音不高；屋里没有人接话。", "close": "账上那点数目不大，却正好是家里没有的。", "hook": "先还一部分，还是请他宽限？"},
    {"id": "festival", "min": 3, "home": True, "base": "社日快到了，里中要凑份子、备祭品，家家都得出一点。", "middle": "族老把名字一个个念过去；念到你时，屋里有人轻轻咳了一声。", "close": "祭品单子传到你手里，纸边有汗印。", "hook": "出多少，才既不丢脸又不伤家底？"},
    {"id": "sick", "min": 3, "home": True, "base": "家里有人咳了一夜，天亮还没停；药钱和今日的活计撞在一起。", "middle": "你把窗推开一条缝，冷风进来；病人翻了个身，又咳起来。", "close": "灶上煎着药，苦味压过了饭味。", "hook": "先守病人，还是先去借药钱？"},
    {"id": "dispute", "min": 7, "home": True, "base": "邻家说你家新垒的院墙占了他一尺地，两家人在门口站着。", "middle": "他用手比着墙根，你家的人也不退；看热闹的人渐渐围过来。", "close": "一寸土，在这个地方不是小事。", "hook": "先让一步，还是把话说明白？"},
    {"id": "road", "min": 12, "home": False, "base": "道上有车辙，前几日的兵车过去后，土还没重新踩实。", "middle": "你站在路边看了一阵，远处有人挑担过来，脚步不急。", "close": "风把尘土吹到脸上，路上没有遮阴的地方。", "hook": "继续走，还是等一等人？"},
    {"id": "study", "min": 7, "home": True, "base": "简上有一段话你反复读不通，越读越觉得它在说你。", "middle": "你把简翻过来，背面还有一行小字；窗外有人走过，影子落在简上。", "close": "你用手指描了一遍那个字，指腹沾了墨。", "hook": "去问人，还是自己想？"},
    {"id": "craft", "min": 7, "home": True, "base": "手里的陶坯转到一半，口沿薄了，再用力就要塌。", "middle": "你停下来，用指腹把边缘抹平；泥水顺着指缝流到腕上。", "close": "坯子暂时立住了，可接缝处还有一道细纹。", "hook": "继续修，还是推倒重来？"},
    {"id": "rumor", "min": 12, "home": False, "base": "市上有人传说东边又要征丁，问的人多，答的人少。", "middle": "一个挑担的压低声音，说自家侄子已经走了；旁边的人让他别再说。", "close": "你站在人群外，听见的只有半句。", "hook": "去问清楚，还是先回家？"},
    {"id": "night", "min": 3, "home": True, "base": "夜里风从门缝里进来，灯焰歪了一下，屋里的影子跟着动。", "middle": "你把灯芯拨了拨，火苗立起来；外面有狗叫，叫了两声就停了。", "close": "更漏一样的声音，从很远的地方传来。", "hook": "添灯，还是睡下？"},
    {"id": "visitor", "min": 3, "home": True, "base": "门外有人问路，口音不是本邑的，肩上背着一只旧囊。", "middle": "你说了一半，他替你接了下半句；两个人都停了一下。", "close": "他道了谢，却没有马上走。", "hook": "再问一句，还是关上门？"},
]

PERSONA_STYLES: Dict[str, Dict[str, Any]] = {
    "healer": {
        "keywords": ("医", "药", "救", "病", "针", "疗"),
        "open": "你下意识摸了摸袖口，那里曾收着一小包草药。",
        "middle": "你先看人的气色，再看他的手。",
    },
    "merchant": {
        "keywords": ("商", "卖", "买", "贝", "布", "市", "货", "价"),
        "open": "你心里先算了一遍贝数，又算了一遍。",
        "middle": "你看货先看价，看人先看他的手。",
    },
    "farmer": {
        "keywords": ("田", "农", "耕", "粟", "种", "土", "收"),
        "open": "你先看天色，再看脚下的土。",
        "middle": "你把手插进土里，试了试干湿。",
    },
    "scholar": {
        "keywords": ("书", "简", "学", "礼", "读", "字", "文"),
        "open": "你想起简上的一句话，忽然觉得它说的就是眼前。",
        "middle": "你留意别人怎么称呼、怎么行礼。",
    },
    "official": {
        "keywords": ("官", "吏", "治", "爵", "邑", "令", "政"),
        "open": "你留意着里门上的告示，和告示下面的人。",
        "middle": "你先问这件事归谁管，再问该怎么办。",
    },
    "warrior": {
        "keywords": ("兵", "武", "戎", "战", "军", "刀", "弓"),
        "open": "你站直了些，肩背还记着操练的酸。",
        "middle": "你看路先看退路，看人先看他的手。",
    },
    "artisan": {
        "keywords": ("工", "陶", "器", "匠", "木", "织", "造"),
        "open": "你看器物先看接缝，再看用的力气。",
        "middle": "你用手背试了试材质，心里估着还能用多久。",
    },
    "family": {
        "keywords": ("家", "族", "守", "母", "父", "子", "门", "户"),
        "open": "你先听屋里的动静，再听门外的。",
        "middle": "你说话前，先看了一眼家里人的脸色。",
    },
    "wanderer": {
        "keywords": (),
        "open": "你先看路，再看人。",
        "middle": "你把眼前的事在心里过了一遍。",
    },
}

DETAILS: List[str] = [
    "风从巷口过来，带着灶烟和湿土的气味。",
    "远处有木桶碰石沿的声音，一下，又一下。",
    "日头偏了一点，墙影跟着挪了半尺。",
    "有人从门前过，脚步很轻，没有停。",
]


def _orientation(req: Any) -> str:
    text_parts: List[str] = []
    ch = getattr(req, "character", None)
    if ch is not None:
        persona = getattr(ch, "persona", None) or {}
        if isinstance(persona, dict):
            for key in ("desire_zh", "value_zh", "habit_zh", "fear_zh", "speech_zh"):
                text_parts.append(str(persona.get(key) or ""))
            text_parts.extend(str(v) for v in (persona.get("traits") or {}).values())
    facts = getattr(getattr(req, "fact_pack", None), "facts", ()) or ()
    for fact in facts:
        key = str(getattr(fact, "key", ""))
        if key in ("character.premise", "scene.seed"):
            text_parts.append(str(getattr(fact, "value", "")))
    seed = ((getattr(req, "continuity", None) or {}).get("scene_seed") or {})
    text_parts.append(str(seed.get("situation") or ""))
    text = " ".join(text_parts)
    for key, style in PERSONA_STYLES.items():
        if key == "wanderer":
            continue
        if any(word in text for word in style.get("keywords", ())):
            return key
    return "wanderer"


def _age(req: Any) -> float:
    return float(getattr(getattr(req, "character", None), "age_gy", 0.0) or 0.0)


def _at_home(req: Any) -> bool:
    return bool((getattr(req, "continuity", None) or {}).get("at_home", True))


def _place(req: Any) -> str:
    world = getattr(req, "world", None)
    loc = getattr(world, "location", None) if world is not None else None
    return str(getattr(loc, "name", "里门") or "里门")


def _year(req: Any) -> str:
    world = getattr(req, "world", None)
    return str(getattr(world, "year_label", "") or "王年未详")


def _stable(req: Any, size: int) -> int:
    ch = getattr(req, "character", None)
    seed = ((getattr(req, "continuity", None) or {}).get("scene_seed") or {})
    key = "{}:{}:{}:{}".format(
        getattr(ch, "character_id", ""),
        getattr(getattr(req, "command", None), "request_id", ""),
        seed.get("id", ""),
        getattr(getattr(req, "world", None), "game_seconds", 0),
    )
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % max(1, size)


# 场景 × 人设 × 细节：16 × 9 × 4 = 576 个可区分模板。
TEMPLATE_COUNT = len(SCENES) * len(PERSONA_STYLES) * len(DETAILS)
_TEMPLATES: List[Tuple[str, str, str]] = []
for _scene in SCENES:
    for _persona in PERSONA_STYLES:
        for _detail in DETAILS:
            _TEMPLATES.append((str(_scene["id"]), _persona, _detail))
del _scene, _persona, _detail


def _eligible(req: Any, scene: Dict[str, Any]) -> bool:
    age = _age(req)
    if age < float(scene.get("min", 0)):
        return False
    if scene.get("max") is not None and age > float(scene["max"]):
        return False
    if scene.get("home") and not _at_home(req):
        return False
    return True


def render_daily_zh(req: Any) -> Optional[List[str]]:
    """返回 3 屏中文；找不到合适模板时返回 None，由调用方兜底。"""
    age = _age(req)
    candidates = [s for s in SCENES if _eligible(req, s)]
    if not candidates:
        return None
    seed = ((getattr(req, "continuity", None) or {}).get("scene_seed") or {})
    wanted = str(seed.get("id") or "")
    chosen = next((s for s in candidates if s["id"] == wanted), None)
    if chosen is None:
        chosen = candidates[_stable(req, len(candidates))]
    persona = _orientation(req)
    # 离家时不能出现“看家里人脸色”一类只在家的观察方式。
    if persona == "family" and not _at_home(req):
        persona = "wanderer"
    style = PERSONA_STYLES.get(persona, PERSONA_STYLES["wanderer"])
    detail = DETAILS[_stable(req, len(DETAILS) - 1) if len(DETAILS) > 1 else 0]
    place = _place(req)
    year = _year(req)
    premise = ""
    if seed.get("situation"):
        premise = "你心里记着：" + str(seed.get("situation"))[:80]
    first = "{}，{}。{}{}".format(year, place, style["open"], chosen["base"])
    if premise:
        first += premise
    second = "{} {}{}".format(detail, style["middle"], chosen["middle"]) if age >= 3 else "{}{}".format(detail, chosen["middle"])
    third = "{} {}".format(chosen["close"], chosen["hook"])
    return [first, second, third]
