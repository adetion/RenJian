"""Narrator（P0）：事实包 → 分层提示 → LLM/mock → 闸门 → 分屏 → SceneBlock。

流程（docs/05 05.3.3 的 S5–S10 精简版）：

1. ``fact_pack``：请求未带时由 ``SceneRequest`` 抽取（双语同源，hash 冻结）；
2. ``prompts.build_messages``：L0/L1/L5/L6(+L8) + L2/L3/L4/L7 + 事实包；
3. LLM 调用（``req.mock`` / 无 key / 失败 → ``mock.py`` 确定性模板）；
4. 闸门 G1/G2/G5/G6结构（API 层 ``gates``）；不合格 → 模板降级；
5. ``split_screens``：按视口切屏（一屏 ≤ 300/600/1200 字或 200/380/760 words）；
6. 组装 ``SceneBlock``（``chunk_seq`` 递增，locale、时间/地点、动作胶囊、hash）。

铁律：
- 本类**只返回文本与 gate trace，不写数据库、不提交状态**；
- 失败永不抛给玩家：任何 LLM 异常都降级到模板，且模板仍需过闸门；
- 双语：同一 fact pack 生成 ZH/EN 两侧，G6 结构比对在 ``gates.gate_bilingual``。
"""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

from jiazu_kernel import balance
from jiazu_kernel import narrative as kn
from jiazu_kernel.contracts import (
    DialogueTurn,
    FactPack,
    GateResult,
    GenerationResult,
    Locale,
    Paragraph,
    SceneAction,
    SceneBlock,
    SceneRequest,
)

from ..llm.client import DeepSeekClient, LlmUnavailable, make_llm_client
from . import gates as gate_mod
from . import mock as mock_mod
from . import prompts

DEFAULT_VIEWPORT_WIDTH = 390

#: 动作胶囊（06 章：底部输入条上方的可点即输入）；EN 客户端用英文命令
DEFAULT_ACTIONS_ZH: Tuple[SceneAction, ...] = (
    SceneAction(label="看", command="看"),
    SceneAction(label="问", command="问"),
    SceneAction(label="走", command="走"),
    SceneAction(label="等", command="等"),
)
DEFAULT_ACTIONS_EN: Tuple[SceneAction, ...] = (
    SceneAction(label="Look", command="look"),
    SceneAction(label="Ask", command="ask"),
    SceneAction(label="Go", command="go"),
    SceneAction(label="Wait", command="wait"),
)

_SPEAK_RE = re.compile(r"^\[SPEAK:([^\]]+)\](.*)$", re.S)
_INNER_RE = re.compile(r"^\[INNER\](.*)$", re.S)
_SPEAK_MARKER_RE = re.compile(r"\[SPEAK:([^\]]+)\]\s*\n+")
_INNER_MARKER_RE = re.compile(r"\[INNER\]\s*\n+")
_CODE_FENCE_RE = re.compile(r"```[A-Za-z0-9_-]*\n?")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def _normalize_locale(locale: Any) -> str:
    return "en" if str(getattr(locale, "value", locale)).lower().startswith("en") else "zh"


def _locale_enum(locale: str) -> Locale:
    return Locale.EN if locale == "en" else Locale.ZH


def default_actions(locale: Any = "zh", age: Optional[float] = None) -> Tuple[SceneAction, ...]:
    """按年龄返回可点击动作胶囊；0–2 岁不出现走/问/去等成人动作。"""
    loc = _normalize_locale(locale)
    if age is not None and float(age) < 3:
        return (
            (SceneAction(label="Look", command="look"), SceneAction(label="Listen", command="listen"), SceneAction(label="Sleep", command="sleep"), SceneAction(label="Wait", command="wait"))
            if loc == "en" else
            (SceneAction(label="看", command="看"), SceneAction(label="听", command="听"), SceneAction(label="睡", command="睡"), SceneAction(label="等", command="等"))
        )
    if age is not None and float(age) < 7:
        return (
            (SceneAction(label="Look", command="look"), SceneAction(label="Ask", command="ask"), SceneAction(label="Play", command="play"), SceneAction(label="Wait", command="wait"))
            if loc == "en" else
            (SceneAction(label="看", command="看"), SceneAction(label="问", command="问"), SceneAction(label="玩", command="玩"), SceneAction(label="等", command="等"))
        )
    return DEFAULT_ACTIONS_EN if loc == "en" else DEFAULT_ACTIONS_ZH


@dataclass
class _Produced:
    """一次生成的中间结果（文本 + 闸门 + 计量），不落库。"""

    text: str
    locale: str
    fact_pack: FactPack
    trace: List[GateResult] = field(default_factory=list)
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_cny: float = 0.0
    fallback_used: bool = False
    reason: str = ""
    pre_screens: Optional[List[str]] = None
    mock_used: bool = False

    @property
    def is_mock(self) -> bool:
        return self.mock_used or self.model == "mock-template"


def normalize_llm_text(text: str) -> str:
    """清理模型输出的格式噪音：代码块、marker 换行、过多空行。

    只做「格式归一」，不改写事实；内容问题交给闸门判。
    """

    value = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    value = _CODE_FENCE_RE.sub("", value)
    value = _SPEAK_MARKER_RE.sub(lambda match: "[SPEAK:%s]" % match.group(1), value)
    value = _INNER_MARKER_RE.sub("[INNER]", value)
    value = _MULTI_NEWLINE_RE.sub("\n\n", value)
    return value.strip()


_SENTENCE_END_RE = __import__("re").compile("([。！？；.!?;])")
_CJK_RE = __import__("re").compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def _cjk_count(text: str) -> int:
    return len(_CJK_RE.findall(text or ""))


def _force_two_screens(text: str) -> List[str]:
    value = (text or "").strip()
    if not value:
        return []
    paragraphs = [p.strip() for p in __import__("re").split(r"\n+", value) if p.strip()]
    if len(paragraphs) >= 2:
        mid = max(1, len(paragraphs) // 2)
        return ["\n".join(paragraphs[:mid]), "\n".join(paragraphs[mid:])]
    bounds = [m.end() for m in _SENTENCE_END_RE.finditer(value)]
    if len(bounds) < 2:
        return []
    midpoint = len(value) // 2
    cut = min(bounds, key=lambda pos: abs(pos - midpoint))
    if cut <= 0 or cut >= len(value):
        return []
    return [value[:cut].strip(), value[cut:].strip()]


def ensure_min_screens(text: str, locale: str = "zh") -> str:
    """真实模型常把整场写成一段；按句界补一个分屏，保证 2–4 屏的手机阅读节奏。"""
    value = (text or "").strip()
    if "\n\n" in value:
        return value
    bounds = [m.end() for m in _SENTENCE_END_RE.finditer(value)]
    if len(bounds) < 2:
        return value
    midpoint = len(value) // 2
    cut = min(bounds, key=lambda pos: abs(pos - midpoint))
    if cut <= 0 or cut >= len(value):
        return value
    return value[:cut].rstrip() + "\n\n" + value[cut:].lstrip()


def _parse_screen(screen: str, locale: str) -> Tuple[Tuple[Paragraph, ...], Tuple[DialogueTurn, ...], Optional[str]]:
    """把一屏文本解析成 body / dialogue / inner（支持 [SPEAK:名] 与 [INNER]）。"""

    body: List[Paragraph] = []
    dialogue: List[DialogueTurn] = []
    inner_parts: List[str] = []
    speaker: Optional[str] = None
    inner_mode = False

    for raw_line in (screen or "").split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        speak = _SPEAK_RE.match(line)
        if speak:
            speaker = speak.group(1).strip()
            content = speak.group(2).strip()
            if content:
                dialogue.append(DialogueTurn(speaker=speaker, text=content))
            inner_mode = False
            continue
        inner = _INNER_RE.match(line)
        if inner:
            inner_mode = True
            content = inner.group(1).strip()
            if content:
                inner_parts.append(content)
            continue
        if inner_mode:
            inner_parts.append(line)
            continue
        if speaker and (line.startswith("「") or line.startswith('"')):
            dialogue.append(DialogueTurn(speaker=speaker, text=line))
            continue
        if line.startswith("「") and line.endswith("」"):
            dialogue.append(DialogueTurn(speaker=speaker or "", text=line))
            continue
        body.append(Paragraph(line))

    if not body and not dialogue and not inner_parts:
        body.append(Paragraph((screen or "").strip()))
    inner_text = "\n".join(inner_parts) if inner_parts else None
    return tuple(body), tuple(dialogue), inner_text


def _ensure_fact_pack(req: SceneRequest) -> FactPack:
    """请求带冻结事实包则原样使用；否则从快照/指令抽取（locale 无关）。"""

    pack = getattr(req, "fact_pack", None)
    if pack is not None and getattr(pack, "hash", ""):
        return pack
    return kn.fact_pack_from_request(req)


def _present_names(req: SceneRequest) -> Tuple[str, ...]:
    names: List[str] = []
    character = getattr(req, "character", None)
    if character is not None and getattr(character, "name", ""):
        names.append(str(character.name))
    for stranger in getattr(req, "nearby", ()) or ():
        display = getattr(stranger, "display_name", None)
        if display:
            names.append(str(display))
    return tuple(names)


def _present_places(req: SceneRequest) -> Tuple[str, ...]:
    world = getattr(req, "world", None)
    location = getattr(world, "location", None) if world is not None else None
    if location is not None and getattr(location, "name", ""):
        return (str(location.name),)
    return ()


class Narrator:
    """``contracts.Narrator`` 的 P0 实现（LLM 优先，模板兜底，绝不产状态）。"""

    def __init__(
        self,
        llm: Optional[DeepSeekClient] = None,
        *,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        offline: bool = False,
    ) -> None:
        if offline:
            self.llm: Optional[DeepSeekClient] = None
        elif llm is not None:
            self.llm = llm
        else:
            self.llm = make_llm_client()
        self.model = model or getattr(self.llm, "model", None) or balance.LLM_MODEL
        self.temperature = float(balance.LLM_TEMPERATURE if temperature is None else temperature)
        self.max_tokens = int(balance.LLM_MAX_TOKENS if max_tokens is None else max_tokens)

    # -- 状态 ------------------------------------------------------------

    @property
    def available(self) -> bool:
        return bool(getattr(self.llm, "available", False)) if self.llm is not None else False

    # -- 公共 API --------------------------------------------------------

    def _mock_produce_safe(self, req: SceneRequest, pack: FactPack, loc: str, text: str) -> _Produced:
        """最后一层年龄安全文本：不递归、不依赖随机模板。"""
        return _Produced(
            text=text,
            locale=loc,
            fact_pack=pack,
            model="mock-safe",
            prompt_tokens=0,
            completion_tokens=0,
            cost_cny=0.0,
            fallback_used=True,
            reason="continuity:safe",
        )

    async def generate(self, req: SceneRequest) -> GenerationResult:
        """生成一屏/多屏场景（玩家当前语言）。"""

        produced = await self._produce(req)
        return self._assemble(req, produced)

    async def generate_stream(self, req: SceneRequest, on_delta: Any = None) -> GenerationResult:
        """流式生成：模型增量文本经 ``on_delta`` 提供给 SSE，再走同一套闸门/分屏。

        闸门仍在完整文本上运行；若最终不合格，上层收到的是模板兜底结果，
        已流出的草稿由前端在最终 block 到达时替换。
        """

        produced = await self._produce(req, on_delta=on_delta)
        return self._assemble(req, produced)

    async def generate_bilingual(self, req: SceneRequest) -> Tuple[GenerationResult, GenerationResult]:
        """同一 FactPack 生成 ZH/EN 两侧（C8/C14），返回 ``(zh, en)``。

        G6 结构比对由 ``gates.gate_bilingual`` 执行；EN 不合格只重写 EN（P0 降级为
        英文模板），ZH 冻结不动（docs/05 05.8.8）。
        """

        zh_req = dataclasses.replace(req, locale=Locale.ZH)
        en_req = dataclasses.replace(req, locale=Locale.EN)
        zh = await self._produce(zh_req)
        en = await self._produce(en_req)

        g6 = gate_mod.gate_bilingual(zh.text, en.text, zh.fact_pack)
        if not g6.passed:
            en = self._mock_produce(en_req, zh.fact_pack, "en", "g6_fallback:%s" % g6.detail)
        en.trace = list(en.trace) + [g6]
        return self._assemble(zh_req, zh), self._assemble(en_req, en)

    # -- 生成管线 --------------------------------------------------------

    async def _produce(self, req: SceneRequest, on_delta: Any = None) -> _Produced:
        pack = _ensure_fact_pack(req)
        loc = _normalize_locale(req.locale)
        present_names = _present_names(req)
        present_places = _present_places(req)

        if getattr(req, "mock", False):
            return self._mock_produce(req, pack, loc, "req.mock")
        if self.llm is None:
            return self._mock_produce(req, pack, loc, "llm_disabled")

        messages = prompts.build_messages(req, pack, loc)
        try:
            if on_delta is not None and hasattr(self.llm, "complete_stream"):
                response = await self.llm.complete_stream(
                    messages,
                    on_delta,
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
            else:
                response = await self.llm.complete(
                    messages,
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
        except LlmUnavailable as exc:
            import logging

            logging.getLogger("jiazu_api.narrative").warning("llm_unavailable: %s", getattr(exc, "reason", exc))
            return self._mock_produce(req, pack, loc, "llm_unavailable:%s" % exc.reason)
        except Exception as exc:  # LLM 层的任何意外都不得打断场景
            import logging

            logging.getLogger("jiazu_api.narrative").warning("llm_exception: %r", exc)
            return self._mock_produce(req, pack, loc, "llm_exception:%s" % type(exc).__name__)

        text = normalize_llm_text(getattr(response, "text", "") or "")
        # 英文模式硬约束：模型偶尔仍用中文；重写一次，仍不合格则英文模板兜底。
        if loc == "en" and _cjk_count(text) > 3:
            import logging

            logging.getLogger("jiazu_api.narrative").warning(
                "english_leak: cjk=%d; retrying once", _cjk_count(text)
            )
            try:
                retry_messages = list(messages) + [
                    {
                        "role": "system",
                        "content": "Your previous reply was not in English. Rewrite the scene entirely in English. "
                        "Never output Chinese characters (Hanzi); use pinyin for names and places.",
                    }
                ]
                response = await self.llm.complete(
                    retry_messages,
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
                text = normalize_llm_text(getattr(response, "text", "") or "")
            except Exception:
                pass
            if _cjk_count(text) > 3:
                return self._mock_produce(req, pack, loc, "not_english")
        try:
            from . import continuity as continuity_mod

            leak = continuity_mod.violation(text, req, loc)
        except Exception:
            leak = ""
        if leak:
            import logging

            logging.getLogger("jiazu_api.narrative").warning("continuity_fallback: %s", leak)
            # 只有硬违规（年龄常理 / 地点跳变）才整段替换；
            # 泛称说话人、提到不在场家人等软违规保留模型正文（只记录），不丢弃。
            if leak.startswith("AGE_LOGIC") or leak.startswith("OTHER_LOCATION") or leak.startswith("ABSENT_"):
                try:
                    from . import coherence as coherence_mod

                    text = coherence_mod.patch_leak(text, leak, req, loc)
                except Exception:
                    pass
        trace = gate_mod.run_text_gates(
            text,
            pack,
            loc,
            present_names=present_names,
            present_places=present_places,
            era_tag=getattr(req, "era_tag", "pre_qin"),
        )
        if not kn.gates_passed(trace):
            import logging

            logging.getLogger("jiazu_api.narrative").warning(
                "gate_fallback: %s | failed=%s | head=%s",
                kn.gate_trace_summary(trace),
                kn.failed_gate_names(trace),
                text[:300].replace("\n", " "),
            )
            fallback = self._mock_produce(
                req, pack, loc, "gate_fallback:" + kn.gate_trace_summary(trace)
            )
            # 保留失败 trace（可观测/可回归），再接模板 trace
            fallback.trace = list(trace) + list(fallback.trace)
            fallback.model = getattr(response, "model", self.model) or self.model
            fallback.prompt_tokens = int(getattr(response, "prompt_tokens", 0) or 0)
            fallback.completion_tokens = int(getattr(response, "completion_tokens", 0) or 0)
            fallback.cost_cny = float(getattr(response, "cost_cny", 0.0) or 0.0)
            return fallback

        min_weight = 15 if loc == "zh" else 5
        if kn.weight(text, loc) < min_weight:
            import logging

            logging.getLogger("jiazu_api.narrative").warning(
                "too_short: weight=%d < %d; falling back", kn.weight(text, loc), min_weight
            )
            return self._mock_produce(req, pack, loc, "too_short:%d" % kn.weight(text, loc))

        return _Produced(
            text=ensure_min_screens(text, loc),
            locale=loc,
            fact_pack=pack,
            trace=trace,
            model=getattr(response, "model", self.model) or self.model,
            prompt_tokens=int(getattr(response, "prompt_tokens", 0) or 0),
            completion_tokens=int(getattr(response, "completion_tokens", 0) or 0),
            cost_cny=float(getattr(response, "cost_cny", 0.0) or 0.0),
            fallback_used=False,
            reason="",
        )

    def _mock_produce(self, req: SceneRequest, pack: FactPack, loc: str, reason: str) -> _Produced:
        """确定性模板：2–4 屏，末屏补「你可做」动作钩子，并同样过闸门。"""

        screens = list(mock_mod.mock_screens(req, loc))
        if not screens:
            screens = [kn.DEFAULT_ACTION_HOOK[loc]]
        hook = kn.DEFAULT_ACTION_HOOK[loc]
        viewport = kn.Viewport(int(getattr(req, "viewport_width_px", DEFAULT_VIEWPORT_WIDTH) or DEFAULT_VIEWPORT_WIDTH))
        cap = kn.screen_budget(viewport, loc)
        if hook not in screens[-1]:
            if kn.weight(screens[-1], loc) + kn.weight(hook, loc) <= cap:
                screens[-1] = screens[-1] + "\n" + hook
            else:
                screens.append(hook)
        text = "\n\n".join(screens)
        try:
            from . import continuity as continuity_mod

            leak = continuity_mod.violation(text, req, loc)
        except Exception:
            leak = ""
        if leak:
            import logging

            logging.getLogger("jiazu_api.narrative").warning("continuity_fallback: %s", leak)
            name = (_present_names(req) or ("你",))[0]
            place = (_present_places(req) or ("屋里",))[0]
            if loc == "en":
                safe = "{} lies still in {} and listens. The stove crackles; someone passes the door and does not stop.\nThe light on the beam is still there.".format(name, place)
            else:
                safe = "{}在{}里没有急着做什么。灶火噼啪，有人从门前走过，脚步很轻。\n你睁着眼，看见屋梁上落着一点光。".format(name, place)
            return self._mock_produce_safe(req, pack, loc, safe)
        trace = gate_mod.run_text_gates(
            text,
            pack,
            loc,
            present_names=_present_names(req),
            present_places=_present_places(req),
            era_tag=getattr(req, "era_tag", "pre_qin"),
        )
        return _Produced(
            text=text,
            locale=loc,
            fact_pack=pack,
            trace=list(trace),
            model="mock-template",
            fallback_used=True,
            reason=reason,
            pre_screens=screens,
            mock_used=True,
        )

    # -- 组装 SceneBlock -------------------------------------------------

    def _assemble(self, req: SceneRequest, produced: _Produced) -> GenerationResult:
        loc = produced.locale
        viewport = kn.Viewport(int(getattr(req, "viewport_width_px", DEFAULT_VIEWPORT_WIDTH) or DEFAULT_VIEWPORT_WIDTH))
        cap = kn.screen_budget(viewport, loc)

        raw_screens = produced.pre_screens or kn.split_screens(produced.text, viewport, loc)
        # 真实模型可能只给一段；保证至少两屏（手机阅读节奏，L5 输出规范）
        if (
            not produced.pre_screens
            and len(raw_screens) == 1
            and "[SPEAK:" not in raw_screens[0]
            and "[INNER]" not in raw_screens[0]
        ):
            forced = _force_two_screens(raw_screens[0])
            if forced:
                raw_screens = forced
        screens: List[str] = []
        for screen in raw_screens or []:
            if kn.weight(screen, loc) > cap:
                screens.extend(kn.split_screens(screen, viewport, loc))
            else:
                screens.append(screen)
        if not screens:
            screens = [kn.DEFAULT_ACTION_HOOK[loc]]

        world = getattr(req, "world", None)
        location = getattr(world, "location", None) if world is not None else None
        time_label = str(getattr(world, "year_label", "") or "")
        place_label = str(getattr(location, "name", "") or "")
        weather = getattr(location, "weather", None) if location is not None else None
        reduced_motion = bool(getattr(req, "reduced_motion", False))
        gate_meta = gate_mod.trace_to_meta(produced.trace)
        actions = default_actions(loc, getattr(getattr(req, "character", None), "age_gy", None))

        blocks: List[SceneBlock] = []
        for index, screen in enumerate(screens):
            body, dialogue, inner = _parse_screen(screen, loc)
            meta = {
                "viewport": viewport,
                "screen_index": index + 1,
                "screen_count": len(screens),
                "is_last": index == len(screens) - 1,
                "mock": produced.is_mock,
                "fallback": produced.fallback_used,
                "fallback_reason": produced.reason,
                "fact_pack_hash": produced.fact_pack.hash,
                "gates": gate_meta,
                "reduced_motion": reduced_motion,
                "stream": "single_flush" if reduced_motion else "sentence",
                "locale_track": loc,
            }
            blocks.append(
                SceneBlock(
                    scene_id=produced.fact_pack.scene_id,
                    chunk_seq=index + 1,
                    kind=getattr(req, "kind", None),
                    locale=_locale_enum(loc),
                    time_label=time_label,
                    place_label=place_label,
                    body=body,
                    dialogue=dialogue,
                    inner=inner,
                    actions=actions,
                    weather=str(weather) if weather else None,
                    fact_pack_hash=produced.fact_pack.hash,
                    meta=meta,
                )
            )

        return GenerationResult(
            blocks=tuple(blocks),
            gate_trace=tuple(produced.trace),
            model=produced.model,
            prompt_tokens=produced.prompt_tokens,
            completion_tokens=produced.completion_tokens,
            cost_cny=produced.cost_cny,
            fallback_used=produced.fallback_used,
        )


class MockNarrator:
    """无 LLM 的确定性叙事器（CI / 无 key 演示 / 路由兜底）。"""

    def __init__(self) -> None:
        self._narrator = Narrator(offline=True)
        self.model = "mock-template"

    async def generate(self, req: SceneRequest) -> GenerationResult:
        return await self._narrator.generate(dataclasses.replace(req, mock=True))

    async def generate_bilingual(self, req: SceneRequest) -> Tuple[GenerationResult, GenerationResult]:
        return await self._narrator.generate_bilingual(dataclasses.replace(req, mock=True))


def make_narrator(
    settings: Any = None,
    *,
    llm: Optional[DeepSeekClient] = None,
    transport: Any = None,
    offline: bool = False,
) -> Narrator:
    """路由层工厂：无 key 时返回「LLM 客户端已置不可用」的 Narrator（不抛错）。

    routes 只需 ``narrator = make_narrator(settings)``；生成时自动降级到模板，
    也可显式传 ``offline=True``（CI 用 MockNarrator 等价）。
    """

    if offline:
        return Narrator(offline=True)
    if llm is None:
        llm = make_llm_client(settings, transport=transport)
    return Narrator(llm=llm)


__all__ = [
    "DEFAULT_ACTIONS_EN",
    "DEFAULT_ACTIONS_ZH",
    "DEFAULT_VIEWPORT_WIDTH",
    "MockNarrator",
    "Narrator",
    "default_actions",
    "make_narrator",
    "normalize_llm_text",
]
