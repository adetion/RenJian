"""情景动作库：不是固定的「看/问/走/等」，而是随年龄、身份、场合、时辰变化的动作盘。

每个动作都有时间代价与可用条件；前端只展示可用项，服务端再次校验。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from . import activity as activity_mod
from . import models, protocol

GROUPS = [
    ("observe", "看与听", "Observe"),
    ("speak", "说话", "Speak"),
    ("act", "行事", "Act"),
    ("work", "生计", "Livelihood"),
    ("ritual", "礼数", "Rites"),
    ("rest", "歇息与时辰", "Rest & time"),
]

# id, group, zh, en, command, cost seconds, special
BASE = [
    ("look", "observe", "看", "Look", "看", 600, ""),
    ("look_closer", "observe", "细看", "Look closer", "细看", 900, ""),
    ("listen", "observe", "听", "Listen", "听", 600, ""),
    ("smell", "observe", "闻", "Smell", "闻", 300, ""),
    ("watch_sky", "observe", "观天色", "Watch the sky", "观天色", 300, ""),
    ("ask", "speak", "问", "Ask", "问", 600, ""),
    ("greet", "speak", "寒暄", "Greet", "寒暄", 600, ""),
    ("salute", "speak", "请安", "Pay respects", "请安", 600, ""),
    ("consult", "speak", "请教", "Ask advice", "请教", 900, ""),
    ("comfort", "speak", "劝慰", "Comfort", "劝慰", 900, ""),
    ("walk", "act", "走", "Walk", "走", 1800, ""),
    ("enter", "act", "进门", "Enter", "进门", 300, ""),
    ("sit", "act", "坐下", "Sit", "坐下", 300, ""),
    ("help", "act", "搭把手", "Lend a hand", "搭把手", 1800, ""),
    ("play", "act", "玩耍", "Play", "玩耍", 1800, ""),
    ("farm", "work", "下田", "Work the field", "下田", 7200, ""),
    ("fetch_water", "work", "挑水", "Fetch water", "挑水", 1800, ""),
    ("cut_wood", "work", "砍柴", "Cut wood", "砍柴", 3600, ""),
    ("cook", "work", "做饭", "Cook", "做饭", 1800, ""),
    ("mend", "work", "缝补", "Mend", "缝补", 1800, ""),
    ("read", "work", "读书", "Read", "读书", 3600, ""),
    ("practice", "work", "习字", "Practise writing", "习字", 3600, ""),
    ("market_go", "work", "赶集", "Go to market", "赶集", 7200, ""),
    ("visit", "ritual", "拜访", "Visit", "拜访", 7200, ""),
    ("ritual_ancestors", "ritual", "祭祖", "Rite for ancestors", "祭祖", 3600, ""),
    ("ritual_elder", "ritual", "见礼", "Salute an elder", "见礼", 600, ""),
    ("matchmaker", "ritual", "请媒", "Call a matchmaker", "请媒", 7200, ""),
    ("rest", "rest", "歇息", "Rest", "歇息", 1800, ""),
    ("wait", "rest", "等", "Wait", "等", 3600, ""),
    ("sleep", "rest", "睡", "Sleep", "睡", 28800, ""),
    ("wait_dawn", "rest", "等到清晨", "Wait for dawn", "等到清晨", 0, "dawn"),
    ("wait_dusk", "rest", "等到黄昏", "Wait for dusk", "等到黄昏", 0, "dusk"),
]


# 朝代风味：同一动作在不同朝代有不同叫法（只改展示名，不改结算 aid 与命令词）。
_MODULE_LABELS: Dict[str, Dict[str, Tuple[str, str]]] = {
    "tang": {
        "read": ("读经史", "read the classics"),
        "practice": ("习书", "practise calligraphy"),
        "market_go": ("赶市", "go to the market"),
        "ritual_ancestors": ("祭家庙", "offer at the family shrine"),
    },
    "northern_song": {
        "read": ("读举业", "study for the exams"),
        "practice": ("属文", "compose prose"),
        "market_go": ("趁墟", "go to the market"),
    },
    "southern_song": {
        "read": ("读举业", "study for the exams"),
        "practice": ("属文", "compose prose"),
        "market_go": ("趁墟", "go to the market"),
    },
    "ming": {
        "read": ("读制艺", "study examination essays"),
        "practice": ("作制艺", "write examination essays"),
        "ritual_ancestors": ("祠堂祭祖", "offer at the clan hall"),
    },
    "qing": {
        "read": ("读制艺", "study examination essays"),
        "practice": ("作制艺", "write examination essays"),
        "ritual_ancestors": ("祠堂祭祖", "offer at the clan hall"),
    },
}


def _group_label(key: str, en: bool) -> str:
    for k, zh, e in GROUPS:
        if k == key:
            return e if en else zh
    return key


def _reason(social: Dict[str, Any], key: str, locale: str) -> Optional[str]:
    en = locale == "en"
    stage = social.get("stage")
    caps = social.get("capabilities") or {}
    if key in ("ask", "greet", "salute", "consult", "comfort") and not caps.get("canSpeak"):
        return "尚在襁褓，不能言语。" if not en else "Still an infant; cannot speak."
    if key in ("walk", "visit", "market_go") and not caps.get("canWalkAlone"):
        return "年幼，不能独自出户。" if not en else "Too young to go out alone."
    if key == "market_go" and not caps.get("canMarket"):
        return "尚未成人，不能独自入市；须随长辈。" if not en else "Not yet adult; do not trade alone."
    if key in ("farm", "fetch_water", "cut_wood", "cook", "mend") and stage in ("infant", "child"):
        return "年幼，做不了这样的活计。" if not en else "Too young for this work."
    if key in ("matchmaker",) and not caps.get("canRequestMatchmaker"):
        return "婚配须长辈请媒；你尚不能自行议婚。" if not en else "Marriage must be arranged by elders and a matchmaker."
    if key == "read" and stage in ("infant", "child"):
        return "尚不能读书。" if not en else "Too young to read."
    return None


def list_actions(social: Dict[str, Any], act: Dict[str, Any], locale: str = "zh", persona: Optional[Dict[str, Any]] = None, module_id: str = "") -> Dict[str, Any]:
    en = locale == "en"
    persona = persona or {}
    pvalue = str(persona.get("value_zh") or "")
    pdesire = str(persona.get("desire_zh") or "")
    pfear = str(persona.get("fear_zh") or "")
    stage = social.get("stage") or "infant"
    rank = social.get("rank") or "commoner"
    hour = int(act.get("hour") or 0)
    night = bool(act.get("night"))
    tired = bool(act.get("tired"))
    exhausted = bool(act.get("exhausted")) or int(act.get("fatigue") or 0) >= 99
    actions: List[Dict[str, Any]] = []
    for aid, group, zh, e, command, cost, special in BASE:
        if exhausted and aid not in ("rest", "sleep", "wait_dawn"):
            reason = "你已经力竭，只能先歇息或睡一觉。" if not en else "You are exhausted; only rest or sleep is possible."
        elif stage == "infant" and aid not in ("look", "listen", "smell", "wait", "sleep"):
            reason = "尚在襁褓。" if not en else "Still an infant."
        elif stage == "child" and aid in ("farm", "market_go", "visit", "matchmaker", "ritual_ancestors", "read", "practice"):
            reason = "年幼，尚不能做这些。" if not en else "Too young for this."
        elif aid == "sleep" and not (night or tired):
            reason = "白日里还不困。" if not en else "Not sleepy in daylight."
        elif aid in ("wait_dawn", "wait_dusk") and not (night or tired):
            reason = "时辰未到。" if not en else "Not the hour for it."
        elif aid == "market_go" and (
            night or hour < 7 or hour >= 19
            or not __import__("jiazu_api.festival_effects", fromlist=["market_open"]).market_open(int(act.get("worldSeconds") or 0))
        ):
            reason = "市集已收。" if not en else "The market is closed."
        elif aid in ("farm", "cut_wood") and night:
            reason = "夜里做不了农活。" if not en else "No field work at night."
        # 困倦时仍可“看/听/等/歇”，只是重活、远行与应酬做不动；
        # 不能因为疲劳把“看”也禁掉，否则玩家会觉得任何指令都不推进。
        elif tired and aid not in ("rest", "sleep", "wait_dawn", "look", "listen", "wait", "smell", "sit"):
            reason = "你困倦了，该歇一歇。" if not en else "You are too tired."
        else:
            reason = _reason(social, aid, locale)
        available = reason is None
        # 身份差异：贵族不必亲自下田，庶人更常做农活；这里只调整文案/排序，不硬禁
        if available and rank == "noble" and aid in ("farm", "fetch_water", "cut_wood"):
            available = False
            reason = "此身不当亲执此役。" if not en else "Not fitting for your station."
        if available and rank == "servant" and aid in ("read", "matchmaker", "ritual_ancestors"):
            available = False
            reason = "此身不得自专。" if not en else "Not yours to decide alone."
        # 人格软门控：怕事者不主动涉入他人之事（仍可做别的，不成死局）。
        if available and pvalue == "怕事" and aid in ("help", "visit"):
            available = False
            reason = "你向来不愿多事，怕惹上麻烦。" if not en else "You keep clear of others' troubles."
        _ov = _MODULE_LABELS.get(module_id, {}).get(aid)
        _label = (_ov[1] if en else _ov[0]) if _ov else (e if en else zh)
        actions.append(
            {
                "id": aid,
                "group": group,
                "groupLabel": _group_label(group, en),
                "label": _label,
                "command": command,
                "timeCost": int(cost),
                "available": available,
                "reason": reason,
                "special": special,
            }
        )
    # 推荐：夜里困了先睡；在家先干活/吃饭；否则观察/说话
    recommended: List[str] = []
    if exhausted:
        recommended = ["rest", "sleep", "wait_dawn"]
    elif tired:
        recommended = ["sleep", "rest", "wait_dawn"]
    elif night:
        recommended = ["sleep", "rest", "look", "listen"]
    elif stage == "infant":
        recommended = ["look", "listen", "smell", "wait"]
    elif stage == "child":
        recommended = ["play", "look", "ask", "listen"]
    else:
        recommended = ["look", "ask", "farm" if rank == "commoner" else "read", "walk"]
    # 人格影响推荐：把与所愿/所重相合的动作提到前面，让同一处境下的“顺手之事”因人而异。
    persona_pref: List[str] = []
    if pdesire in ("想让家人吃饱", "想有一块自己的田") or pvalue == "恋家":
        persona_pref = ["farm", "cook", "fetch_water"]
    elif pdesire == "想被人记得" or pvalue == "好名":
        persona_pref = ["read", "practice", "ritual_ancestors"]
    elif pvalue == "重义" or pdesire == "想护住一个人":
        persona_pref = ["help", "comfort", "consult"]
    elif pvalue == "惜财":
        persona_pref = ["market_go", "mend", "cut_wood"]
    elif pvalue == "敬鬼神" or pfear == "怕被遗忘":
        persona_pref = ["ritual_ancestors", "ritual_elder"]
    elif pdesire == "想弄清一件旧事":
        persona_pref = ["ask", "consult", "listen"]
    if persona_pref:
        recommended = [a for a in persona_pref if a not in recommended] + recommended
    ordered = [a for aid in recommended for a in actions if a["id"] == aid and a["available"]]
    rest = [a for a in actions if a["available"] and a not in ordered]
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for a in ordered + rest:
        groups.setdefault(a["group"], []).append(a)
    return {
        "time": act,
        "moduleId": module_id,
        "groups": [
            {"key": key, "label": _group_label(key, en), "actions": groups.get(key, [])}
            for key, _, _ in GROUPS
            if groups.get(key)
        ],
        "recommended": [a["id"] for a in ordered[:4]],
        "persona": {
            "value": pvalue,
            "desire": pdesire,
            "fear": pfear,
            "lens": "·".join(x for x in (pvalue, pdesire) if x),
        },
        "note": (
            "你已经力竭，动作盘只剩歇息；先歇一歇或睡一觉，别硬撑。" if exhausted and not en
            else "You are exhausted. Only rest or sleep is available; recover first." if exhausted
            else "动作会耗费此身的时辰；夜里该睡，白日该做事。" if not en
            else "Actions spend this body's hours; sleep at night, work by day."
        ),
    }


async def context(session: AsyncSession, char: models.Character, world_seconds: int, locale: str = "zh") -> Dict[str, Any]:
    social = await protocol.social_state(session, char)
    act = activity_mod.state(char, world_seconds, locale)
    persona_profile: Dict[str, Any] = {}
    try:
        from sqlalchemy import select as _select

        from . import persona as persona_mod

        row = (
            await session.execute(_select(models.Persona).where(models.Persona.character_id == char.id))
        ).scalar_one_or_none()
        persona_profile = dict(row.profile or {}) if row is not None else dict(persona_mod.build_profile(char, None)[0])
    except Exception:
        persona_profile = {}
    module_id = ""
    try:
        from . import stages as stages_mod, timeline as timeline_mod

        _gs = timeline_mod.scene_gs(char, int(world_seconds))
        module_id = str(stages_mod.module_for(int(_gs // 31_556_952)).get("moduleId") or "")
    except Exception:
        module_id = ""
    return list_actions(social, act, locale, persona=persona_profile, module_id=module_id)


async def resolve(session: AsyncSession, char: models.Character, action_id: str, world_seconds: int, locale: str = "zh") -> Dict[str, Any]:
    data = await context(session, char, world_seconds, locale)
    for group in data["groups"]:
        for a in group["actions"]:
            if a["id"] == action_id:
                if not a["available"]:
                    raise ValueError(a.get("reason") or "此时不能这样做。")
                return a
    raise ValueError("没有这个动作。")
