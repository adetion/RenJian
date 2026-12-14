"""全上下文一致性守卫。

目标：在场景生成后、落库/下发前，快速找出**可判定的上下文矛盾**，并做
**保留正文的局部修正**，而不是整段丢弃或回退模板。

覆盖：
- 年龄/常理（复用 logic_rules）；
- 跨地点跳变、不在场具名者（复用 continuity）；
- 季节/天气与当前地点矛盾；
- 同段内的昼夜/天气自相矛盾；
- 动作确定性结果（blocked / move / item）与正文相反；
- 与上一场结尾的机械重复；
- 正文自称年龄与角色年龄不符。

修正原则：
1. 只替换出问题的句子/短语，保留其余正文与段落顺序；
2. 不删除正文、不改写无事段落、不阻塞 SSE；
3. 无法安全判定的问题只记录，不擅自删改。
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .. import logic_rules
from . import continuity

_SEASON_WORDS = {"春": ("春", "spring"), "夏": ("夏", "summer"), "秋": ("秋", "autumn", "fall"), "冬": ("冬", "winter")}
_WEATHER_CLEAR = ("晴", "clear", "sunny", "日头")
_WEATHER_RAIN = ("雨", "rain", "下雨", "落雨", "雨点", "暴雨", "大雨")
_SNOW_WORDS = ("雪", "snow", "积雪", "大雪", "落雪")
_DARK_WORDS = ("天黑", "夜色", "夜里", "入夜", "暮色", "黄昏", "日头落山", "月上")
_LIGHT_WORDS = ("天刚亮", "天亮了", "清晨", "早晨", "日出", "日头正", "正午", "晌午")
_ANACHRONISM = ("手机", "电话", "汽车", "火车", "飞机", "电脑", "网络", "微信", "电灯", "钟表", "身份证", "护照")
_SENTENCE_RE = re.compile(r"[^。！？!?；;\n]+[。！？!?；;]?|\n")
# 身份/泛称不是具体人名，不能因 continuity 的“具名者不在场”而改写。
_INTROSPECTIVE = (
    "想起", "忆起", "念及", "想到", "记起", "记得", "梦见", "梦到",
    "仿佛", "似乎", "听说", "来信", "信中", "忆及", "挂念", "惦记",
)
_PRESENCE_VERBS = (
    "对", "向", "问", "叫住", "递给", "交给", "递给", "握住", "拉着",
    "看见", "看着", "望向", "站在", "坐在", "躺在", "抱住", "扶住",
    "拜见", "见礼", "作揖", "点头", "摇头", "笑", "哭",
)
GENERIC_ROLES = {
    "士子", "里正", "里胥", "邻人", "路人", "老人", "老妇", "妇人", "男子", "女子",
    "少年", "孩子", "孩童", "商贩", "商人", "船夫", "农夫", "农人", "工匠", "主人",
    "客人", "仆人", "婢女", "小吏", "吏人", "官人", "医者", "巫者", "僧人", "道士",
    "家人", "家里人", "众人", "旁人", "熟人", "生人", "外乡人", "同乡", "乡人",
}


def _sentences(text: str) -> List[str]:
    return [m.group(0) for m in _SENTENCE_RE.finditer(text or "") if m.group(0).strip()]


def _join(sentences: Sequence[str]) -> str:
    return "".join(sentences)


def _norm_season(value: Any) -> str:
    raw = str(value or "")
    for zh, words in _SEASON_WORDS.items():
        if any(w and w in raw.lower() for w in words):
            return zh
    return ""


def _ctx(req: Any, action_result: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    world = getattr(req, "world", None)
    loc = getattr(world, "location", None) if world is not None else None
    ch = getattr(req, "character", None)
    cont = getattr(req, "continuity", None) or {}
    age: Optional[float] = None
    try:
        age = float(getattr(ch, "age_gy", 0.0) or 0.0) if ch is not None else None
    except Exception:
        age = None
    present = []
    for p in cont.get("present") or []:
        if isinstance(p, dict) and p.get("name"):
            present.append(str(p["name"]))
    absent = [str(p.get("name")) for p in (cont.get("absent_family") or []) if isinstance(p, dict) and p.get("name")]
    effects = list((action_result or {}).get("effects") or [])
    return {
        "age": age,
        "location_id": str(getattr(loc, "location_id", "") or "") if loc is not None else "",
        "location_name": str(getattr(loc, "name", "") or "") if loc is not None else str(cont.get("location") or ""),
        "season": _norm_season(getattr(loc, "season_label", "") if loc is not None else cont.get("season")),
        "weather": str(getattr(loc, "weather", "") or "") if loc is not None else "",
        "present": present,
        "absent": absent,
        "last_text": str(cont.get("last_scene_text") or ""),
        "effects": effects,
    }


def _issue(kind: str, sentence: str, detail: str = "", hard: bool = False) -> Dict[str, Any]:
    return {"kind": kind, "sentence": sentence, "detail": detail, "hard": bool(hard)}


def _safe_sentence(age: Optional[float], locale: str) -> str:
    if locale == "en":
        if age is not None and age < 3:
            return "Someone in the household carries you, and you simply watch what is in front of you."
        return "You stay where the household can see you and do not go off alone."
    if age is None:
        return "你留在原地，没有独自走开。"
    if age < 3:
        return "家里人把你抱在怀里，你只看着眼前的情形。"
    if age < 7:
        return "你跟在长辈身边，没有独自走开。"
    if age < 15:
        return "你没有独自远行，只留在长辈看得见的地方。"
    return "你没有自行提亲，只把这话听在耳里。"


def _is_generic_role(name: str) -> bool:
    name = str(name or "").strip()
    if not name:
        return False
    if name in GENERIC_ROLES:
        return True
    return any(role in name for role in GENERIC_ROLES if len(role) >= 2)


def _is_introspective(sentence: str) -> bool:
    return any(w in sentence for w in _INTROSPECTIVE)


def _has_presence_action(sentence: str) -> bool:
    return any(w in sentence for w in _PRESENCE_VERBS)


def normalize_dialogue(text: str) -> str:
    """把模型泄漏的 [SPEAK:名] 标记改为中文引语标记，避免原样出现在正文。"""
    return re.sub(r"\[SPEAK:([^\]]{1,24})\]\s*", lambda m: "〔%s〕" % m.group(1).strip(), text or "")


def audit_text(text: str, req: Any, locale: str = "zh", action_result: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """返回问题列表；不修改文本。"""
    text = text or ""
    if not text.strip():
        return []
    ctx = _ctx(req, action_result)
    issues: List[Dict[str, Any]] = []
    age = ctx["age"]
    for sentence in _sentences(text):
        if not sentence.strip():
            continue
        leak = ""
        try:
            leak = logic_rules.violation(sentence, req, locale)
        except Exception:
            leak = ""
        if leak:
            issues.append(_issue("age", sentence, leak, hard=True))
            continue
        try:
            cleak = continuity.violation(sentence, req, locale)
        except Exception:
            cleak = ""
        if cleak:
            if cleak.startswith("OTHER_LOCATION"):
                issues.append(_issue("location", sentence, cleak, hard=True))
            elif cleak.startswith("ABSENT_FAMILY") or cleak.startswith("ABSENT_PERSON") or cleak.startswith("ABSENT_SPEAKER"):
                detail_name = ""
                m = re.search(r"ABSENT_(?:FAMILY|PERSON|SPEAKER):(.+)$", cleak)
                if m:
                    detail_name = m.group(1).strip()
                # 「想起/梦见/听说母亲」是合法回忆，不等于把不在场者写成现场；
                # 只有出现现场动作/对白式在场动作时才改写，避免把完整叙事改成复读句。
                if _is_introspective(sentence) and not _has_presence_action(sentence):
                    continue
                if not _is_generic_role(detail_name):
                    issues.append(_issue("absent", sentence, cleak, hard=False))
        # 季节/天气与当前地点的硬矛盾
        low = sentence.lower()
        season = ctx["season"]
        if season:
            other = [k for k, words in _SEASON_WORDS.items() if k != season and any(w and w in low for w in words)]
            if other and (season in sentence or any(w and w in low for w in _SEASON_WORDS[season])):
                issues.append(_issue("season", sentence, "context=%s text=%s" % (season, "/".join(other)), hard=False))
            if season == "夏" and any(w in sentence for w in _SNOW_WORDS + ("寒风", "冰封")):
                issues.append(_issue("season", sentence, "summer_snow", hard=False))
        weather = ctx["weather"]
        if weather:
            rain_ctx = any(w in weather.lower() for w in ("雨", "rain"))
            clear_ctx = any(w in weather.lower() for w in ("晴", "clear", "sunny"))
            if clear_ctx and any(w in sentence for w in _WEATHER_RAIN + _SNOW_WORDS):
                issues.append(_issue("weather", sentence, "context_clear", hard=False))
            if rain_ctx and any(w in sentence for w in ("晴空", "日头正烈", "烈日", "万里无云")):
                issues.append(_issue("weather", sentence, "context_rain", hard=False))
        # 同段昼夜/天气自相矛盾
        if any(w in sentence for w in _LIGHT_WORDS) and any(w in sentence for w in _DARK_WORDS):
            issues.append(_issue("internal_time", sentence, "light_and_dark", hard=False))
        # 自称年龄
        m = re.search(r"(?:你|我)(?:今年|已经|才)?\s*([0-9一二三四五六七八九十百零〇两]+)\s*岁", sentence)
        if m and age is not None:
            raw = m.group(1)
            try:
                num = int(raw)
            except ValueError:
                num = _cn_number(raw)
            if num is not None and abs(float(num) - float(age)) >= 3.0:
                issues.append(_issue("self_age", sentence, "text=%s actual=%.1f" % (raw, age), hard=False))
        # 明显时代错置
        if any(w in sentence for w in _ANACHRONISM):
            issues.append(_issue("anachronism", sentence, "word", hard=False))
    # 动作结果相反
    effects = ctx["effects"]
    blocked = [e for e in effects if str(e.get("kind") or "") == "blocked"]
    if blocked:
        success = re.compile(r"(?:你|我)(?:已经|终于|顺利|把[^。！？]{0,8})?(?:补好|做好|做成|办成|成功|得到|拿到|买下|卖出|进了|到了|完成|带回|收获)")
        for sentence in _sentences(text):
            if success.search(sentence) and not re.search(r"(?:没|没有|未|不成|无法|不能)", sentence):
                issues.append(_issue("action", sentence, "blocked_but_success", hard=True))
    gained = [e for e in effects if str(e.get("kind") or "") in ("item", "grain", "wealth") and float(e.get("delta") or 0) >= 0]
    if gained:
        for sentence in _sentences(text):
            if re.search(r"(?:空手|什么也没得到|一无所获|没能拿到|没得到)", sentence):
                issues.append(_issue("action", sentence, "gain_but_empty", hard=False))
    # 上一场结尾重复
    last = ctx["last_text"].strip()
    if last:
        tail = last[-18:]
        if len(tail) >= 8 and tail in text:
            issues.append(_issue("repeat", tail, "repeats_last_scene", hard=False))
    return issues


def _cn_number(raw: str) -> Optional[int]:
    digits = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
    if not raw:
        return None
    if raw.isdigit():
        return int(raw)
    if "十" in raw:
        left, _, right = raw.partition("十")
        tens = digits.get(left, 1) if left else 1
        ones = digits.get(right, 0) if right else 0
        return tens * 10 + ones
    if len(raw) == 1:
        return digits.get(raw)
    return None


def _replace_location(sentence: str, ctx: Dict[str, Any], locale: str = "zh") -> str:
    current = ctx.get("location_name") or ""
    if locale == "en":
        return "You are still where you were; you have not gone elsewhere."
    if not current:
        return "你仍在原处，没有走到别处。"
    # 去掉「到达/来到 X」句中的 X，改为想起/仍在此地
    return "你仍在%s，没有走到别处。" % current


def _patch_sentence(sentence: str, issue: Dict[str, Any], ctx: Dict[str, Any], locale: str) -> str:
    kind = issue.get("kind")
    if kind == "age":
        return _safe_sentence(ctx.get("age"), locale)
    if kind == "location":
        return _replace_location(sentence, ctx, locale)
    if kind == "absent":
        # 保留「想起」语义，不把不在场的人写成现场动作
        name = ""
        m = re.search(r"ABSENT_(?:FAMILY|PERSON|SPEAKER):(.+)$", str(issue.get("detail") or ""))
        if m:
            name = m.group(1).strip()
        if locale == "en":
            return ("You remember %s, but they are not here." % name) if name else "You remember someone who is not here, and do not mistake them for a person present."
        return ("你想起%s，眼前并没有这个人。" % name) if name else "你想起一位不在眼前的人，没有把话错认成现场。"
    if kind in ("season", "weather"):
        if locale == "en" and kind == "season":
            return "The season and weather remain those of this moment."
        current = ctx.get("season") or ""
        if kind == "season" and current:
            # 把错误季节词换成当前季节；雪景在夏季改为雨/热
            out = sentence
            for k, words in _SEASON_WORDS.items():
                if k == current:
                    continue
                for w in words:
                    if w and w in out.lower():
                        out = re.sub(re.escape(w), current, out, flags=re.IGNORECASE)
            if current == "夏":
                out = out.replace("大雪", "急雨").replace("积雪", "积水").replace("雪", "雨").replace("寒风", "热风").replace("冰封", "暑气")
            return out
        return "眼前的天色与这一刻的天气一致，没有另起一场风雨。" if locale == "zh" else "The light and weather remain those of this moment."
    if kind == "internal_time":
        return "这一刻的天色仍是眼前的样子，没有忽然换了一个时辰。" if locale == "zh" else "The light remains that of this moment; the hour has not suddenly changed."
    if kind == "action":
        if "gain_but_empty" in str(issue.get("detail")):
            return "你确实有所得，只是没有张扬。" if locale == "zh" else "You did gain something, though you did not make a show of it."
        return "这件事没有做成，你只把结果看在眼里。" if locale == "zh" else "It did not succeed; you simply see the result."
    if kind == "anachronism":
        # 不删整句；去掉明显不属于此世的物件词，保留人物与动作
        out = sentence
        for w in _ANACHRONISM:
            out = out.replace(w, "随身之物" if locale == "zh" else "a personal belonging")
        return out
    if kind == "repeat":
        return "你接着往下看，没有把方才的话又说一遍。" if locale == "zh" else "You keep reading, without repeating what was just said."
    if kind == "duplicate":
        return "你接着往下看。" if locale == "zh" else "You keep watching."
    if kind == "speaker":
        m = re.search(r"unknown_speaker:(.+)$", str(issue.get("detail") or ""))
        name = m.group(1).strip() if m else ""
        if name:
            if locale == "en":
                return sentence.replace("〔%s〕" % name, "〔someone in the household〕").replace("[SPEAK:%s]" % name, "[SPEAK:someone in the household]")
            return sentence.replace("〔%s〕" % name, "〔家里人〕").replace("[SPEAK:%s]" % name, "[SPEAK:家里人]")
        return sentence
    return sentence


def patch_text(text: str, issues: Iterable[Dict[str, Any]], req: Any, locale: str = "zh", action_result: Optional[Dict[str, Any]] = None) -> Tuple[str, int]:
    """局部修正；返回 (修正文本, 实际替换句数)。保留无问题句子。"""
    if not text or not issues:
        return text, 0
    ctx = _ctx(req, action_result)
    by_sentence = {}
    for issue in issues:
        s = str(issue.get("sentence") or "")
        if s:
            by_sentence.setdefault(s, issue)
    if not by_sentence:
        return text, 0
    out: List[str] = []
    replaced = 0
    for sentence in _sentences(text):
        issue = by_sentence.get(sentence)
        if issue is None:
            out.append(sentence)
            continue
        patched = _patch_sentence(sentence, issue, ctx, locale)
        if patched != sentence:
            replaced += 1
        out.append(patched)
    return _join(out), replaced


def patch_leak(text: str, leak: str, req: Any, locale: str = "zh") -> str:
    """Narrator 连续性硬命中时的局部修补；不整段替换。"""
    issues = [x for x in audit_text(text, req, locale) if x.get("hard")]
    if not issues:
        sents = _sentences(text)
        if not sents:
            return text
        kind = "age" if str(leak).startswith("AGE_LOGIC") else ("location" if str(leak).startswith("OTHER_LOCATION") else "absent")
        issues = [_issue(kind, sents[0], str(leak), hard=True)]
    patched, _ = patch_text(text, issues, req, locale)
    return patched


def _allowed_speakers(req: Any) -> set:
    allowed = set()
    ch = getattr(req, "character", None)
    if ch is not None and getattr(ch, "name", ""):
        allowed.add(str(ch.name))
    cont = getattr(req, "continuity", None) or {}
    for p in cont.get("present") or []:
        if isinstance(p, dict) and p.get("name"):
            allowed.add(str(p["name"]))
    fp = getattr(req, "fact_pack", None)
    if fp is not None:
        for fact in getattr(fp, "facts", ()) or ():
            if str(getattr(fact, "kind", "")) in ("person", "place"):
                allowed.add(str(getattr(fact, "value", "")))
    try:
        from jiazu_kernel.narrative import COMMON_SPEAKERS_ZH

        allowed.update(str(x) for x in COMMON_SPEAKERS_ZH)
    except Exception:
        allowed.update(("你", "我", "母亲", "父亲", "娘", "爹", "家里人", "老人", "路人", "邻人"))
    allowed.update(GENERIC_ROLES)
    return allowed


def audit_scene(blocks: Sequence[Dict[str, Any]], req: Any, locale: str = "zh") -> List[Dict[str, Any]]:
    """场景级检查：跨段重复句、对话说话人白名单。"""
    texts: List[str] = []
    for blk in blocks or []:
        for para in (blk.get("body") or []):
            if isinstance(para, dict) and str(para.get("text") or "").strip():
                texts.extend(_sentences(str(para.get("text") or "")))
    issues: List[Dict[str, Any]] = []
    seen: Dict[str, int] = {}
    for sentence in texts:
        key = re.sub(r"\s+", "", sentence)
        if len(key) >= 10 and key in seen:
            item = _issue("duplicate", sentence, "duplicated_scene_sentence", hard=False)
            item["occurrence"] = seen[key]
            issues.append(item)
            seen[key] += 1
        else:
            seen[key] = 1
    if locale == "zh":
        allowed = _allowed_speakers(req)
        for sentence in texts:
            for m in re.finditer(r"〔([^〕]{1,16})〕", sentence):
                name = m.group(1).strip()
                if not name or name in allowed:
                    continue
                if any(name in a or a in name for a in allowed if len(a) >= 2):
                    continue
                issues.append(_issue("speaker", sentence, "unknown_speaker:%s" % name, hard=False))
                break
            for m in re.finditer(r"\[SPEAK:([^\]]{1,16})\]", sentence):
                name = m.group(1).strip()
                if name and name not in allowed and not any(name in a for a in allowed if len(a) >= 2):
                    issues.append(_issue("speaker", sentence, "unknown_speaker:%s" % name, hard=False))
                    break
    return issues


def review_blocks(blocks: Sequence[Dict[str, Any]], req: Any, locale: str = "zh", action_result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """审阅并局部修正场景 blocks；返回 {blocks, meta}。不抛异常。"""
    checked = 0
    all_issues: List[Dict[str, Any]] = []
    repaired = 0
    out: List[Dict[str, Any]] = []
    for blk in blocks or []:
        new_blk = dict(blk)
        body = []
        for para in (blk.get("body") or []):
            if not isinstance(para, dict):
                body.append(para)
                continue
            text = normalize_dialogue(str(para.get("text") or ""))
            if not text.strip():
                body.append(para)
                continue
            if text != str(para.get("text") or ""):
                para = dict(para)
                para["text"] = text
            checked += 1
            issues = audit_text(text, req, locale, action_result)
            if issues:
                fixed, n = patch_text(text, issues, req, locale, action_result)
                if n:
                    repaired += n
                    all_issues.extend(issues)
                    new_para = dict(para)
                    new_para["text"] = fixed
                    body.append(new_para)
                    continue
            body.append(para)
        new_blk["body"] = body
        out.append(new_blk)
    # 场景级：跨段重复句、对话说话人
    scene_issues = audit_scene(out, req, locale)
    if scene_issues:
        for issue in scene_issues:
            target = str(issue.get("sentence") or "")
            if not target:
                continue
            if issue.get("kind") == "duplicate":
                want = int(issue.get("occurrence") or 1)
                count = 0
                for blk in out:
                    for para in (blk.get("body") or []):
                        if not isinstance(para, dict):
                            continue
                        text = str(para.get("text") or "")
                        if target not in text:
                            continue
                        if count == want:
                            fixed, n = patch_text(text, [issue], req, locale, action_result)
                            if n:
                                para["text"] = fixed
                                repaired += n
                                all_issues.append(issue)
                        count += 1
            else:
                for blk in out:
                    for para in (blk.get("body") or []):
                        if not isinstance(para, dict):
                            continue
                        text = str(para.get("text") or "")
                        if target not in text:
                            continue
                        fixed, n = patch_text(text, [issue], req, locale, action_result)
                        if n:
                            para["text"] = fixed
                            repaired += n
                            all_issues.append(issue)
    return {
        "blocks": out,
        "meta": {
            "checked": checked,
            "issues": len(all_issues),
            "repaired": repaired,
            "kinds": sorted({str(x.get("kind")) for x in all_issues}),
            "sceneIssues": len(scene_issues),
        },
    }


__all__ = ["audit_text", "patch_text", "patch_leak", "review_blocks"]
