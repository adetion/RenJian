"""《人间》叙事层纯函数（P0）。

本模块只做**纯计算**，供内核、API 服务与测试共用：

- 视口分档与单屏文本预算（docs/05 05.6.6、docs/06 06.3）
- 分屏（``split_screens`` / ``plan_screens``，R1–R6 的可判定子集）
- 事实包 FactPack（docs/05 05.3.2：双语唯一真相源，sha256 规范化 JSON）
- 闸门 G1/G2/G5 与 G6 结构占位（docs/05 05.8）
- 现代词 / 穿越词 / 前世记忆禁词表（docs/05 05.7.6、05.8、05.9）

铁律（docs/16 §4）：
- ``from __future__ import annotations``，代码需在 Python 3.8 上可运行；
- 不得 import httpx / fastapi / sqlalchemy，不得做 I/O；
- LLM 客户端只允许放在 ``apps/api/jiazu_api/llm/``；
- 时间、随机、网络一律由参数注入（本模块不读时钟）。

术语：
- ``ZH`` 按汉字数计（数字串按 1 字计），``EN`` 按词数计（连字符词算 1 词）。
- 视口：S1 手机竖屏（≤479px）、S2 平板/横屏（480–899px）、S3 桌面（≥900px）。
- 严格预算：300 / 120 / 80（单屏 / 段落 / 单次对话，S1 中文）。
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from . import balance
from .contracts import Fact, FactPack, GateName, GateResult

# ---------------------------------------------------------------------------
# 视口与文本预算（docs/05 05.6.6）
# ---------------------------------------------------------------------------

VIEWPORT_S1_MAX_PX = 479
VIEWPORT_S2_MAX_PX = 899

#: 英文单屏词数上限（docs/05 05.11.9 与 05.6.6 对齐）
EN_SCREEN_BUDGET = {"S1": 200, "S2": 380, "S3": 760}

#: 段落上限（中文汉字 / 英文词）
ZH_PARAGRAPH_CAP = {"S1": 120, "S2": 160, "S3": 200}
EN_PARAGRAPH_CAP = {"S1": 80, "S2": 110, "S3": 140}

#: 单次对话上限（中文汉字 / 英文词）
ZH_DIALOGUE_CAP = {"S1": 80, "S2": 100, "S3": 120}
EN_DIALOGUE_CAP = {"S1": 50, "S2": 65, "S3": 80}

#: 单次内心独白上限（docs/05 05.6.6）
ZH_INNER_CAP = {"S1": 60, "S2": 80, "S3": 100}
EN_INNER_CAP = {"S1": 40, "S2": 50, "S3": 60}

#: 英文场景总量上限（词，docs/05 05.11.9；中文用 balance.SCENE_TOTAL_MAX_HANZI）
EN_SCENE_TOTAL_MAX_WORDS = 700

#: R6 提前收：达到 85% 上限且已过语义边界即可分屏
R6_RATIO = 0.85

#: 「继续」钩子三种合法形态
HOOK_KINDS = ("act", "q", "object")

#: 末屏「你可做」动作钩子（不是旁白悬念，而是给玩家的动作）
DEFAULT_ACTION_HOOK = {
    "zh": "（你可做：看，问，走。）",
    "en": "(You may: look, ask, go.)",
}

#: 屏间/段间分隔
PARAGRAPH_SEP = "\n"

_ZH_SENTENCE_END = "。！？!?…"
_CLOSING_MARKS = "」』”’）)】]"
_ZH_CLAUSE_BREAK = "，；：、,;:"
_WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*")
_HAN_RE = re.compile(r"[\u4e00-\u9fff]")
_EN_SENTENCE_RE = re.compile(r"[^.!?]*[.!?]+[\"')\]]*|[^.!?]+$")
_ZH_SENTENCE_RE = re.compile(
    r"[^。！？!?…]*[。！？!?…]+[」』”’）)】\]]*|[^。！？!?…]+$"
)


def Viewport(width_px: int) -> str:
    """按视口宽度返回档位：``S1`` 手机竖屏 / ``S2`` 平板横屏 / ``S3`` 桌面。"""

    try:
        width = int(width_px)
    except (TypeError, ValueError):
        width = 390
    if width <= VIEWPORT_S1_MAX_PX:
        return "S1"
    if width <= VIEWPORT_S2_MAX_PX:
        return "S2"
    return "S3"


def _normalize_viewport(viewport: Any) -> str:
    """接受 ``S1/S2/S3``、``s1``、或像素宽度（int），统一为视口档位。"""

    if isinstance(viewport, (int, float)):
        return Viewport(int(viewport))
    text = str(getattr(viewport, "value", viewport)).strip().upper()
    if text in ("S1", "S2", "S3"):
        return text
    if text in ("MOBILE", "PHONE", "MOBILE_PORTRAIT"):
        return "S1"
    if text in ("TABLET", "LANDSCAPE"):
        return "S2"
    if text in ("DESKTOP",):
        return "S3"
    try:
        return Viewport(int(text))
    except (TypeError, ValueError):
        return "S1"


def _normalize_locale(locale: Any) -> str:
    value = str(getattr(locale, "value", locale)).strip().lower()
    return "en" if value.startswith("en") else "zh"


def count_han(text: str) -> int:
    """汉字计数口径：汉字逐字计，连续数字串按 1 字计（docs/05 05.6.6 二）。"""

    if not text:
        return 0
    han = len(_HAN_RE.findall(text))
    digits = len(re.findall(r"\d+", text))
    return han + digits


def count_words(text: str) -> int:
    """英文词数口径：空格分词，连字符词算 1 词（docs/05 05.6.6 二）。"""

    if not text:
        return 0
    return len(_WORD_RE.findall(text))


def weight(text: str, locale: Any = "zh") -> int:
    """按语言计算文本权重（中文汉字数 / 英文词数）。"""

    return count_han(text or "") if _normalize_locale(locale) == "zh" else count_words(text or "")


def screen_budget(viewport: Any = "S1", locale: Any = "zh") -> int:
    """单屏预算：中文取 ``balance.SCREEN_BUDGET_HANZI``，英文取 200/380/760 词。"""

    vp = _normalize_viewport(viewport)
    if _normalize_locale(locale) == "zh":
        return int(balance.SCREEN_BUDGET_HANZI[vp])
    return int(EN_SCREEN_BUDGET[vp])


def paragraph_cap(viewport: Any = "S1", locale: Any = "zh") -> int:
    vp = _normalize_viewport(viewport)
    return int(ZH_PARAGRAPH_CAP[vp] if _normalize_locale(locale) == "zh" else EN_PARAGRAPH_CAP[vp])


def dialogue_cap(viewport: Any = "S1", locale: Any = "zh") -> int:
    vp = _normalize_viewport(viewport)
    return int(ZH_DIALOGUE_CAP[vp] if _normalize_locale(locale) == "zh" else EN_DIALOGUE_CAP[vp])


def inner_cap(viewport: Any = "S1", locale: Any = "zh") -> int:
    vp = _normalize_viewport(viewport)
    return int(ZH_INNER_CAP[vp] if _normalize_locale(locale) == "zh" else EN_INNER_CAP[vp])


def scene_total_max(locale: Any = "zh") -> int:
    """场景总量上限：中文 2000 字（全场硬上限），英文 700 words。"""

    return (
        int(balance.SCENE_TOTAL_MAX_HANZI)
        if _normalize_locale(locale) == "zh"
        else int(EN_SCENE_TOTAL_MAX_WORDS)
    )


def scene_total_ok(text: str, locale: Any = "zh") -> bool:
    return weight(text or "", locale) <= scene_total_max(locale)


# ---------------------------------------------------------------------------
# 分屏（docs/05 05.6.6 三：R1–R6 的可判定子集）
# ---------------------------------------------------------------------------


def _split_sentences(text: str, locale: str) -> List[str]:
    """按句末标点切句；句末标点（含收尾引号）保留在句子上，绝不丢弃字符。"""

    if not text:
        return []
    if locale == "en":
        return [p for p in _EN_SENTENCE_RE.findall(text) if p and p.strip()]
    return [p for p in _ZH_SENTENCE_RE.findall(text) if p and p.strip()]


def _take_zh_prefix(text: str, start: int, cap: int) -> int:
    """从 ``start`` 起累计至多 ``cap`` 个汉字/数字，返回结束下标（不含）。"""

    counted = 0
    i = start
    while i < len(text):
        ch = text[i]
        if _HAN_RE.match(ch) or ch.isdigit():
            if counted >= cap:
                break
            counted += 1
        i += 1
    return i


def _take_en_prefix(text: str, start: int, cap: int) -> int:
    """从 ``start`` 起累计至多 ``cap`` 个英文词，返回结束下标（不含）。"""

    counted = 0
    end = start
    for match in _WORD_RE.finditer(text, start):
        if counted >= cap:
            break
        counted += 1
        end = match.end()
    return max(end, start)


def _split_overlong(sentence: str, cap: int, locale: str) -> List[str]:
    """超长单句的兜底切分：先在分句标点/空格回退，只有万不得已才硬切。

    正常文本不会走到这里（段落上限 120 字 < 单屏上限 300 字）；此函数保证
    「单屏 ≤ budget」在病态输入下仍成立，且输出按顺序拼回等于原句（丢失的
    仅可能是一个切分处的空格）。
    """

    pieces: List[str] = []
    rest = sentence
    guard = 0
    while rest and guard < 10_000:
        guard += 1
        if weight(rest, locale) <= cap:
            pieces.append(rest)
            break
        if locale == "zh":
            end = _take_zh_prefix(rest, 0, cap)
            if end >= len(rest):
                pieces.append(rest)
                break
            floor = max(1, int(end * 0.5))
            cut = -1
            for i in range(end - 1, floor - 1, -1):
                if rest[i] in _ZH_CLAUSE_BREAK + _ZH_SENTENCE_END:
                    cut = i + 1
                    break
            if cut <= 0:
                cut = end
            pieces.append(rest[:cut])
            rest = rest[cut:]
        else:
            end = _take_en_prefix(rest, 0, cap)
            if end >= len(rest):
                pieces.append(rest)
                break
            space = rest.rfind(" ", 0, end)
            cut = space + 1 if space > 0 else end
            pieces.append(rest[:cut].rstrip())
            rest = rest[cut:].lstrip()
    return [p for p in pieces if p]


def _clamp_paragraph(paragraph: str, cap: int, locale: str) -> List[str]:
    """把超长段落按句（必要时按分句）切成 ≤cap 的块；不跨段合并。"""

    paragraph = paragraph.strip()
    if not paragraph:
        return []
    if weight(paragraph, locale) <= cap:
        return [paragraph]

    units: List[str] = []
    for sentence in _split_sentences(paragraph, locale):
        if weight(sentence, locale) > cap:
            units.extend(_split_overlong(sentence, cap, locale))
        else:
            units.append(sentence)

    chunks: List[str] = []
    cur = ""
    cur_w = 0
    for unit in units:
        uw = weight(unit, locale)
        if cur and cur_w + uw > cap:
            chunks.append(cur)
            cur, cur_w = "", 0
        cur = _join_piece(cur, unit, locale)
        cur_w += uw
    if cur:
        chunks.append(cur)
    return chunks


def _join_piece(prev: str, piece: str, locale: str) -> str:
    if not prev:
        return piece
    if locale == "en" and prev and not prev[-1].isspace() and piece[:1] not in ",.;:!?)]":
        return prev + " " + piece
    return prev + piece


def _join_units(units: Sequence[Tuple[int, str]], locale: str) -> str:
    """把 (段落序号, 片段) 列表拼回文本：同段直连，跨段补换行（R1 保留段落）。"""

    out = ""
    prev_idx: Optional[int] = None
    for idx, chunk in units:
        if prev_idx is None:
            out = chunk
        elif prev_idx == idx:
            out = _join_piece(out, chunk, locale)
        else:
            out = out + PARAGRAPH_SEP + chunk
        prev_idx = idx
    return out


def split_screens(text: str, viewport: Any = "S1", locale: Any = "zh") -> List[str]:
    """把一段场景文本切成多屏（每屏 ≤ 单屏预算，R1–R6 可判定子集）。

    规则：
    - 只在段落/句子边界断屏（R1/R5）：句子不会被拆开；超长段落按句内分句切；
    - 单屏累计权重 ≤ ``screen_budget``（R2）；
    - 保留段落：同屏内的段落以换行分隔，跨屏不合并段落（R3）；
    - 只把视口当屏数参数，不重排内容；空文本返回 ``[]``，非空文本至少 1 屏。
    """

    loc = _normalize_locale(locale)
    vp = _normalize_viewport(viewport)
    cap = screen_budget(vp, loc)
    pcap = paragraph_cap(vp, loc)

    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not raw:
        return []

    units: List[Tuple[int, str]] = []
    unit_idx = 0
    for paragraph in re.split(r"\n+", raw):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        for chunk in _clamp_paragraph(paragraph, pcap, loc):
            # 每个「块」自带段落身份：超长段落被 clamp 切开后，块与块之间以
            # 换行分隔（等价 docs/05 05.6.6 的 clamp_paragraph），既不合并回超长段，
            # 也保证段落可见边界不丢失。
            units.append((unit_idx, chunk))
            unit_idx += 1

    screens: List[str] = []
    cur: List[Tuple[int, str]] = []
    cur_w = 0
    for unit in units:
        uw = weight(unit[1], loc)
        if cur and cur_w + uw > cap:
            screens.append(_join_units(cur, loc))
            cur, cur_w = [], 0
        cur.append(unit)
        cur_w += uw
    if cur:
        screens.append(_join_units(cur, loc))
    return [s for s in screens if s.strip()]


def plan_screens(
    beats: Sequence[str],
    viewport: Any = "S1",
    locale: Any = "zh",
    hooks: Optional[Sequence[str]] = None,
) -> List[str]:
    """一拍一屏（或一拍拆屏），并给末屏一个「你可做」动作钩子。

    - ``beats``：导演给出的拍序列（先分拍，再分屏，绝不允许「先写全文再切」）；
    - ``hooks``：可选的逐屏钩子（``act``/``q``/``object`` 三种合法形态的文本），
      未给时末屏使用 ``DEFAULT_ACTION_HOOK``；末屏不留悬念式钩子；
    - 若钩子放不进当前屏预算，则单独成非常短的末屏（仍 ≤ 预算）。
    """

    loc = _normalize_locale(locale)
    vp = _normalize_viewport(viewport)
    cap = screen_budget(vp, loc)
    hook_list = [str(h).strip() for h in (hooks or ()) if h and str(h).strip()]

    screens: List[str] = []
    for beat in beats or ():
        if beat is None or not str(beat).strip():
            continue
        screens.extend(split_screens(str(beat), vp, loc))
    if not screens:
        screens = [""]

    out: List[str] = []
    for idx, screen in enumerate(screens):
        is_last = idx == len(screens) - 1
        hook: Optional[str] = hook_list[idx] if idx < len(hook_list) else None
        if is_last and hook is None:
            hook = DEFAULT_ACTION_HOOK[loc]
        if hook:
            if weight(screen, loc) + weight(hook, loc) <= cap:
                screen = (screen + PARAGRAPH_SEP + hook) if screen else hook
                hook = None
            elif not screen:
                screen = hook
                hook = None
        out.append(screen)
        if hook:
            out.append(hook)
    return [s for s in out if s.strip()]


# ---------------------------------------------------------------------------
# 事实包（docs/05 05.3.2：双语唯一真相源，冻结后不可改）
# ---------------------------------------------------------------------------

FACT_KINDS = ("state", "event", "person", "place", "number", "memory")


def _fact_fields(fact: Any) -> Tuple[str, str, str]:
    if isinstance(fact, Fact):
        return str(fact.key), str(fact.value), str(fact.kind)
    if isinstance(fact, Mapping):
        key = fact.get("key", "")
        value = fact.get("value", "")
        kind = fact.get("kind", "state")
        return str(key), str(value), str(kind)
    key = getattr(fact, "key", "")
    value = getattr(fact, "value", "")
    kind = getattr(fact, "kind", "state")
    return str(key), str(value), str(kind)


def _canonical_facts(facts: Iterable[Any]) -> List[Dict[str, str]]:
    normalized: List[Dict[str, str]] = []
    seen = set()
    for fact in facts or ():
        key, value, kind = _fact_fields(fact)
        if kind not in FACT_KINDS:
            kind = "state"
        item = {"key": key, "value": value, "kind": kind}
        marker = (key, kind, value)
        if marker in seen:
            continue
        seen.add(marker)
        normalized.append(item)
    normalized.sort(key=lambda d: (d["key"], d["kind"], d["value"]))
    return normalized


def fact_pack_payload(scene_id: str, facts: Iterable[Any]) -> str:
    """规范化 JSON（键排序、紧凑分隔、不转义中文），hash 的唯一输入。"""

    payload = {
        "scene_id": str(scene_id),
        "facts": _canonical_facts(facts),
    }
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def build_fact_pack(scene_id: str, facts: Iterable[Any]) -> FactPack:
    """构建事实包；``hash = sha256(规范化 JSON)``（同样的事实永远同样的 hash）。"""

    canonical = _canonical_facts(facts)
    payload = json.dumps(
        {"scene_id": str(scene_id), "facts": canonical},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return FactPack(
        scene_id=str(scene_id),
        facts=tuple(Fact(key=f["key"], value=f["value"], kind=f["kind"]) for f in canonical),
        hash=digest,
        locale_neutral=True,
    )


def merge_facts(*groups: Iterable[Any]) -> Tuple[Fact, ...]:
    """合并多组事实（按 key/kind/value 去重，供请求事实包 + 场景事实合并）。"""

    merged: List[Fact] = []
    seen = set()
    for group in groups:
        for fact in group or ():
            key, value, kind = _fact_fields(fact)
            if kind not in FACT_KINDS:
                kind = "state"
            marker = (key, kind, value)
            if marker in seen:
                continue
            seen.add(marker)
            merged.append(Fact(key=key, value=value, kind=kind))
    merged.sort(key=lambda f: (f.key, f.kind, f.value))
    return tuple(merged)


def pack_to_json(pack: FactPack) -> str:
    """事实包序列化（落库 / 跨进程传递）；保留原 hash，不重算。"""

    payload = {
        "scene_id": pack.scene_id,
        "facts": [
            {"key": f.key, "value": f.value, "kind": f.kind}
            for f in pack.facts
        ],
        "hash": pack.hash,
        "locale_neutral": bool(pack.locale_neutral),
    }
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def pack_from_json(data: Any) -> FactPack:
    """事实包反序列化；若缺 hash 或 hash 与内容不符，按内容重算（不信任外部 hash）。"""

    raw = json.loads(data) if isinstance(data, (str, bytes)) else data
    scene_id = str(raw.get("scene_id", ""))
    facts = raw.get("facts") or []
    rebuilt = build_fact_pack(scene_id, facts)
    stored = raw.get("hash") or ""
    if stored and stored == rebuilt.hash:
        return FactPack(
            scene_id=scene_id,
            facts=rebuilt.facts,
            hash=stored,
            locale_neutral=bool(raw.get("locale_neutral", True)),
        )
    # hash 不可信：外部传入的 hash 与内容不符时，以内容重算值为准。
    return FactPack(
        scene_id=scene_id,
        facts=rebuilt.facts,
        hash=rebuilt.hash,
        locale_neutral=bool(raw.get("locale_neutral", True)),
    )


def fact_pack_from_request(req: Any) -> FactPack:
    """从 ``SceneRequest`` 抽取结构化事实，构建（或合并）事实包。

    narrator 的「事实包 → 提示」第一步；本函数不依赖 locale（双语同源）。
    """

    scene_id = getattr(req, "fact_pack", None)
    if scene_id is not None and getattr(scene_id, "scene_id", ""):
        base_scene_id = scene_id.scene_id
    else:
        command = getattr(req, "command", None)
        base_scene_id = str(getattr(command, "request_id", "") or "SC-UNKNOWN")

    facts: List[Fact] = []
    world = getattr(req, "world", None)
    character = getattr(req, "character", None)
    command = getattr(req, "command", None)
    kind = getattr(req, "kind", None)

    if world is not None:
        location = getattr(world, "location", None)
        facts.append(Fact("world.year_label", str(getattr(world, "year_label", "")), "state"))
        facts.append(
            Fact("world.game_seconds", str(getattr(world, "game_seconds", 0)), "number")
        )
        volume_id = getattr(world, "volume_id", None)
        if volume_id:
            facts.append(Fact("world.volume_id", str(volume_id), "state"))
        volume_state = getattr(world, "volume_state", None)
        if volume_state is not None:
            facts.append(
                Fact("world.volume_state", str(getattr(volume_state, "value", volume_state)), "state")
            )
        for idx, event_id in enumerate(getattr(world, "scripted_events_due", ()) or ()):
            facts.append(Fact("world.due_event.%d" % idx, str(event_id), "event"))
        for key, value in (getattr(world, "public_flags", None) or {}).items():
            facts.append(Fact("world.flag.%s" % key, str(value), "state"))
        if location is not None:
            facts.append(Fact("place.id", str(getattr(location, "location_id", "")), "place"))
            facts.append(Fact("place.name", str(getattr(location, "name", "")), "place"))
            facts.append(Fact("place.kind", str(getattr(location, "kind", "")), "place"))
            if getattr(location, "weather", None):
                facts.append(Fact("place.weather", str(location.weather), "state"))
            if getattr(location, "season_label", None):
                facts.append(Fact("place.season", str(location.season_label), "state"))

    if character is not None:
        facts.append(Fact("person.self.id", str(getattr(character, "character_id", "")), "person"))
        facts.append(Fact("person.self.name", str(getattr(character, "name", "")), "person"))
        gender = getattr(character, "gender", None)
        if gender is not None:
            facts.append(Fact("person.self.gender", str(getattr(gender, "value", gender)), "state"))
        facts.append(
            Fact("person.self.age_gy", "%.1f" % float(getattr(character, "age_gy", 0.0) or 0.0), "number")
        )
        facts.append(
            Fact(
                "person.self.first_life",
                "true" if getattr(character, "is_first_life", False) else "false",
                "state",
            )
        )
        if getattr(character, "first_life_grace_active", False):
            facts.append(Fact("person.self.first_life_grace", "true", "state"))
        for idx, title in enumerate(getattr(character, "titles", ()) or ()):
            facts.append(Fact("person.self.title.%d" % idx, str(title), "person"))
        facts.append(Fact("person.self.memory_brief", str(getattr(character, "memory_brief", "")), "memory"))

    for idx, stranger in enumerate(getattr(req, "nearby", ()) or ()):
        display = getattr(stranger, "display_name", None)
        if display:
            facts.append(Fact("person.nearby.%d.name" % idx, str(display), "person"))
        hint = getattr(stranger, "hint", None)
        if hint:
            facts.append(Fact("person.nearby.%d.hint" % idx, str(hint), "state"))
        stage = getattr(stranger, "relation_stage", None)
        if stage is not None:
            facts.append(
                Fact("person.nearby.%d.stage" % idx, str(getattr(stage, "value", stage)), "state")
            )

    for idx, memory in enumerate(getattr(req, "memories", ()) or ()):
        facts.append(
            Fact("memory.%s" % getattr(memory, "memory_id", idx), str(getattr(memory, "summary", "")), "memory")
        )

    if command is not None:
        facts.append(Fact("command.raw_text", str(getattr(command, "raw_text", "")), "event"))
        intent = getattr(command, "intent", None)
        if intent is not None:
            facts.append(Fact("command.intent", str(getattr(intent, "value", intent)), "event"))
        if getattr(command, "target", None):
            facts.append(Fact("command.target", str(command.target), "event"))
    if kind is not None:
        facts.append(Fact("scene.kind", str(getattr(kind, "value", kind)), "event"))

    request_pack = getattr(req, "fact_pack", None)
    if request_pack is not None:
        facts = list(merge_facts(request_pack.facts, facts))
    return build_fact_pack(base_scene_id, facts)


def fact_values(pack: Optional[FactPack], kinds: Optional[Sequence[str]] = None) -> List[str]:
    """取出事实包中（指定 kind 的）value 列表，供闸门做「在场人物/地点」白名单。"""

    if pack is None:
        return []
    wanted = set(kinds) if kinds else None
    out: List[str] = []
    for fact in pack.facts:
        if wanted is not None and fact.kind not in wanted:
            continue
        value = str(fact.value).strip()
        if not value:
            continue
        out.append(value)
        for part in re.split(r"[,，、;；/|]", value):
            part = part.strip()
            if part and part != value:
                out.append(part)
    return out


# ---------------------------------------------------------------------------
# 现代词 / 穿越词 / 语体禁词表（docs/05 05.7.6、05.8、05.9）
# ---------------------------------------------------------------------------
# 结构：词 -> (类别, 当年可替换写法)。类别对应 docs/05 05.7.6 的 K1–K9 + 朝代类。

ANACHRONISM_ZH: Dict[str, Tuple[str, str]] = {
    # K1 现代器物（周档：无纸、无铁器普及、无玻璃…）
    "手机": ("K1", "无此物（周人无电）"),
    "电话": ("K1", "无此物"),
    "电脑": ("K1", "无此物"),
    "电视": ("K1", "无此物"),
    "电影": ("K1", "无此物"),
    "相机": ("K1", "无此物"),
    "照片": ("K1", "无此物"),
    "玻璃": ("K1", "无此物（周有玉、陶）"),
    "火柴": ("K1", "燧、钻木"),
    "水泥": ("K1", "夯土、版筑"),
    "肥皂": ("K1", "无此物（有草木灰）"),
    "钟表": ("K1", "漏刻、日影"),
    "手表": ("K1", "无此物"),
    "钢笔": ("K1", "刀笔、简牍"),
    "自行车": ("K1", "无此物"),
    "汽车": ("K1", "无此物"),
    "火车": ("K1", "无此物"),
    "飞机": ("K1", "无此物"),
    "电灯": ("K1", "火、灯"),
    "咖啡": ("K1", "无此物"),
    "巧克力": ("K1", "无此物"),
    "纸": ("K1", "简、牍、帛、青铜铭"),
    "纸张": ("K1", "简、牍、帛"),
    "印刷": ("K1", "无此物"),
    # K2 现代制度
    "公司": ("K2", "宗族、封邑、商贾"),
    "银行": ("K2", "无此物"),
    "医院": ("K2", "巫、医"),
    "学校": ("K2", "学在官府、家学"),
    "警察": ("K2", "里正、司寇"),
    "法院": ("K2", "司寇、狱讼"),
    "政府": ("K2", "王、卿事寮"),
    "总统": ("K2", "王"),
    "市长": ("K2", "邑宰、里君"),
    "公务员": ("K2", "有司"),
    "大学": ("K2", "学宫、辟雍"),
    "科学": ("K2", "无此词"),
    "身份证": ("K2", "无此物"),
    "户口本": ("K2", "名籍、版籍"),
    # K3 现代货币
    "人民币": ("K3", "贝、朋、布"),
    "美元": ("K3", "贝、朋、布"),
    "块钱": ("K3", "贝、朋、布"),
    "钞票": ("K3", "贝、朋、布"),
    "纸币": ("K3", "贝、朋、布"),
    "工资": ("K3", "俸、廪、赏"),
    "存款": ("K3", "藏、窖"),
    # K4 后世称谓（周档高频错误）
    "陛下": ("K4", "王、天子"),
    "皇上": ("K4", "王、天子"),
    "老爷": ("K4", "父、主、君"),
    "娘子": ("K4", "妻、妇"),
    "相公": ("K4", "夫、良人"),
    "小姐": ("K4", "女、女子"),
    "奴才": ("K4", "臣、仆、隶"),
    "太太": ("K4", "妻、妇"),
    # K5 网文爽点词
    "打脸": ("K5", "无此词"),
    "逆袭": ("K5", "无此词"),
    "金手指": ("K5", "无此词"),
    "系统提示": ("K5", "无此词"),
    "属性面板": ("K5", "无此词"),
    "副本": ("K5", "无此词"),
    "攻略": ("K5", "无此词"),
    "开挂": ("K5", "无此词"),
    "血脉": ("K5", "族、姓"),
    "升级": ("K5", "迁、进"),
    "任务": ("K5", "命、事"),
    # K6 武侠玄幻
    "江湖": ("K6", "无此词"),
    "武林": ("K6", "无此词"),
    "门派": ("K6", "宗、族、学"),
    "内力": ("K6", "无此词"),
    "丹田": ("K6", "无此词"),
    "真气": ("K6", "无此词"),
    "掌门": ("K6", "宗子、族长"),
    "轻功": ("K6", "无此词"),
    "侠客": ("K6", "士、游士"),
    # K7 现代心理与价值观词
    "创伤": ("K7", "伤、痛"),
    "原生家庭": ("K7", "宗族、家"),
    "自我实现": ("K7", "无此词"),
    "边界感": ("K7", "无此词"),
    "情绪价值": ("K7", "无此词"),
    "焦虑": ("K7", "忧、惧"),
    "抑郁": ("K7", "病、郁"),
    "潜意识": ("K7", "无此词"),
    "心理学": ("K7", "无此词"),
    # K8 现代量词与语法
    "分钟": ("K8", "须臾、一顿饭时"),
    "秒钟": ("K8", "须臾"),
    "小时": ("K8", "时辰、半日"),
    "公里": ("K8", "里"),
    "千米": ("K8", "里"),
    "公斤": ("K8", "斤、钧、石"),
    "千克": ("K8", "斤、钧、石"),
    "厘米": ("K8", "寸、尺"),
    "毫米": ("K8", "寸、尺"),
    "摄氏": ("K8", "无此词"),
    "百分之": ("K8", "十之一二、几分"),
    "平方米": ("K8", "亩、夫"),
    # K9 记忆类穿越词（docs/05 05.9：角色口中 100% 判废）
    "上辈子": ("K9", "梦、旧时"),
    "前世": ("K9", "梦、旧时"),
    "穿越": ("K9", "无此词"),
    "转世重生": ("K9", "无此词"),
    "记忆存档": ("K9", "无此词"),
    "读取记忆": ("K9", "无此词"),
    "宿慧": ("K9", "异禀、早慧"),
    "读档": ("K9", "无此词"),
    "我见过未来": ("K9", "心里不安"),
    # 后世朝代 / 制度 / 地名 / 器物（周档硬禁）
    "公元": ("ERA", "王年、祀"),
    "汉朝": ("ERA", "无此词"),
    "唐朝": ("ERA", "无此词"),
    "宋朝": ("ERA", "无此词"),
    "元朝": ("ERA", "无此词"),
    "明朝": ("ERA", "无此词"),
    "清朝": ("ERA", "无此词"),
    "民国": ("ERA", "无此词"),
    "中国": ("ERA", "天下、王畿"),
    "长安": ("ERA", "镐京、丰邑"),
    "洛阳": ("ERA", "洛邑、成周"),
    "北京": ("ERA", "无此词"),
    "南京": ("ERA", "无此词"),
    "皇帝": ("ERA", "王、天子"),
    "科举": ("ERA", "世卿世禄、乡举里选"),
    "丞相": ("ERA", "卿事寮、太师"),
    "太守": ("ERA", "诸侯、邑宰"),
    "县令": ("ERA", "邑宰"),
    "知府": ("ERA", "无此词"),
    "铜钱": ("ERA", "贝、布"),
    "五铢": ("ERA", "贝、布"),
    "马镫": ("ERA", "无此物"),
    "铁器": ("ERA", "青铜、木石"),
    "火药": ("ERA", "无此物"),
    "指南针": ("ERA", "无此物"),
}

#: 英文侧的现代词/后世词/记忆直述禁用表（类别, 替换）
ANACHRONISM_EN: Dict[str, Tuple[str, str]] = {
    "phone": ("K1", "no such thing"),
    "telephone": ("K1", "no such thing"),
    "computer": ("K1", "no such thing"),
    "internet": ("K1", "no such thing"),
    "camera": ("K1", "no such thing"),
    "photograph": ("K1", "no such thing"),
    "glass": ("K1", "jade, pottery"),
    "paper": ("K1", "bamboo slips, silk"),
    "clock": ("K1", "water-clock, sundial"),
    "watch": ("K1", "no such thing"),
    "coffee": ("K1", "no such thing"),
    "company": ("K2", "clan, fief"),
    "bank": ("K2", "no such thing"),
    "hospital": ("K2", "shaman, physician"),
    "school": ("K2", "state school, family learning"),
    "police": ("K2", "warden, minister of justice"),
    "court of law": ("K2", "minister of justice"),
    "government": ("K2", "the King, the ministers"),
    "president": ("K2", "the King"),
    "science": ("K2", "no such word"),
    "dollars": ("K3", "cowries, bolts of cloth"),
    "money": ("K3", "cowries, cloth"),
    "salary": ("K3", "stipend, grant"),
    "emperor": ("ERA", "the King"),
    "empress": ("ERA", "the Queen"),
    "dynasty": ("ERA", "the royal house"),
    "han dynasty": ("ERA", "no such thing"),
    "tang": ("ERA", "no such thing"),
    "ming": ("ERA", "no such thing"),
    "qing": ("ERA", "no such thing"),
    "changan": ("ERA", "Haojing, Fengyi"),
    "luoyang": ("ERA", "Luoyi, Chengzhou"),
    "paper money": ("ERA", "no such thing"),
    "gunpowder": ("ERA", "no such thing"),
    "compass": ("ERA", "no such thing"),
    "iron tools": ("ERA", "bronze, wood and stone"),
    "past life": ("K9", "a dream, days gone by"),
    "previous life": ("K9", "a dream"),
    "reincarnation": ("K9", "no such word"),
    "reincarnated": ("K9", "no such word"),
    "system panel": ("K5", "no such thing"),
    "level up": ("K5", "no such thing"),
    "quest": ("K5", "no such thing"),
    "martial arts": ("K6", "no such thing"),
    "minutes": ("K8", "a while, a meal's time"),
    "seconds": ("K8", "a moment"),
    "hours": ("K8", "a watch, half a day"),
    "kilometers": ("K8", "li"),
    "percent": ("K8", "a share"),
    "degrees celsius": ("K8", "no such measure"),
}

#: G5 时代语体闸：后世称谓、网文词、玄幻词、记忆直述词（ZH）
REGISTER_BAN_ZH: Dict[str, Tuple[str, str]] = {
    "老爷": ("K4", "父、主、君"),
    "大人": ("K4", "子、君、夫子"),
    "娘子": ("K4", "妻、妇"),
    "相公": ("K4", "夫"),
    "陛下": ("K4", "王、天子"),
    "奴才": ("K4", "臣、仆"),
    "俺": ("K4", "我、吾"),
    "咱": ("K4", "我、吾"),
    "打脸": ("K5", "无此词"),
    "逆袭": ("K5", "无此词"),
    "金手指": ("K5", "无此词"),
    "觉醒": ("K5", "省、悟"),
    "血脉": ("K5", "族、姓"),
    "江湖": ("K6", "无此词"),
    "武林": ("K6", "无此词"),
    "内力": ("K6", "无此词"),
    "真气": ("K6", "无此词"),
    "上辈子": ("K9", "梦、旧时"),
    "前世": ("K9", "梦、旧时"),
    "穿越": ("K9", "无此词"),
    "转世": ("K9", "无此词"),
    "宿慧": ("K9", "异禀、早慧"),
    "系统": ("K9", "无此词"),
    "读档": ("K9", "无此词"),
}

#: G5 时代语体闸：英文 AI 腔 / 现代抽象词 / 记忆直述（EN）
REGISTER_BAN_EN: Dict[str, Tuple[str, str]] = {
    "a wave of": ("EAI-03", "show the action"),
    "tapestry": ("EAI-01", "a concrete object"),
    "profoundly": ("EAI-02", "cut the adverb"),
    "the air was thick": ("EAI-06", "a concrete sound or smell"),
    "little did": ("EAI-07", "cut the foreshadowing"),
    "in that moment": ("EAI-11", "cut the gold line"),
    "made a decision": ("EAI-12", "chose"),
    "systemic": ("EAI-08", "a concrete custom"),
    "agency": ("EAI-08", "a concrete custom"),
    "privilege": ("EAI-08", "a concrete custom"),
    "past life": ("K9", "a dream, days gone by"),
    "previous life": ("K9", "a dream"),
    "reincarnation": ("K9", "no such word"),
}

#: 中文 AI 腔硬信号（超过阈值即判 G5 失败；docs/05 05.12.1）
AI_TONE_ZH_HARD = ("这一刻", "那一刻")
AI_TONE_ZH_SOFT = ("仿佛", "宛如", "似乎")
AI_TONE_ZH_SOFT_LIMIT = 2

#: 英文缩写（EN-ARCHAIC 档不允许）
_EN_CONTRACTION_RE = re.compile(
    r"\b(?:\w+n't|(?:I|you|we|they|he|she|it)'(?:re|ve|ll|d|m|s))\b",
    re.IGNORECASE,
)

_ZH_LATE_ENTITY_RE = re.compile(
    r"(汉朝|唐朝|宋朝|元朝|明朝|清朝|民国|公元|长安|洛阳|北京|南京|皇帝|科举|丞相|太守|县令)"
)
_EN_LATE_ENTITY_RE = re.compile(
    r"\b(?:Han dynasty|Tang dynasty|Song dynasty|Ming dynasty|Qing dynasty|emperor|"
    r"imperial examination|Changan|Luoyang|Christian era|AD|BC)\b",
    re.IGNORECASE,
)

#: 现代数字+单位（写法层面判 G1；普通阿拉伯数字在史册/面板允许，不进正文）
_MODERN_UNIT_ZH_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|％|元|块|美元|公里|千米|米|厘米|毫米|公斤|千克|分钟|小时|秒钟|秒|摄氏|度)"
)
_MODERN_UNIT_EN_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|kg|km|cm|mm|m\b|minutes?|hours?|seconds?|degrees?|dollars?|yuan)",
    re.IGNORECASE,
)

#: G2 知识闸：名字候选提取（P0 无 NER，用「对话动词前 2–3 字」的确定性启发式）
#: P0 无 NER：只在「X曰」这类古典引语结构上抽名字候选（「『她没有说』」不会被切成
#: 「她没有」）；英文侧不做名字抽取，只查后世专名。
_ZH_NAME_BEFORE_VERB_RE = re.compile(r"([\u4e00-\u9fff]{2,3})曰")
_ZH_NAME_AFTER_PREP_RE = re.compile(r"(?:对|向|问|唤|叫|告诉)([\u4e00-\u9fff]{2,3})曰")
_ZH_EN_ALLOWED_RUN_RE = re.compile(r"[A-Za-z][A-Za-z'\-]{1,30}")

#: 常见称谓/身份/名词（不是专名，G2 不应判成「未登记的人」）
ZH_COMMON_NOUNS = frozenset(
    """
    母亲 父亲 祖母 祖父 兄长 弟弟 妹妹 姐姐 儿子 女儿 孩子 妻子 丈夫 家人 邻人
    老人 老匠 老卒 少年 年轻人 邑人 里人 国人 野人 庶人 众人 那人 此人 有人 旁人
    太史 作册 司徒 司马 司空 司寇 里正 里君 邑宰 巫者 匠人 商人 农人 妇人 男子
    女子 主人 客人 客人 门人 侍者 御者 史官 王 天子 君子 小人 夫子 先生
    """.split()
)


# ---------------------------------------------------------------------------
#: G3 因果闸：不允许「无因之果」的重大世界变更（P0 词表启发式；真正因果 DAG 属 P1）
WORLD_CLAIM_ZH = (
    "登基", "做了皇帝", "成为天子", "封侯", "中了进士", "王朝覆灭",
    "改朝换代", "天下太平了", "你死了", "你复活",
)
WORLD_CLAIM_EN = (
    "became emperor", "you died", "the dynasty fell", "passed the imperial examination",
    "you came back to life",
)

#: G4 人物一致性：非在场/未登记的说话者（P0 无 NER，只做说话人白名单）
COMMON_SPEAKERS_ZH = frozenset(
    [
        "我", "你", "他", "她", "母亲", "父亲", "母", "父", "祖母", "祖父",
        "阿母", "阿父", "阿姊", "阿兄", "兄长", "姐姐", "妹妹", "弟弟",
        "邻人", "里人", "众人", "老者", "妇人", "少年", "孩子", "客人",
        "巫", "史", "里正", "亭长", "媒人", "先生", "老卒", "兵", "吏",
        # 泛称/身份/关系（非专名：出现时不应判成「未登记的具名者」）
        "远亲", "亲戚", "族亲", "族人", "族老", "族长", "长老", "长辈",
        "里宰", "里君", "邑人", "邑宰", "乡人", "村人", "邻家", "邻里",
        "路人", "过客", "行人", "客", "男子", "女子", "汉子", "老妇",
        "丫头", "丫鬟", "小儿", "童子", "孩童", "士", "卒", "兵卒",
        "农夫", "掌柜", "伙计", "东家", "差役", "衙役", "公差", "巫祝",
        "祝", "大夫", "郎中", "货郎", "行商", "商人", "匠", "匠人",
        "门客", "车夫", "船夫", "主家", "仆人", "仆", "婢", "女仆", "家仆",
    ]
)
_ZH_SPEAKER_BRACKET_RE = re.compile(r"〔([^〕]{1,12})〕")
_ZH_SPEAKER_VERB_RE = re.compile(r"([\u4e00-\u9fff]{2,4})曰")


def _run_gate_causal(text: str, fact_pack: Optional[FactPack], locale: str) -> GateResult:
    """G3（P0）：重大世界变更的字面声明必须能在事实包里找到依据。"""
    body = text or ""
    claims = WORLD_CLAIM_ZH if locale == "zh" else WORLD_CLAIM_EN
    lowered = body.lower()
    known = " ".join(fact_values(fact_pack, ("event", "state"))) if fact_pack else ""
    for claim in claims:
        probe = claim if locale == "zh" else claim.lower()
        present = (claim in body) if locale == "zh" else (probe in lowered)
        if present and probe not in (known if locale == "zh" else known.lower()):
            return _gate(GateName.CAUSAL, False, "UNCAUSED_WORLD_CLAIM:" + claim, hard=True)
    return _gate(GateName.CAUSAL, True, "ok")


def _run_gate_persona(
    text: str,
    fact_pack: Optional[FactPack],
    locale: str,
    present_names: Sequence[str],
) -> GateResult:
    """G4（P0）：说话人必须是「你/在场者/事实包里的人/常见身份」。"""
    if locale != "zh":
        return _gate(GateName.PERSONA, True, "ok(en, persona_pending_p1)")
    names = [str(n) for n in present_names if n]
    if not names:
        return _gate(GateName.PERSONA, True, "skip(no_present_names)")
    allowed = set(names)
    if fact_pack is not None:
        allowed.update(fact_values(fact_pack, ("person",)))
    allowed.update(COMMON_SPEAKERS_ZH)

    speakers: List[str] = []
    speakers.extend(_ZH_SPEAKER_BRACKET_RE.findall(text or ""))
    for candidate in _ZH_SPEAKER_VERB_RE.findall(text or ""):
        candidates = [candidate]
        for name in names + list(COMMON_SPEAKERS_ZH):
            if candidate.endswith(name) and len(candidate) > len(name):
                candidates.append(name)
        speakers.extend(candidates)
    unknown = []
    for sp in speakers:
        if sp in allowed:
            continue
        if any(sp in name or name in sp for name in allowed if len(name) >= 2):
            continue
        unknown.append(sp)
    if unknown:
        return _gate(GateName.PERSONA, False, "UNKNOWN_SPEAKER:" + "; ".join(sorted(set(unknown))[:5]), hard=True)
    return _gate(GateName.PERSONA, True, "ok(speakers=%d)" % len(set(speakers)))


# 闸门 G1 / G2 / G5 / G6（docs/05 05.8；P0 实现可判定子集）
# ---------------------------------------------------------------------------


def _gate(gate: GateName, passed: bool, detail: str = "", hard: bool = False) -> GateResult:
    return GateResult(gate=gate, passed=bool(passed), detail=detail, hard_failure=bool(hard))


def scan_terms(
    text: str,
    table: Mapping[str, Tuple[str, str]],
    locale: Any = "zh",
) -> List[Tuple[str, str, str]]:
    """扫描词表，返回 ``[(词, 类别, 替换建议)]``（去重；EN 用词边界避免 watch/watched 误伤）。"""

    if not text:
        return []
    loc = _normalize_locale(locale)
    hits: List[Tuple[str, str, str]] = []
    seen = set()
    for term in sorted(table, key=len, reverse=True):
        if term in seen:
            continue
        if loc == "en":
            pattern = r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])"
            matched = re.search(pattern, text, re.IGNORECASE) is not None
        else:
            matched = term in text
        if matched:
            category, repair = table[term]
            hits.append((term, category, repair))
            seen.add(term)
    return hits


def anachronism_hits(text: str, locale: Any = "zh") -> List[Tuple[str, str, str]]:
    """穿越词/现代词扫描（公开 API，客户端可预检）。"""

    loc = _normalize_locale(locale)
    table = ANACHRONISM_ZH if loc == "zh" else ANACHRONISM_EN
    return scan_terms(text or "", table, loc)


def _run_gate_rule(text: str, locale: str, era_tag: str = "pre_qin") -> GateResult:
    if not (text or "").strip():
        return _gate(GateName.RULE, False, "EMPTY_TEXT", hard=True)

    # 时代档位允许本时代应有的词（如唐宋的「科举」「长安」，现代的「手机」）
    allowed = set(era_terms(era_tag)) if locale == "zh" else set()
    hits = [hit for hit in anachronism_hits(text, locale) if str(hit[0]) not in allowed]
    if hits:
        detail = "; ".join("%s[%s]→%s" % hit for hit in hits[:6])
        return _gate(GateName.RULE, False, "ANACHRONISM: " + detail, hard=True)

    unit_re = _MODERN_UNIT_ZH_RE if locale == "zh" else _MODERN_UNIT_EN_RE
    unit_hits = unit_re.findall(text)
    if unit_hits:
        return _gate(
            GateName.RULE,
            False,
            "MODERN_UNIT: " + ", ".join(sorted(set(str(u) for u in unit_hits))[:6]),
            hard=False,
        )

    if not scene_total_ok(text, locale):
        return _gate(
            GateName.RULE,
            False,
            "SCENE_OVERLONG: weight=%d > max=%d"
            % (weight(text, locale), scene_total_max(locale)),
            hard=False,
        )
    return _gate(GateName.RULE, True, "ok")


def extract_name_candidates(text: str, locale: str = "zh") -> List[str]:
    """名字候选提取（确定性启发式，P0 无 NER；仅供 G2 与测试使用）。"""

    if locale == "en":
        return []
    candidates: List[str] = []
    for regex in (_ZH_NAME_BEFORE_VERB_RE, _ZH_NAME_AFTER_PREP_RE):
        for match in regex.finditer(text or ""):
            name = match.group(1)
            if name and name not in ZH_COMMON_NOUNS and name not in candidates:
                candidates.append(name)
    return candidates


def _allowed_entity(name: str, allowed: Iterable[str]) -> bool:
    for entry in allowed:
        if not entry:
            continue
        if name == entry or name in entry or entry in name:
            return True
    return False


def _run_gate_knowledge(
    text: str,
    fact_pack: Optional[FactPack],
    locale: str,
    present_names: Sequence[str] = (),
    present_places: Sequence[str] = (),
) -> GateResult:
    if not (text or "").strip():
        return _gate(GateName.KNOWLEDGE, False, "EMPTY_TEXT", hard=True)

    allowed_names: List[str] = []
    allowed_names.extend(str(n) for n in present_names if n)
    allowed_names.extend(str(p) for p in present_places if p)
    allowed_names.extend(fact_values(fact_pack, ("person", "place")))
    # 后世朝代/制度词允许被史官引文等显式事实「豁免」，但不得因为出现在
    # 状态/事件 value 里而放行（否则命令原文里的名字就会绕过知识闸）。
    allowed_entities: List[str] = list(allowed_names)
    allowed_entities.extend(fact_values(fact_pack, ("state", "event", "number", "memory")))

    if locale == "zh":
        late_hits = sorted(set(_ZH_LATE_ENTITY_RE.findall(text)))
        late_hits = [hit for hit in late_hits if not _allowed_entity(hit, allowed_entities)]
        problems = ["LATE_ERA:" + hit for hit in late_hits]
        for name in extract_name_candidates(text, locale):
            if not _allowed_entity(name, allowed_names):
                problems.append("UNKNOWN_FACT:" + name)
        if problems:
            return _gate(GateName.KNOWLEDGE, False, "; ".join(problems[:6]), hard=True)
        return _gate(GateName.KNOWLEDGE, True, "ok(names=%d)" % len(allowed_names))

    late_hits_en = sorted(set(m.group(0) for m in _EN_LATE_ENTITY_RE.finditer(text)))
    if late_hits_en:
        return _gate(
            GateName.KNOWLEDGE,
            False,
            "LATE_ERA:" + "; ".join(late_hits_en[:6]),
            hard=True,
        )

    # P0：英文侧尚无 NER，若按「大写词」启发式会把句首词（Your/Go/How…）误判为专名，
    # 从而把合法英文场景判废（违反 C14）。因此英文 G2 目前只做「后世实体词」检查；
    # 专名知识校验（present_names 白名单 / fact_pack）留给 P1 的英文 NER。
    latin_allowed = [a for a in allowed_names if _ZH_EN_ALLOWED_RUN_RE.fullmatch(a)]
    return _gate(
        GateName.KNOWLEDGE,
        True,
        "ok(en, ner_pending_p1; allowed_latin=%d)" % len(latin_allowed),
    )


#: 时代语体档（P1.8）：各时代的「可用器物/制度词」与「尚未出现/不合时代」的硬禁词。
#: 只做 P0/P1 可判定的词表子集；真正的年代卡（服饰/器物/称谓/制度）在 docs/01 与 dataset 中扩展。
ERA_CARDS: Dict[str, Dict[str, object]] = {
    "pre_qin": {
        "name_zh": "先秦",
        "terms_zh": ("青铜", "粟", "贝", "圭", "鼎", "邑", "里", "宗庙", "井田", "六艺", "龟甲"),
        "dress_zh": "麻布深衣、束发、皮弁、蔽膝；无棉布、无马镫。",
        "address_zh": "父母兄弟、夫子妇人；君称「王」「天子」；禁陛下/皇上/大人/老爷/相公/娘子。",
        "money_zh": "贝（朋）、布。",
        "measures_zh": "周亩、夫、井（九夫为井）；不用亩产斤两。",
        "taboo_zh": (
            "科举", "造纸", "纸张", "佛教", "寺庙", "椅子", "棉布", "火药", "纸钱", "印刷",
            "眼镜", "烟草", "番薯", "玉米", "辣椒", "手机", "电灯", "火车", "汽车", "飞机",
            "电脑", "互联网", "微信", "咖啡", "白糖",
        ),
    },
    "han_wei": {
        "name_zh": "汉魏",
        "terms_zh": ("郡县", "察举", "隶书", "五铢钱", "铁犁", "丝绸之路", "坞堡", "清议", "玄学",
                     "长安", "洛阳", "皇帝", "五铢", "铁器"),
        "dress_zh": "曲裾深衣、幞头、革带；有铁器，尚无用椅高坐。",
        "address_zh": "君称「陛下」「天子」；父母兄长、夫妇；禁老爷/相公/娘子。",
        "money_zh": "五铢钱、粟帛。",
        "measures_zh": "顷、亩、石、斛。",
        "taboo_zh": (
            "科举", "交子", "眼镜", "烟草", "番薯", "玉米", "辣椒", "手机", "电灯",
            "火车", "汽车", "飞机", "电脑", "互联网", "微信",
        ),
    },
    "tang_song": {
        "name_zh": "唐宋",
        "terms_zh": ("科举", "坊市", "交子", "茶肆", "科举制", "绢帛", "丝路", "书院", "瓦舍",
                     "长安", "洛阳", "皇帝", "铁器"),
        "dress_zh": "圆领袍、幞头、半臂、胡服；宋有褙子。",
        "address_zh": "唐称「郎君」「娘子」「阿郎」；宋称「官人」「娘子」「官家」；禁奴才/民女。",
        "money_zh": "开元通宝、绢帛；宋有交子、会子。",
        "measures_zh": "尺、丈、石、斗、升。",
        "taboo_zh": (
            "眼镜", "烟草", "番薯", "玉米", "辣椒", "手机", "电灯", "火车", "汽车",
            "飞机", "电脑", "互联网", "微信", "高铁",
        ),
    },
    "ming_qing": {
        "name_zh": "明清",
        "terms_zh": ("白银", "内阁", "科举", "票号", "商帮", "棉布", "族谱", "里甲", "市镇",
                     "北京", "南京", "皇帝", "铁器"),
        "dress_zh": "道袍、直裰、马褂、旗装、瓜皮帽；清有顶戴花翎。",
        "address_zh": "老爷/太太/少爷/小姐/奴才/民女；官场称大人/卑职。",
        "money_zh": "白银（两、钱、分）、制钱（文）。",
        "measures_zh": "里、亩、石、斗、斤、两。",
        "taboo_zh": (
            "手机", "电灯", "火车", "汽车", "飞机", "电脑", "互联网", "微信", "高铁",
            "电视", "空调",
        ),
    },
    "modern": {
        "name_zh": "现代",
        "terms_zh": ("手机", "高铁", "互联网", "微信", "电灯", "飞机", "电脑", "城市", "公司",
                     "北京", "南京", "上海", "中国", "公元", "皇帝", "火车", "汽车"),
        "dress_zh": "现代常服、校服、工装；季节与场合决定。",
        "address_zh": "先生/女士/老师/师傅/同志；陌生人用「您」。",
        "money_zh": "人民币（元、角、分），移动支付。",
        "measures_zh": "公里、米、千克、升。",
        "taboo_zh": (),
    },
}


def era_card(era_tag: str) -> Dict[str, object]:
    """返回时代档位卡（未知时代回退先秦）。"""
    return ERA_CARDS.get(era_tag or "pre_qin", ERA_CARDS["pre_qin"])


def era_terms(era_tag: str) -> Tuple[str, ...]:
    return tuple(era_card(era_tag).get("terms_zh") or ())


def era_taboo(era_tag: str) -> Tuple[str, ...]:
    return tuple(era_card(era_tag).get("taboo_zh") or ())


def _run_gate_register(text: str, locale: str, era_tag: str = "pre_qin") -> GateResult:
    problems: List[str] = []
    if locale == "zh":
        for term, category, _repair in scan_terms(text, REGISTER_BAN_ZH, "zh"):
            problems.append("BAN_HARD:%s(%s)" % (term, category))
        for term in AI_TONE_ZH_HARD:
            if term in text:
                problems.append("AI_TONE:%s" % term)
        soft = sum(text.count(term) for term in AI_TONE_ZH_SOFT)
        if soft > AI_TONE_ZH_SOFT_LIMIT:
            problems.append("AI_TONE_SOFT:%d" % soft)
        for term in era_taboo(era_tag):
            if term in text:
                problems.append("ERA_TABOO:%s(%s)" % (term, era_tag))
    else:
        for term, category, _repair in scan_terms(text, REGISTER_BAN_EN, "en"):
            problems.append("BAN_HARD:%s(%s)" % (term, category))
        if _EN_CONTRACTION_RE.search(text or ""):
            problems.append("CONTRACTION")
        if not _HAN_RE.search(text or "") and not _WORD_RE.search(text or ""):
            problems.append("EMPTY_TEXT")
    if problems:
        return _gate(GateName.REGISTER, False, "; ".join(problems[:8]), hard=True)
    return _gate(GateName.REGISTER, True, "ok")


def _run_gate_bilingual_structural(text: str, fact_pack: Optional[FactPack], locale: str) -> GateResult:
    """G6 结构占位：中英事实等价比对在 ``apps/api/jiazu_api/narrative/gates.py``。

    内核层只保证：文本非空、事实包 hash 存在、语种合法、单语调用不冒充双语。
    """

    if not (text or "").strip():
        return _gate(GateName.BILINGUAL, False, "EMPTY_TEXT", hard=True)
    if fact_pack is not None and not fact_pack.hash:
        return _gate(GateName.BILINGUAL, False, "MISSING_FACT_PACK_HASH", hard=True)
    if locale not in ("zh", "en"):
        return _gate(GateName.BILINGUAL, False, "UNKNOWN_LOCALE", hard=True)
    return _gate(
        GateName.BILINGUAL,
        True,
        "structural_placeholder(P0): zh/en fact equivalence runs in api narrative.gates",
    )


def run_gates(
    text: str,
    fact_pack: Optional[FactPack] = None,
    locale: Any = "zh",
    *,
    present_names: Sequence[str] = (),
    present_places: Sequence[str] = (),
    era_tag: str = "pre_qin",
) -> List[GateResult]:
    """跑 P0 可判定闸门，顺序固定为 G1 → G2 → G3 → G4 → G5 → G6。

    - G1 规则：穿越词/现代词/现代单位/场景总量；
    - G2 知识：专名必须在事实包或 ``present_names``/``present_places`` 中；
    - G5 语体：后世称谓、网文词、AI 腔、英文缩写与记忆直述；
    - G6 双语：结构占位（真实两侧比对见 API 层 ``gate_bilingual``）。

    ``era_tag`` 预留给 e2e 多时代档位；P0 统一 pre_qin（西周）。
    """

    loc = _normalize_locale(locale)
    if era_tag not in ("pre_qin", "han_wei", "tang_song", "ming_qing", "modern"):
        era_tag = "pre_qin"
    return [
        _run_gate_rule(text, loc, era_tag),
        _run_gate_knowledge(text, fact_pack, loc, present_names, present_places),
        _run_gate_causal(text, fact_pack, loc),
        _run_gate_persona(text, fact_pack, loc, present_names),
        _run_gate_register(text, loc, era_tag),
        _run_gate_bilingual_structural(text, fact_pack, loc),
    ]


def gates_passed(results: Sequence[GateResult]) -> bool:
    """全部闸门通过才算合格（Narrator 的模板降级判据）。"""

    return bool(results) and all(result.passed for result in results)


def failed_gate_names(results: Sequence[GateResult]) -> List[str]:
    return [str(getattr(r.gate, "value", r.gate)) for r in results if not r.passed]


def hard_failed(results: Sequence[GateResult]) -> bool:
    return any((not r.passed) and r.hard_failure for r in results)


def gate_trace_summary(results: Sequence[GateResult]) -> str:
    """一行字符串，供日志/SSE ``meta`` 使用。"""

    parts = []
    for result in results:
        name = str(getattr(result.gate, "value", result.gate))
        parts.append("%s=%s" % (name, "PASS" if result.passed else "FAIL"))
    return " ".join(parts)


__all__ = [
    "ANACHRONISM_EN",
    "ANACHRONISM_ZH",
    "AI_TONE_ZH_HARD",
    "AI_TONE_ZH_SOFT",
    "DEFAULT_ACTION_HOOK",
    "ERA_CARDS",
    "EN_SCENE_TOTAL_MAX_WORDS",
    "EN_SCREEN_BUDGET",
    "HOOK_KINDS",
    "REGISTER_BAN_EN",
    "REGISTER_BAN_ZH",
    "R6_RATIO",
    "Viewport",
    "anachronism_hits",
    "build_fact_pack",
    "count_han",
    "count_words",
    "dialogue_cap",
    "era_card",
    "era_taboo",
    "era_terms",
    "extract_name_candidates",
    "fact_pack_from_request",
    "fact_pack_payload",
    "fact_values",
    "failed_gate_names",
    "gate_trace_summary",
    "gates_passed",
    "hard_failed",
    "inner_cap",
    "merge_facts",
    "pack_from_json",
    "pack_to_json",
    "paragraph_cap",
    "plan_screens",
    "run_gates",
    "scan_terms",
    "scene_total_max",
    "scene_total_ok",
    "screen_budget",
    "split_screens",
    "weight",
]
