"""逻辑硬检查：年龄/常理不允许的行为，不能交给模型自由发挥。

这是一层“防荒唐”的硬约束，不是文学审查：
- 0–2 岁：不能被家长差遣购物/跑腿/下田/做饭/读书/议婚；
- 3–6 岁：可以说话，但不能独自出户、入市、干活、议婚；
- 7–14 岁：可随长辈出入，但不能独自远行、成婚、生子、服役、做官；
- 所有年龄：不得把“被抱着去”写成“自己去”。
"""

from __future__ import annotations

import re
from typing import Any, Optional

# 需要成人主体才能做的事
_ADULT_TASKS = r"(买|卖|购物|市集|集市|赶集|上街|入市|下田|下地|耕作|砍柴|挑水|做饭|煮饭|缝补|读书|写字|服役|从军|做官|提亲|议婚|成婚|成亲|娶妻|嫁人|经商|跑腿|干活|出门|远行)"
_YOU_AS_AGENT = re.compile(
    r"(?:^|[。！？；\n，,])[^。！？；\n]{0,4}(?:(?<![抱背牵带领着])你|(?<![抱背牵带领着])我)(?:要|去|到|上|拿|提|买|卖|赶集|入市|下田|独自|自己|一个人|被派|被叫|被让)[^。！？；\n]{0,12}" + _ADULT_TASKS
)
_ORDER_YOU = re.compile(r"(?:让|叫|打发|吩咐|使|差|命)[^。！？；\n]{0,10}(?:你|我)[^。！？；\n]{0,16}" + _ADULT_TASKS)
_YOUNG_ALONE = re.compile(r"(?:你|我)(?:独自|自己|一个人)[^。！？；\n]{0,10}(?:去|到|出|上|走|跑|赶集|入市)")
_YOUNG_ADULT = re.compile(r"(?:你|我)[^。！？；\n]{0,16}(?:提亲|议婚|成(?:了)?婚|成(?:了)?亲|娶妻|嫁人|生子|服役|从军|做官)")
_EN_ORDER = re.compile(r"(?:let|made|sent|told|asked)\s+you\s+(?:to\s+)?(?:go|buy|sell|work|farm|cook|read|write|marry|serve)", re.I)
_EN_AGENT = re.compile(r"\byou\s+(?:go|went|walk|walked|run|ran|buy|bought|sell|sold|market|farm|cook|read|write|serve|marry)\b", re.I)

AGE_RULES = {
    "infant": "0–2岁尚在襁褓：只能被抱、被喂、被照看、被带到某处；不能自己走、不能自己吃、不能受家长差遣去买东西/跑腿/下田/做饭/读书/议婚。",
    "child": "3–6岁：能与同户家人说话，但不能独自出户、入市、干活、议婚；出门须长辈带领。",
    "student": "7–14岁：可随长辈出入、跑腿，但不能独自远行、与陌生成人深交、议婚、成婚、服役、做官。",
    "adult": "15岁以上：可全礼社交；婚配仍须长辈请媒，不可自行提亲或私定终身。",
}


def age_of(req: Any) -> Optional[float]:
    ch = getattr(req, "character", None)
    if ch is None:
        return None
    try:
        return float(getattr(ch, "age_gy", 0.0) or 0.0)
    except Exception:
        return None


def violation(text: str, req: Any, locale: str = "zh") -> str:
    age = age_of(req)
    if age is None:
        return ""
    t = text or ""
    if not t.strip():
        return ""
    if age < 3:
        # 只在「被差遣去做成人差事」时判违规；「叫你一声/让你安静」这类泛用不算。
        if _ORDER_YOU.search(t):
            return "INFANT_ORDERED_TASK"
        if _YOU_AS_AGENT.search(t) or _EN_ORDER.search(t) or _EN_AGENT.search(t):
            return "INFANT_AS_AGENT"
        if _YOUNG_ALONE.search(t) or _YOUNG_ADULT.search(t):
            return "INFANT_INDEPENDENT"
    elif age < 7:
        if _ORDER_YOU.search(t) or _YOU_AS_AGENT.search(t) or _YOUNG_ALONE.search(t):
            return "CHILD_AS_AGENT"
        if _YOUNG_ADULT.search(t):
            return "CHILD_MARRIAGE_OR_SERVICE"
    elif age < 15:
        if _YOUNG_ADULT.search(t):
            return "YOUTH_MARRIAGE_OR_SERVICE"
        if re.search(r"(?:你|我)(?:独自|一个人|自己)[^。！？；\n]{0,8}(?:远行|出远门|去往|启程|上路)", t):
            return "YOUTH_ALONE_TRAVEL"
    return ""


def prompt_block(age: Optional[float], locale: str = "zh") -> str:
    if age is None:
        return ""
    stage = "infant" if age < 3 else ("child" if age < 7 else ("student" if age < 15 else "adult"))
    if locale == "en":
        return "[AGE LOGIC — HARD] %s Never write a parent sending an infant on an errand, an infant buying things, walking out alone, cooking, reading, marrying or serving. Infants are carried, fed and watched." % AGE_RULES[stage]
    if stage == "infant":
        return "【年龄逻辑 · 硬约束】0–2岁：家长不会打发你去买东西、跑腿、上街、下田、做饭、读书或议婚；你只能被抱、被喂、被照看、被带到某处。绝不能把‘母亲抱你去市集’写成‘你去市集买东西’。"
    if stage == "child":
        return "【年龄逻辑 · 硬约束】3–6岁：可以说话，但不能独自出户、入市、干活、议婚；出门必须由长辈带领，不能替家里采购或跑腿。"
    if stage == "student":
        return "【年龄逻辑 · 硬约束】7–14岁：可随长辈出入、做力所能及的事；不能独自远行、成婚、生子、服役、做官，也不能自行议婚。"
    return "【年龄逻辑 · 硬约束】15岁以上：不可自行提亲或私定终身；婚配须长辈请媒。"
