"""连续性硬检查（P1.34）：地点不得跳变、不得出现不在场具名者。"""

from __future__ import annotations

import re
from typing import Iterable, List, Set

from jiazu_kernel.narrative import COMMON_SPEAKERS_ZH, extract_name_candidates

from .. import locations

_MOVE_VERBS_ZH = ("到达", "来到", "抵达", "走进", "走入", "返回", "回到", "前往", "赶往", "去往", "进了", "出了")
_MOVE_VERBS_EN = ("arrive", "arrived", "reach", "reached", "enter", "entered", "return to", "returned to", "go to", "went to")


def _present_names(req: object) -> Set[str]:
    cont = getattr(req, "continuity", None) or {}
    names: Set[str] = set()
    for p in cont.get("present") or []:
        if isinstance(p, dict) and p.get("name"):
            names.add(str(p["name"]))
    ch = getattr(req, "character", None)
    if ch is not None and getattr(ch, "name", ""):
        names.add(str(ch.name))
    return names


def violation(text: str, req: object, locale: str = "zh") -> str:
    """返回非空字符串表示违反连续性，应降级到模板。"""
    # 0) 年龄/常理硬检查：0岁被家长安排购物之类，直接判废降级。
    try:
        from .. import logic_rules

        age_leak = logic_rules.violation(text, req, locale)
        if age_leak:
            return "AGE_LOGIC:" + age_leak
    except Exception:
        pass
    cont = getattr(req, "continuity", None) or {}
    # 0.5) 不在场家人：不得出现为现场人物；记忆/书信提及允许。
    absent = [p for p in (cont.get("absent_family") or []) if isinstance(p, dict) and p.get("name")]
    if absent and text:
        for p in absent:
            name = str(p.get("name") or "")
            if not name:
                continue
            for m in re.finditer(re.escape(name), text):
                ctx = text[max(0, m.start() - 14): m.end() + 22]
                if re.search(r"想起|梦见|记得|念着|惦记|梦到|收到[^。！？]{0,8}信|来信", ctx):
                    continue
                return "ABSENT_FAMILY:{}".format(name)
        if not cont.get("at_home"):
            for generic in ("母亲", "父亲", "娘", "爹", "阿母", "阿父"):
                for m in re.finditer(generic, text):
                    ctx = text[max(0, m.start() - 12): m.end() + 24]
                    if re.search(r"想起|梦见|记得|念着|惦记|梦到|收到[^。！？]{0,8}信|来信", ctx):
                        continue
                    if re.search(r"(说|问|把|递|站|坐|在|笑|看|叫|让|催|端|拿|做|煮|走|来|回|等|骂|叹|哭|应|答)", ctx):
                        return "ABSENT_FAMILY:{}".format(generic)
    current = str(cont.get("location") or "")
    current_id = None
    world = getattr(req, "world", None)
    if world is not None and getattr(world, "location", None) is not None:
        current_id = getattr(world.location, "location_id", None)

    # 1) 不得写成已经到达另一个地点
    def aliases(info: dict) -> Set[str]:
        out: Set[str] = set()
        for raw in (info.get("name_zh", ""), info.get("name_en", "")):
            for part in re.split(r"[·,，]", str(raw)):
                part = part.strip()
                if len(part) >= 2:
                    out.add(part)
        return out

    cur_info = locations.LOCATIONS.get(str(current_id or ""), {})
    cur_aliases = aliases(cur_info) | ({current} if current else set())
    for loc_id, info in locations.LOCATIONS.items():
        if loc_id == current_id:
            continue
        labels = aliases(info)
        for label in labels:
            if not label or label == current or label in cur_aliases:
                continue
            for verb in _MOVE_VERBS_ZH + _MOVE_VERBS_EN:
                if re.search(re.escape(verb) + r"[^。！？\n]{0,10}" + re.escape(label), text or ""):
                    return "OTHER_LOCATION:{}".format(label)
                if re.search(re.escape(label) + r"[^。！？\n]{0,6}" + re.escape(verb), text or ""):
                    return "OTHER_LOCATION:{}".format(label)

    # 2) [SPEAK:名] 与中文具名者必须在事实包/在场名单内（G2/G4 之外的兜底）
    #    只对中文做名字白名单；英文名字多为拼音、无法判定，与 G4 一致跳过，避免误杀。
    if locale == "zh":
        allowed_speakers = _present_names(req)
        fact_pack = getattr(req, "fact_pack", None)
        if fact_pack is not None:
            for fact in getattr(fact_pack, "facts", ()):
                if getattr(fact, "kind", "") in ("person", "place"):
                    allowed_speakers.add(str(getattr(fact, "value", "")))
        for speaker in re.findall(r"\[SPEAK:([^\]]{1,24})\]", text or ""):
            sp = speaker.strip()
            if not sp or sp in COMMON_SPEAKERS_ZH:
                continue
            if any(sp in a or a in sp for a in allowed_speakers if len(a) >= 2):
                continue
            return "ABSENT_SPEAKER:{}".format(sp)

    if locale == "zh":
        allowed = _present_names(req)
        fact_pack = getattr(req, "fact_pack", None)
        if fact_pack is not None:
            for fact in getattr(fact_pack, "facts", ()):
                if getattr(fact, "kind", "") in ("person", "place"):
                    allowed.add(str(getattr(fact, "value", "")))
        for name in extract_name_candidates(text or "", "zh"):
            if name in allowed or any(name in a or a in name for a in allowed if len(a) >= 2):
                continue
            # 常见身份/泛称不是具名者，交给 G4 处理
            if name in COMMON_SPEAKERS_ZH:
                continue
            return "ABSENT_PERSON:{}".format(name)
    return ""
