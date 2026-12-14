"""POST /v1/command：玩家指令 → 场景（SSE 流式）。

管线（06 章 / 05 章）：
    text → 意图解析 → 事实包 → 叙事生成（kernel narrator，缺失时用 MockNarrator）
    → 六道闸门（P0 由 narrator 内部完成，此处记录 gate 结果）→ SSE 下发 → 落库

SSE 协议（08.10.6）：
    data: {SceneBlock JSON}\\n\\n    ← 每个 chunk 一帧
    event: done\\ndata: {sceneId, blocks, degraded}\\n\\n
"""

from __future__ import annotations

import asyncio
import logging

import dataclasses
import hashlib
import json
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import environment, models, repositories
from ..config import settings
from . import (
    clock_labels,
    current_player_id,
    game_seconds_now,
    get_db,
    require_character,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["command"])


def _scene_place_label(char: models.Character, locale: str, game_seconds: int = 0) -> str:
    """场景落库/史册使用的「城·区划」标签；让列传与信匣能读到玩家当时所在坊里。"""
    from .. import locations as _loc, openworld_map as _owm, sublocations as _sub

    base = _loc.location_label(char.location_id, locale)
    node = _owm.get_region(char.location_id)
    if node is None:
        return base
    district = _sub.current(char, node)
    if not district:
        return base
    name = str(district.get("en" if locale == "en" else "zh") or "")
    if not name:
        return base
    return "{} · {}".format(base, name)

# ---------------------------------------------------------------------------
# kernel 契约（try/except 降级：kernel 由队友并行实现，未就绪时不影响 API）
# ---------------------------------------------------------------------------

try:  # pragma: no cover - 取决于 kernel 是否已提供 narrative 模块
    from jiazu_kernel import balance as k_balance  # type: ignore
    from jiazu_kernel import contracts as k_contracts  # type: ignore
except Exception:  # pragma: no cover
    k_balance = None  # type: ignore
    k_contracts = None  # type: ignore

try:  # pragma: no cover - 首选 API 层叙事管线（LLM + 闸门 + 分屏）
    from jiazu_api.narrative import make_narrator  # type: ignore
except Exception:  # pragma: no cover
    try:  # 兼容旧内核导出（若存在）
        from jiazu_kernel.narrative import make_narrator  # type: ignore
    except Exception:
        make_narrator = None  # type: ignore


# ---------------------------------------------------------------------------
# 意图解析（P0：关键词；P1 换小模型/规则表）
# ---------------------------------------------------------------------------

_INTENT_RULES: Tuple[Tuple[str, str], ...] = (
    ("看", "look"),
    ("视", "look"),
    ("望", "look"),
    ("问", "ask"),
    ("说", "talk"),
    ("告", "talk"),
    ("去", "move"),
    ("往", "move"),
    ("行", "move"),
    ("做", "act"),
    ("拿", "act"),
    ("取", "act"),
    ("等", "wait"),
    ("睡", "sleep"),
    ("歇", "sleep"),
    ("家", "panel"),
    ("谱", "panel"),
    ("史", "panel"),
    ("忆", "memory"),
    ("信", "social"),
    ("市", "social"),
)


def detect_intent(text: str) -> str:
    t = (text or "").strip()
    for kw, intent in _INTENT_RULES:
        if t.startswith(kw):
            return intent
    if t.endswith("？") or t.endswith("?"):
        return "ask"
    return "act"


# ---------------------------------------------------------------------------
# MockNarrator：无 key / kernel 未就绪时的模板叙事（可玩、可测、零成本）
# ---------------------------------------------------------------------------

_LOCALE_TEXT = {
    "zh": {
        "look": "你抬眼四望。檐下的水滴落在石阶上，一下，又一下。远处有人在井边汲水。",
        "ask": "「{topic}么……」那人沉吟片刻，把手里的事停了停，「你问这个做什么？」",
        "talk": "他朝你点了点头，没有立刻开口。风把他的话吹散了一半。",
        "move": "你沿着土路走过去。两侧的屋墙夹着一条窄窄的天光。",
        "act": "你伸手去做，指节沾上了灰。事情没有想象中那么顺手。",
        "wait": "你站着等。日影从阶上慢慢挪开，一寸一寸。",
        "sleep": "你把草席铺开，听见隔壁的动静渐渐低下去。夜里会有梦。",
        "panel": "你翻开随身的东西。纸张或木牍的边缘已经起了毛。",
        "memory": "有些画面忽然浮上来，像隔着一层水。你说不清那是哪一年的事。",
        "social": "市井里人声杂沓。有人在叫卖，有人在争吵，有人只是蹲在墙根下晒背。",
    },
    "en": {
        "look": "You lift your eyes. Rainwater drips from the eaves onto the stone steps, once, again. Someone is drawing water at the well.",
        "ask": "“{topic}?” The man pauses, his hands still. “Why do you ask?”",
        "talk": "He nods at you, but does not speak at once. The wind carries half of it away.",
        "move": "You walk along the earthen road. The walls on either side hold a narrow strip of sky.",
        "act": "You reach out. Dust gathers on your knuckles; it is less easy than it looked.",
        "wait": "You wait. The shadow of the eaves moves off the steps, inch by inch.",
        "sleep": "You lay out the straw mat. The sounds next door thin out. There will be dreams tonight.",
        "panel": "You open what you carry. The edges have gone soft with handling.",
        "memory": "Something surfaces, as if from under water. You cannot say which year it belongs to.",
        "social": "The market is loud with voices — hawkers, quarrels, a man warming his back against a wall.",
    },
}

_ACTION_LABELS = {
    "zh": (("看",), ("问",), ("去",), ("等",), ("家",)),
    "en": (("Look",), ("Ask",), ("Go",), ("Wait",), ("Home",)),
}


def _fallback_contracts() -> Any:
    """kernel 未就绪时的最小枚举兜底（保证 API 可独立运行）。"""

    class _Locale:
        ZH = "zh"
        EN = "en"

    class _SceneKind:
        DAILY = "daily"
        ENCOUNTER = "encounter"

    class _Snap:
        def __init__(self, **kw: Any) -> None:
            self.__dict__.update(kw)

    return _Locale, _SceneKind, _Snap


class MockNarrator:
    """实现 kernel ``Narrator`` 协议：``async generate(SceneRequest) -> GenerationResult``。"""

    model_name = "mock-template-v1"

    async def generate(self, req: Any) -> Any:
        intent = getattr(req, "intent", None) or "act"
        locale = getattr(req.locale, "value", req.locale) if hasattr(req, "locale") else "zh"
        locale = "en" if str(locale) == "en" else "zh"

        topic = ""
        raw = getattr(req.command, "raw_text", "") if hasattr(req, "command") else ""
        if intent == "ask" and len(raw) > 1:
            topic = raw[1:].strip() or "此事"

        template = _LOCALE_TEXT[locale].get(str(intent), _LOCALE_TEXT[locale]["act"])
        body_text = template.format(topic=topic) if "{topic}" in template else template

        labels = clock_labels(getattr(req.world, "game_seconds", 0))
        place = getattr(getattr(req.world, "location", None), "name", settings.default_location_label)

        if k_contracts is not None:
            loc = k_contracts.Locale.EN if locale == "en" else k_contracts.Locale.ZH
            kind = k_contracts.SceneKind.ENCOUNTER if req.kind in ("encounter", k_contracts.SceneKind.ENCOUNTER) else k_contracts.SceneKind.DAILY
            actions = tuple(
                k_contracts.SceneAction(label=lbl, command=lbl)
                for lbl in _ACTION_LABELS[locale][0][0]
            )
            block = k_contracts.SceneBlock(
                scene_id=getattr(req.fact_pack, "scene_id", "") or "scn_pending",
                chunk_seq=0,
                kind=kind,
                locale=loc,
                time_label=labels["display"],
                place_label=place,
                body=(k_contracts.Paragraph(text=body_text),),
                inner=None,
                actions=actions,
                system=("MOCK 模式：模板叙事，未调用真实模型。" if locale == "zh" else "MOCK mode: templated narration, no real model called."),
                fact_pack_hash=getattr(req.fact_pack, "hash", None),
                meta={"mock": True, "intent": str(intent)},
            )
            result = k_contracts.GenerationResult(
                blocks=(block,),
                gate_trace=(),
                model=self.model_name,
                prompt_tokens=0,
                completion_tokens=len(body_text),
                cost_cny=0.0,
                fallback_used=True,
            )
            return result

        # 无 kernel 契约时的纯 dict 兜底（供极端情况下自测）
        Locale, SceneKind, Snap = _fallback_contracts()
        block = Snap(
            scene_id="scn_pending",
            chunk_seq=0,
            kind="encounter" if str(getattr(req, "kind", "daily")) == "encounter" else "daily",
            locale=locale,
            time_label=labels["display"],
            place_label=place,
            body=(Snap(text=body_text, style="body"),),
            dialogue=(),
            inner=None,
            actions=tuple(Snap(label=lbl, command=lbl, hint=None) for lbl in _ACTION_LABELS[locale][0]),
            system=("MOCK 模式",),
            weather=None,
            fact_pack_hash=None,
            meta={"mock": True},
        )
        return Snap(blocks=(block,), gate_trace=(), model=self.model_name,
                    prompt_tokens=0, completion_tokens=len(body_text), cost_cny=0.0, fallback_used=True)


_narrator_cache: Optional[Any] = None
_MOCK = MockNarrator()


def get_narrator() -> Any:
    """优先使用 jiazu_api.narrative（LLM + 闸门 + 分屏）；不可用回退内置 Mock。"""
    global _narrator_cache
    if make_narrator is None:
        return _MOCK
    if _narrator_cache is not None:
        return _narrator_cache
    calls = []
    if settings.use_mock_llm:
        calls = [lambda: make_narrator(offline=True), lambda: make_narrator(None, offline=True)]
    else:
        calls = [lambda: make_narrator(settings), lambda: make_narrator()]
    for call in calls:
        try:
            _narrator_cache = call()
            return _narrator_cache
        except Exception:
            continue
    return _MOCK


# ---------------------------------------------------------------------------
# dataclass 依赖图构建（DB 行 → kernel 快照）
# ---------------------------------------------------------------------------


def world_year_label(game_seconds: int, volume: Optional[models.Volume], locale: str = "zh") -> str:
    labels = clock_labels(game_seconds)
    # 只有世界年仍落在卷的年代窗口内，才把卷名并入时间标签；
    # 跨越史册翻页/世界钟推进后仍显示旧卷名，会让“成康之治”和“孝王六年”自相矛盾。
    ry = int(labels.get("gameYear") or 0)
    in_range = volume is not None and int(getattr(volume, "start_game_year", 0)) <= ry <= int(getattr(volume, "end_game_year", 0))
    if locale == "en":
        year = labels["yearLabelEn"]
        if in_range:
            return "{} · {}".format(volume.title_en or volume.era_label, year)
        return year
    if in_range:
        return "{}·{}".format(volume.era_label, labels["yearLabel"])
    return labels["yearLabel"]


def build_scene_request(
    *,
    player: models.Player,
    char: models.Character,
    identity: Optional[models.Identity],
    volume: Optional[models.Volume],
    raw_text: str,
    locale: str,
    viewport_width: int,
    game_seconds: int,
    intent: Optional[str] = None,
    kind: str = "daily",
    memories: Sequence[Any] = (),
    nearby: Sequence[Any] = (),
    continuity: Optional[Dict[str, Any]] = None,
    persona: Optional[Dict[str, Any]] = None,
    items: Sequence[str] = (),
    scripted: Sequence[Any] = (),
    season: Optional[Dict[str, str]] = None,
    memory_brief: str = "",
    titles: Sequence[str] = (),
    extra_facts: Sequence[Tuple[str, str, str]] = (),
    story_beats: Sequence[str] = (),
    story_pending: Sequence[str] = (),
    story_state: Optional[Dict[str, Any]] = None,
) -> Tuple[Any, Any, Any]:
    """返回 (SceneRequest, FactPack, request_id)。kernel 缺失时用轻量对象兜底。"""
    request_id = repositories.new_id("rq")
    era_tag = "pre_qin"
    try:
        from jiazu_kernel.calendar import era_tag_of  # type: ignore

        era_tag = era_tag_of(game_seconds)
    except Exception:
        era_tag = "pre_qin"
    detected = intent or detect_intent(raw_text)
    scene_id = repositories.new_id("sc")
    from .. import locations as locations_mod

    loc_label = _scene_place_label(char, locale, game_seconds)

    facts = (
        ("character.name", char.name, "person"),
        ("character.age_gy", str(round(float(char.age_gy or 0.0), 2)), "number"),
        ("character.gender", char.gender, "person"),
        ("character.premise", str((char.attributes or {}).get("birthPremise") or ""), "state"),
        ("place.name", loc_label, "place"),
        ("time.display", clock_labels(game_seconds)["displayEn"] if locale == "en" else clock_labels(game_seconds)["display"], "number"),
        (
            "world.market_state",
            __import__("jiazu_api.market", fromlist=["harvest_label"]).harvest_label(game_seconds),
            "state",
        ),
        ("identity.clan_name", (identity.clan_name if identity else ""), "state"),
        ("identity.surname", (identity.surname if identity else ""), "state"),
        ("season.label", environment.season_of(game_seconds, locale), "state"),
        ("place.weather", environment.weather_of(game_seconds, char.location_id, locale), "state"),
    )
    try:
        from .. import openworld_map as _owm
        _region = _owm.get_region(char.location_id)
        if _region is not None:
            _prof = _owm.region_profile(_region)
            facts = facts + (
                ("place.terrain", _prof["terrainZh"], "place"),
                ("place.customs", "、".join(_prof["customs"]), "state"),
            )
            try:
                from .. import sublocations as _subloc
                _dist = _subloc.current(char, _region)
                if _dist:
                    facts = facts + (
                        ("place.district", str(_dist.get("zh") or ""), "place"),
                        ("place.district_kind", str(_dist.get("kind") or ""), "place"),
                        ("place.district_note", str(_dist.get("note") or ""), "state"),
                        ("place.district_ambient", _subloc.ambient(_region, _dist, game_seconds, locale), "state"),
                        ("place.district_directive", _subloc.directive(_region, _dist, locale), "state"),
                        ("place.district_affair", "{}：{}".format((_subloc.affair(_region, _dist, locale) or {}).get("title", ""), (_subloc.affair(_region, _dist, locale) or {}).get("body", "")), "state"),
                    )
            except Exception:
                pass
            try:
                from .. import era_institutions as _inst
                _idata = _inst.module_institutions(str(_region.get("moduleId") or ""))
                _cats = {c["id"]: c["text"] for c in (_idata.get("categories") or [])}
                for _k, _prefix in (("polity", "era.polity"), ("military", "era.military"), ("finance", "era.finance"), ("custom", "era.custom")):
                    if _cats.get(_k):
                        facts = facts + ((_prefix, _cats[_k], "state"),)
                from .. import era_economy as _econ
                _ec = _econ.for_module(str(_region.get("moduleId") or ""))
                if _ec.get("known"):
                    facts = facts + (
                        ("era.currency", str(_ec.get("currency") or ""), "state"),
                        ("era.credit", str(_ec.get("credit") or ""), "state"),
                    )
                from .. import era_fiscal as _fiscal
                _fs = _fiscal.for_module(str(_region.get("moduleId") or ""))
                if _fs.get("known"):
                    facts = facts + (
                        ("era.tax", str(_fs.get("label") or ""), "state"),
                        ("era.corvee", "每岁役{}日".format(_fs.get("corveeDays") or 0), "state"),
                    )
                from .. import era_law as _law
                _lw = _law.for_module(str(_region.get("moduleId") or ""))
                if _lw.get("known"):
                    facts = facts + (
                        ("era.law", str(_lw.get("code") or ""), "state"),
                        ("era.court", str(_lw.get("court") or ""), "state"),
                    )
                from .. import era_exam as _exam
                _ex = _exam.for_module(str(_region.get("moduleId") or ""))
                if _ex.get("known"):
                    facts = facts + (
                        ("era.exam", str(_ex.get("label") or ""), "state"),
                        ("era.exam_method", str(_ex.get("method") or ""), "state"),
                    )
                from .. import era_military as _mil
                _mi = _mil.for_module(str(_region.get("moduleId") or ""))
                if _mi.get("known"):
                    facts = facts + (
                        ("era.military_system", str(_mi.get("label") or ""), "state"),
                        ("era.military_pay", str(_mi.get("pay") or ""), "state"),
                    )
                from .. import era_ritual as _ritual
                _ri = _ritual.for_module(str(_region.get("moduleId") or ""))
                if _ri.get("known"):
                    facts = facts + (
                        ("era.rites", "、".join(_ri.get("rites") or []), "state"),
                        ("era.festivals", "、".join(_ri.get("festivals") or []), "state"),
                    )
                from .. import era_school as _school
                _sc = _school.for_module(str(_region.get("moduleId") or ""))
                if _sc.get("known"):
                    facts = facts + (
                        ("era.school", str(_sc.get("label") or ""), "state"),
                        ("era.curriculum", "、".join(_sc.get("curriculum") or []), "state"),
                    )
                from .. import era_banquet as _ban
                _ba = _ban.for_module(str(_region.get("moduleId") or ""))
                if _ba.get("known"):
                    facts = facts + (
                        ("era.banquet", str(_ba.get("label") or ""), "state"),
                        ("era.banquet_customs", "、".join(_ba.get("customs") or []), "state"),
                    )
                from .. import era_censor as _censor
                _ce = _censor.for_module(str(_region.get("moduleId") or ""))
                if _ce.get("known"):
                    facts = facts + (
                        ("era.censor", str(_ce.get("office") or ""), "state"),
                        ("era.censor_method", str(_ce.get("method") or ""), "state"),
                    )
                from .. import era_frontier as _frontier
                _fr = _frontier.for_module(str(_region.get("moduleId") or ""))
                if _fr.get("known"):
                    facts = facts + (
                        ("era.frontier", str(_fr.get("label") or ""), "state"),
                        ("era.frontier_threat", str(_fr.get("threat") or ""), "state"),
                    )
                from .. import era_disaster as _dis
                _di = _dis.for_module(str(_region.get("moduleId") or ""))
                if _di.get("known"):
                    facts = facts + (
                        ("era.disaster", "、".join(_di.get("hazards") or []), "state"),
                        ("era.relief", "、".join(_di.get("relief") or []), "state"),
                    )
                from .. import era_trade as _trade
                _tr = _trade.for_module(str(_region.get("moduleId") or ""))
                if _tr.get("known"):
                    facts = facts + (
                        ("era.trade_routes", "、".join(_tr.get("routes") or []), "state"),
                        ("era.trade_goods", "、".join(_tr.get("goods") or []), "state"),
                    )
                from .. import era_shipping as _ship
                _sh = _ship.for_module(str(_region.get("moduleId") or ""))
                if _sh.get("known"):
                    facts = facts + (
                        ("era.shipping_vessels", "、".join(_sh.get("vessels") or []), "state"),
                        ("era.shipping_routes", "、".join(_sh.get("routes") or []), "state"),
                    )
                from .. import era_battle as _bt
                _btl = _bt.for_module(str(_region.get("moduleId") or ""))
                if _btl.get("known"):
                    facts = facts + (
                        ("era.battle_enemies", "、".join(_btl.get("enemies") or []), "state"),
                        ("era.battle_defense", str(_btl.get("defense") or ""), "state"),
                    )
            except Exception:
                pass
    except Exception:
        pass
    if season:
        if season.get("title"):
            facts = facts + (("season.title", str(season.get("title")), "state"),)
        if season.get("era"):
            facts = facts + (("season.era", str(season.get("era")), "state"),)
    if titles:
        _titles = "、".join(str(t) for t in titles if t)
        if _titles:
            facts = facts + (("character.titles", _titles, "state"),)
    if memory_brief:
        facts = facts + (("life.memory_brief", str(memory_brief)[:160], "memory"),)
    if items:
        _items = "、".join(str(i) for i in list(items)[:8] if i)
        if _items:
            facts = facts + (("life.items", _items, "state"),)
    if persona:
        _persona = [str(v) for v in persona.values() if isinstance(v, (str, int, float)) and str(v)]
        if _persona:
            facts = facts + (("character.persona", "；".join(_persona)[:200], "state"),)
    if scripted:
        _scripted = "；".join(
            str(getattr(e, "title_zh", "") or "") for e in scripted if getattr(e, "title_zh", "")
        )
        if _scripted:
            facts = facts + (("history.scripted", _scripted, "state"),)
    if extra_facts:
        facts = facts + tuple((str(k), str(v), str(kind)) for k, v, kind in extra_facts)
    if story_beats:
        facts = facts + (("story.recent", "；".join(str(x) for x in story_beats)[:300], "memory"),)
    if story_pending:
        facts = facts + (("story.pending", "；".join(str(x) for x in story_pending)[:300], "memory"),)
    if story_state:
        _st = story_state.get("stage") or {}
        facts = facts + (
            ("story.mainline", str(story_state.get("title") or ""), "state"),
            ("story.stage", str(_st.get("zh") or ""), "state"),
            ("story.stage_meaning", str(_st.get("meaning") or ""), "state"),
            ("story.conflict", str(story_state.get("conflict") or 2), "state"),
            ("story.stakes", str(story_state.get("stakes") or ""), "state"),
            ("story.directive", (
                "冲突强度{}/5。本场必须推进「{}」这条主线：{} 只写当代人可感知的动作、对话与代价，不要跳出场景总结。".format(
                    story_state.get("conflict") or 2, story_state.get("title") or "", story_state.get("nextHint") or ""
                )
            ), "instruction"),
        )
    drama_data = (continuity or {}).get("drama") or {}
    if drama_data.get("question"):
        facts = facts + (
            ("drama.question", str(drama_data.get("question", "")), "state"),
            ("drama.stakes", str(drama_data.get("stakes", "")), "state"),
        )
    present = list((continuity or {}).get("present") or [])
    facts = facts + tuple(
        ("present.name", str(p.get("name", "")), "person") for p in present if p.get("name")
    )
    facts = facts + tuple(
        ("absent.name", "{}（{}，不在场）".format(p.get("name", ""), p.get("relation", "家人")), "state")
        for p in ((continuity or {}).get("absent_family") or [])
        if p.get("name")
    )
    if continuity:
        facts = facts + (
            ("continuity.location", str(continuity.get("location", "")), "place"),
            ("continuity.last_scene", str(continuity.get("last_scene_text", "")), "memory"),
            ("continuity.present", "、".join(str(p.get("name", "")) for p in present) or "无", "state"),
        )
        soc = (continuity or {}).get("social") or {}
        if soc:
            facts = facts + (
                ("social.stage", str(soc.get("stage", "")), "state"),
                ("social.rank", str(soc.get("rank", "")), "state"),
                ("social.role", str(soc.get("role", "")), "state"),
                ("social.occupation", str(soc.get("occupation", "")), "state"),
                ("social.constraints", "；".join(str(v) for v in (soc.get("reasons") or {}).values()) or "无", "state"),
            )
        _hist = "；".join(
            str(h.get("text", "")) for h in ((continuity or {}).get("history") or []) if h.get("text")
        )
        if _hist:
            facts = facts + (("history.recent", _hist, "state"),)
        seed_data = (continuity or {}).get("scene_seed") or {}
        if seed_data.get("situation"):
            facts = facts + (
                ("scene.seed", str(seed_data.get("situation", "")), "state"),
                ("scene.hook", str(seed_data.get("hook", "")), "state"),
            )
        causal = (continuity or {}).get("causal") or {}
        for mark in (causal.get("marks") or [])[-4:]:
            if str(mark.get("kind") or "") in ("world", "action", "interaction", "command"):
                continue
            mark_text = (mark.get("textEn") if locale == "en" else mark.get("text")) or mark.get("text") or ""
            if mark_text:
                facts = facts + (("causal.mark", "{}：{}".format(mark.get("title", ""), mark_text), "memory"),)
        for pending in (causal.get("pending") or [])[:4]:
            if str(pending.get("domain") or "") == "world" or str(pending.get("code") or "").startswith(("world.", "action.", "interaction.", "command.")):
                continue
            if pending.get("summary"):
                facts = facts + (("causal.pending", "{}（约{}日后）".format(pending.get("summary", ""), pending.get("daysLeft", 0)), "state"),)
        for skill, value in list((causal.get("skills") or {}).items())[:6]:
            facts = facts + (("life.skill", "{}={}".format(skill, value), "state"),)
        action_data = (continuity or {}).get("action_contract") or (continuity or {}).get("action") or {}
        if action_data:
            facts = facts + (
                ("action.id", str(action_data.get("actionId", "")), "state"),
                ("action.label", str(action_data.get("actionLabel", "")), "state"),
                ("action.selected", str(action_data.get("selectedText", "")), "state"),
                ("action.target", str(action_data.get("targetName", "")), "person"),
                ("action.requested_target", str(action_data.get("requestedTargetName", "")), "person"),
                ("action.effects", "；".join(str(e.get("label", "")) for e in action_data.get("effects") or []), "state"),
            )
    fact_hash = hashlib.sha256(
        json.dumps([[k, v] for k, v, _ in facts], ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()

    if k_contracts is None:  # 极端兜底：无 kernel 契约
        class _Req:
            pass

        req = _Req()
        req.command = type("C", (), {"request_id": request_id, "raw_text": raw_text, "intent": detected})()
        req.locale = "en" if locale == "en" else "zh"
        req.kind = kind
        req.fact_pack = type("F", (), {"scene_id": scene_id, "hash": fact_hash})()
        req.world = type("W", (), {"game_seconds": game_seconds, "location": type("L", (), {"name": loc_label})()})()
        req.era_tag = era_tag
        req.nearby = tuple(nearby)
        req.continuity = continuity
        return req, req.fact_pack, request_id

    loc_enum = k_contracts.Locale.EN if locale == "en" else k_contracts.Locale.ZH
    device_map = {
        "phone": k_contracts.DeviceKind.PHONE,
        "tablet": k_contracts.DeviceKind.TABLET,
        "desktop": k_contracts.DeviceKind.DESKTOP,
        "terminal": k_contracts.DeviceKind.TERMINAL,
    }
    command = k_contracts.Command(
        request_id=request_id,
        player_id=player.id,
        character_id=char.id,
        locale=loc_enum,
        raw_text=raw_text,
        intent=None,
        target=None,
        args={"intent": detected, "viewport_width": viewport_width},
        device=device_map.get(player.device, k_contracts.DeviceKind.PHONE),
    )
    from .. import openworld as openworld_mod, worldclock as worldclock_mod

    try:
        _region = openworld_mod.current_region(char, game_seconds)
        _region_kind = str(_region.get("kind") or "")
        _kind_zh = openworld_mod.KIND_LABELS.get(_region_kind, (_region_kind, _region_kind))[0]
        _region_id = str(_region.get("regionId") or "") or "zhouyuan"
    except Exception:
        _kind_zh = "里"
        _region_id = "zhouyuan"
    world = k_contracts.WorldSnapshot(
        clock_generation=worldclock_mod.generation(),
        game_seconds=game_seconds,
        year_label=world_year_label(game_seconds, volume, locale),
        volume_id=volume.id if volume else None,
        volume_state=(
            getattr(k_contracts.VolumeState, (volume.state or "live").upper(), k_contracts.VolumeState.LIVE)
            if volume
            else k_contracts.VolumeState.LIVE
        ),
        location=k_contracts.LocationSnapshot(
            location_id=char.location_id,
            name=loc_label,
            kind=_kind_zh,
            region_id=_region_id,
            parent_id=None,
            weather=environment.weather_of(game_seconds, char.location_id, locale),
            season_label=environment.season_of(game_seconds, locale),
        ),
        scripted_events_due=tuple(
            str(getattr(e, "title_zh", "") or "") for e in scripted if getattr(e, "title_zh", "")
        ),
        public_flags={"mock": "1" if settings.use_mock_llm else "0"},
    )
    snapshot = k_contracts.CharacterSnapshot(
        character_id=char.id,
        identity_id=char.identity_id,
        name=char.name,
        gender=k_contracts.Gender.FEMALE if char.gender == "female" else k_contracts.Gender.MALE,
        birth_game_seconds=int(char.birth_game_seconds or 0),
        age_gy=float(char.age_gy or 0.0),
        household_id=char.household_id,
        family_id=char.family_id,
        zong_id=char.zong_id,
        titles=tuple(str(t) for t in titles if t),
        attributes=dict(char.attributes or {}),
        is_first_life=bool(char.is_first_life),
        first_life_grace_active=bool(char.is_first_life and float(char.age_gy or 0) < 12.0),
        memory_brief=str(memory_brief or ""),
        soul_id=char.soul_id,
        items=tuple(str(i) for i in list(items)[:8]),
        persona=dict(persona or {}),
    )
    fact_pack = k_contracts.FactPack(
        scene_id=scene_id,
        facts=tuple(k_contracts.Fact(key=k, value=v, kind=kd) for k, v, kd in facts),
        hash=fact_hash,
    )
    req = k_contracts.SceneRequest(
        command=command,
        world=world,
        character=snapshot,
        locale=loc_enum,
        kind=k_contracts.SceneKind.ENCOUNTER if kind == "encounter" else k_contracts.SceneKind.DAILY,
        fact_pack=fact_pack,
        memories=tuple(memories),
        nearby=tuple(nearby),
        viewport_width_px=int(viewport_width),
        reduced_motion=False,
        mock=settings.use_mock_llm,
        era_tag=era_tag,
        scripted_events=tuple(scripted),
        continuity=continuity,
    )
    return req, fact_pack, request_id


# ---------------------------------------------------------------------------
# SceneBlock → dict（三端共用结构化块；Enum 转字符串）
# ---------------------------------------------------------------------------


def _plain(value: Any) -> Any:
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "value") and not isinstance(value, (dict, list, tuple)):
        return value.value
    if dataclasses.is_dataclass(value):
        return {f.name: _plain(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return str(value)


def block_to_dict(block: Any) -> Dict[str, Any]:
    data = _plain(block)
    if not isinstance(data, dict):  # pragma: no cover - 防御
        return {"raw": str(block)}
    data.setdefault("scene_id", "")
    return data


def sse_frame(payload: Dict[str, Any]) -> str:
    return "data: " + json.dumps(payload, ensure_ascii=False) + "\n\n"


def sse_event(event: str, payload: Dict[str, Any]) -> str:
    return "event: {}\ndata: {}\n\n".format(event, json.dumps(payload, ensure_ascii=False))


SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


# ---------------------------------------------------------------------------
# 场景生成 + 落库（命令与偶遇共用）
# ---------------------------------------------------------------------------


async def _fusion_facts(
    session: AsyncSession, char: models.Character, gs: int, locale: str
) -> List[Tuple[str, str, str]]:
    """把关系/遗物/家产/契约/异兆/书信/榜文/公社/教派/宿缘/前世记忆并入叙事事实包。"""
    facts: List[Tuple[str, str, str]] = []

    # 关系（前 5，按强度+仇怨排序）
    try:
        rel_rows = list(
            (
                await session.execute(
                    select(models.Relation)
                    .where(models.Relation.from_character_id == char.id)
                    .order_by((models.Relation.strength + models.Relation.enmity).desc())
                    .limit(5)
                )
            )
            .scalars()
            .all()
        )
        for rel in rel_rows:
            target = await session.get(models.Character, rel.to_character_id)
            if target is None or not target.name:
                continue
            facts.append(
                (
                    "relation",
                    "{}（{}，信任{:.1f}，仇怨{:.1f}）".format(
                        target.name, rel.stage or "", float(rel.trust or 0.0), float(rel.enmity or 0.0)
                    ),
                    "person",
                )
            )
    except Exception:
        pass

    # 多世遗物
    try:
        if char.soul_id:
            rows = list(
                (
                    await session.execute(
                        select(models.Heirloom)
                        .where(models.Heirloom.soul_id == char.soul_id)
                        .where(models.Heirloom.status.in_(["waiting", "claimed"]))
                        .limit(2)
                    )
                )
                .scalars()
                .all()
            )
            for h in rows:
                facts.append(("heirloom", "{}（{}所遗）".format(h.item_name, h.from_name), "state"))
    except Exception:
        pass

    # 家产
    try:
        if char.household_id:
            house = await session.get(models.Household, char.household_id)
            if house is not None:
                facts.append(
                    (
                        "household.economy",
                        "家产{:.0f}贝，田{:.0f}亩，粮{:.0f}斗，债{:.0f}贝".format(
                            float(house.wealth_bei or 0.0),
                            float(house.land_mu or 0.0),
                            float(house.grain_dou or 0.0),
                            float(house.debt_bei or 0.0),
                        ),
                        "state",
                    )
                )
    except Exception:
        pass

    # 待办社交契约
    try:
        rows = list(
            (
                await session.execute(
                    select(models.SocialContract)
                    .where(
                        (models.SocialContract.proposer_character_id == char.id)
                        | (models.SocialContract.counterparty_character_id == char.id)
                    )
                    .where(models.SocialContract.status == "pending")
                    .limit(3)
                )
            )
            .scalars()
            .all()
        )
        for c in rows:
            facts.append(("contract.pending", "{}：{}".format(c.kind, c.terms), "state"))
    except Exception:
        pass

    # 未读异兆
    try:
        rows = list(
            (
                await session.execute(
                    select(models.Omen)
                    .where(models.Omen.character_id == char.id)
                    .where(models.Omen.status == "unread")
                    .limit(3)
                )
            )
            .scalars()
            .all()
        )
        for o in rows:
            facts.append(("omen.unread", o.text, "event"))
    except Exception:
        pass

    # 未读书信
    try:
        rows = list(
            (
                await session.execute(
                    select(models.Letter)
                    .where(models.Letter.to_character_id == char.id)
                    .where(models.Letter.read.is_(False))
                    .limit(3)
                )
            )
            .scalars()
            .all()
        )
        for le in rows:
            facts.append(
                ("letter.unread", "{}：{}".format(le.sender_label or "某人", str(le.body or "")[:80]), "event")
            )
    except Exception:
        pass

    # 同地未过期榜文
    try:
        rows = list(
            (
                await session.execute(
                    select(models.BoardPost)
                    .where(models.BoardPost.location_id == char.location_id)
                    .where(
                        models.BoardPost.expires_game_seconds.is_(None)
                        | (models.BoardPost.expires_game_seconds >= gs)
                    )
                    .order_by(models.BoardPost.game_seconds.desc())
                    .limit(3)
                )
            )
            .scalars()
            .all()
        )
        for b in rows:
            facts.append(("board.post", str(b.text or "")[:60], "event"))
    except Exception:
        pass

    # 开放公社事件
    try:
        rows = list(
            (
                await session.execute(
                    select(models.CommunityEvent)
                    .where(models.CommunityEvent.place_id == char.location_id)
                    .where(models.CommunityEvent.status == "open")
                    .limit(2)
                )
            )
            .scalars()
            .all()
        )
        for ev in rows:
            facts.append(("community.event", ev.title, "event"))
    except Exception:
        pass

    # 教派
    try:
        rows = list(
            (
                await session.execute(
                    select(models.CultMembership)
                    .where(models.CultMembership.character_id == char.id)
                    .where(models.CultMembership.status == "member")
                )
            )
            .scalars()
            .all()
        )
        for cm in rows:
            facts.append(("cult.member", "{}（{}）".format(cm.cult_id, cm.rank), "state"))
    except Exception:
        pass

    # 宿缘（跨世未了）
    try:
        if char.soul_id:
            rows = list(
                (
                    await session.execute(
                        select(models.KarmaThread)
                        .where(models.KarmaThread.soul_id == char.soul_id)
                        .where(models.KarmaThread.state == "open")
                        .order_by(models.KarmaThread.weight.desc())
                        .limit(3)
                    )
                )
                .scalars()
                .all()
            )
            for k in rows:
                facts.append(("karma.open", str(k.summary or ""), "memory"))
    except Exception:
        pass

    # 前世记忆（本世之外，同一灵魂）
    try:
        if char.soul_id:
            rows = list(
                (
                    await session.execute(
                        select(models.Memory)
                        .where(models.Memory.soul_id == char.soul_id)
                        .where(models.Memory.character_id != char.id)
                        .where(models.Memory.kind == "past_life")
                        .order_by(models.Memory.clarity.desc(), models.Memory.game_seconds.desc())
                        .limit(3)
                    )
                )
                .scalars()
                .all()
            )
            for m in rows:
                cl = float(m.clarity or 1.0)
                prefix = "犹记：" if cl >= 0.7 else "隐约记得："
                facts.append(("memory.past", prefix + str(m.summary or "")[:130], "memory"))
    except Exception:
        pass

    return facts


async def generate_and_persist(
    *,
    session: AsyncSession,
    player: models.Player,
    char: models.Character,
    raw_text: str,
    locale: str,
    viewport_width: int,
    kind: str = "daily",
    intent: Optional[str] = None,
    game_seconds: Optional[int] = None,
    on_delta: Any = None,
    action_id: Optional[str] = None,
    action_result: Optional[Dict[str, Any]] = None,
    natural: Optional[Dict[str, Any]] = None,
    client_command_id: Optional[str] = None,
    force_mock: bool = False,
    focus_action: Optional[Dict[str, Any]] = None,
    focus_character: Optional[models.Character] = None,
    focus_name: str = "",
    focus_hint: str = "",
) -> Tuple[models.Scene, Dict[str, Any]]:
    story_state: Dict[str, Any] = {}
    try:
        from .. import story_engine as _story_engine
        story_state = await _story_engine.state(session, char, int(game_seconds or 0))
    except Exception:
        story_state = {}

    gs = game_seconds if game_seconds is not None else game_seconds_now()
    from .. import timeline as timeline_mod

    char_repo = repositories.CharacterRepo(session)
    scene_repo = repositories.SceneRepo(session)
    vol_repo = repositories.VolumeRepo(session)

    identity = await session.get(models.Identity, char.identity_id)
    from .. import protocol as social_protocol

    # 到年史实（含个人史载事件）在正常逐日游玩中也要落库，不只刷新时。
    try:
        from ..history_engine import apply_due as _apply_history_due

        await _apply_history_due(session, char, gs)
    except Exception:
        pass
    from .. import causality

    await causality.apply_due(session, char, gs)
    causal_ctx = await causality.context(session, char, gs)
    social = await social_protocol.social_state(session, char)
    history_rows = list(
        (
            await session.execute(
                select(models.Event)
                .where(models.Event.character_id == char.id)
                .where(models.Event.type == "history.impact")
                .order_by(models.Event.game_seconds.desc())
                .limit(3)
            )
        )
        .scalars()
        .all()
    )
    recent_history = [
        {"title": str((e.payload or {}).get("title", "")), "text": str((e.payload or {}).get("text", ""))}
        for e in history_rows
    ]
    volume = await vol_repo.current()
    memories = await char_repo.list_memories(char.id, limit=5)
    memory_hits: List[Any] = []
    if k_contracts is not None:
        for m in memories:
            memory_hits.append(
                k_contracts.MemoryHit(
                    memory_id=m.id, kind=m.kind, summary=m.summary, clarity=float(m.clarity or 1.0)
                )
            )


    # ---- 连续性上下文：在场者 + 上一场（防止跨地点/跨人物脱钩）----
    from .. import locations as locations_mod

    loc_label = locations_mod.location_label(char.location_id, locale)
    present: List[Dict[str, Any]] = [
        {"characterId": char.id, "name": char.name, "kind": "self", "relation": "self"}
    ]
    nearby_cards: List[Any] = []
    at_home = False
    absent_family: List[Dict[str, Any]] = []
    # 同户家人：只有真正处在「家」的所在地时才算在场；否则明确列为不在场。
    if char.household_id:
        house = await session.get(models.Household, char.household_id)
        at_home = bool(house is not None and house.location_id == char.location_id)
        kin_rows = list(
            (
                await session.execute(
                    select(models.Character)
                    .where(models.Character.household_id == char.household_id)
                    .where(models.Character.id != char.id)
                    .where(models.Character.life_state == "alive")
                )
            )
            .scalars()
            .all()
        )
        for kin in kin_rows:
            if kin.life_state != "alive":
                continue
            if at_home:
                present.append(
                    {"characterId": kin.id, "name": kin.name, "kind": "npc", "relation": "household"}
                )
            else:
                relation = "母" if kin.gender == "female" and kin.age_gy and char.age_gy and kin.age_gy > char.age_gy else "家人"
                if kin.gender == "male" and kin.age_gy and char.age_gy and kin.age_gy > char.age_gy:
                    relation = "父"
                absent_family.append({"characterId": kin.id, "name": kin.name, "relation": relation})
    # 同地点的真实玩家（玩家互动只来自真实角色）
    others = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.location_id == char.location_id)
                .where(models.Character.id != char.id)
                .where(models.Character.life_state == "alive")
                .where(models.Character.is_npc.is_(False))
                .limit(6)
            )
        )
        .scalars()
        .all()
    )
    from .. import timeline as timeline_mod
    others = [o for o in others if timeline_mod.same_realm(char, o)]
    for other in others:
        present.append(
            {"characterId": other.id, "name": other.name, "kind": "player", "relation": "stranger"}
        )
        if k_contracts is not None:
            nearby_cards.append(
                k_contracts.StrangerCard(
                    stranger_id=other.id,
                    kind=k_contracts.StrangerKind.PLAYER,
                    display_name=other.name,
                    hint="同在此地（真实玩家）" if locale == "zh" else "Another real player here",
                    location_id=other.location_id,
                )
            )

    # 同地 NPC：入册具名者进入在场名册（陌生真人仍只给半知卡）
    try:
        npc_rows = list(
            (
                await session.execute(
                    select(models.Character)
                    .where(models.Character.location_id == char.location_id)
                    .where(models.Character.id != char.id)
                    .where(models.Character.life_state == "alive")
                    .where(models.Character.is_npc.is_(True))
                    .limit(3)
                )
            )
            .scalars()
            .all()
        )
        for npc in npc_rows:
            if not timeline_mod.same_realm(char, npc):
                continue
            if any(p.get("characterId") == npc.id for p in present):
                continue
            present.append(
                {"characterId": npc.id, "name": npc.name, "kind": "npc", "relation": "邻里"}
            )
    except Exception:
        pass

    # 偶遇搭话的指定对象：必须进入在场者与关系卡，不能只靠一句“向对方搭话”。
    focus_display = str(focus_name or "")
    if focus_character is not None:
        focus_display = str(focus_character.name or focus_display)
        if not any(p.get("characterId") == focus_character.id for p in present):
            present.append({
                "characterId": focus_character.id,
                "name": focus_display,
                "kind": "player" if not focus_character.is_npc else "npc",
                "relation": "stranger",
            })
        # L3 的“未相识不得具名”会与“指定对象必须出现”冲突：本场把目标从普通陌生人卡中移出，
        # 由动作契约明确授权写出该对象；不能既要求点名、又在 L3 里禁止点名。
        nearby_cards = [n for n in nearby_cards if getattr(n, "stranger_id", "") != focus_character.id]
    elif focus_display and not any(p.get("name") == focus_display for p in present):
        present.append({"characterId": "", "name": focus_display, "kind": "npc", "relation": "stranger"})

    last_scene = (
        await session.execute(
            select(models.Scene)
            .where(models.Scene.character_id == char.id)
            .order_by(models.Scene.game_seconds.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    last_text = ""
    last_meta: Dict[str, Any] = {}
    if last_scene is not None:
        pieces: List[str] = []
        for blk in (last_scene.blocks or []):
            for p in blk.get("body") or []:
                if p.get("text"):
                    pieces.append(str(p["text"]))
            for d in blk.get("dialogue") or []:
                if d.get("text"):
                    pieces.append("〔{}〕「{}」".format(d.get("speaker", ""), d["text"]))
        from ..causality import strip_mechanical_echo
        last_text = strip_mechanical_echo(" ".join(pieces))[:420]
        last_meta = {
            "sceneId": last_scene.id,
            "time": clock_labels(int(last_scene.game_seconds or 0))["displayEn" if locale == "en" else "display"],
            "place": last_scene.place_label,
            "command": last_scene.command_text,
        }
    is_continue = raw_text.strip().lower() in ("继续", "continue", "接着", "然后呢")
    seed_members = []
    if char.household_id and at_home:
        seed_members = list(
            (
                await session.execute(
                    select(models.Character)
                    .where(models.Character.household_id == char.household_id)
                    .where(models.Character.id != char.id)
                    .where(models.Character.life_state == "alive")
                    .limit(4)
                )
            )
            .scalars()
            .all()
        )
    try:
        from .. import scene_seed

        scene_seed_data = scene_seed.build(
            char, str((action_result or {}).get("actionId") or action_id or ""), gs, seed_members, at_home
        )
    except Exception:
        scene_seed_data = {}
    contract = None
    try:
        from .. import drama as drama_mod

        contract = await drama_mod.ensure_contract(
            session, char, gs, forbidden=[str(p.get("name")) for p in absent_family if p.get("name")]
        )
    except Exception:
        contract = None
    action_contract = dict(focus_action or action_result or {})
    action_contract["selectedText"] = raw_text
    if natural and natural.get("targetName") and not action_contract.get("targetName"):
        action_contract["requestedTargetName"] = str(natural.get("targetName") or "")
    if action_contract:
        action_contract.setdefault("actionId", action_id or "")
        action_contract.setdefault("actionLabel", str(action_contract.get("label") or action_contract.get("actionLabel") or ""))
    continuity = {
        "continue": is_continue,
        "causal": causal_ctx,
        "action_contract": action_contract,
        "drama": (
            {
                "contractId": contract.id,
                "question": contract.question,
                "stakes": contract.stakes,
                "hook": contract.hook,
                "choices": [{"id": c.get("id"), "label": c.get("label"), "hint": c.get("hint")} for c in (contract.choices or [])],
            }
            if contract is not None else {}
        ),
        "scene_seed": scene_seed_data,
        "location": loc_label,
        "time": clock_labels(gs)["displayEn" if locale == "en" else "display"],
        "present": present,
        "at_home": at_home,
        "absent_family": absent_family,
        "social": social,
        "action": action_result or {},
        "natural": natural or {},
        "history": recent_history,
        "last_scene": last_meta,
        "last_scene_text": last_text,
    }
    try:
        from .. import lifecycle as lifecycle_mod

        historical = await lifecycle_mod.historical_brief(session, char.identity_id, locale)
        if historical:
            continuity["historical"] = historical
    except Exception:
        pass

    # ---- 刚性史实 / 人格 / 物品 / 纪元：装配事实包前载入，确保进入 FactPack 与 hash ----
    extra_meta: Dict[str, Any] = {}
    if story_state:
        extra_meta["story"] = {
            "title": story_state.get("title") or "",
            "step": int(story_state.get("step") or 0),
            "stage": story_state.get("stage") or {},
            "conflict": story_state.get("conflict") or 2,
            "nextHint": story_state.get("nextHint") or "",
            "active": bool(story_state.get("active")),
        }
    scripted_combined: List[Any] = []
    try:
        from .. import lifecycle as lifecycle_mod

        gy = int(gs // 31_556_952)
        due = list(await lifecycle_mod.scripted_events_between(session, char.identity_id, gy - 1, gy + 1))
        world_due = list(
            (
                await session.execute(
                    select(models.ScriptedEvent)
                    .where(models.ScriptedEvent.identity_id.is_(None))
                    .where(models.ScriptedEvent.game_year >= gy - 1)
                    .where(models.ScriptedEvent.game_year <= gy + 1)
                )
            )
            .scalars()
            .all()
        )
        scripted_combined = due + world_due
        if scripted_combined:
            extra_meta["scriptedEvents"] = [e.title_zh for e in scripted_combined]
    except Exception:
        scripted_combined = []

    persona_profile: Dict[str, Any] = {}
    try:
        from .. import persona as persona_mod

        persona_obj = await persona_mod.ensure_persona(session, char, identity)
        try:
            from .. import threads as thread_mod

            thread_mod.ensure_threads(persona_obj)
        except Exception:
            pass
        persona_profile = dict(persona_obj.profile or {})
    except Exception:
        persona_profile = {}

    own_items: List[Any] = []
    try:
        from .. import inventory as inventory_mod

        own_items = list(await inventory_mod.list_items(session, char))
    except Exception:
        own_items = []

    season_info: Dict[str, str] = {}
    try:
        from .. import season as season_mod

        season_row = await season_mod.active_or_none(session)
        if season_row is not None:
            season_info = season_mod.label_of(season_row, locale)
    except Exception:
        season_info = {}

    fusion_facts: List[Tuple[str, str, str]] = []
    try:
        fusion_facts = await _fusion_facts(session, char, gs, locale)
    except Exception:
        fusion_facts = []
    # 功业入叙事：把已刻下的荣光回读给模型，让它们出现在这一生的文字里。
    try:
        from .. import honor as _honor_mod
        _honors = await _honor_mod.list_for_char(session, char, limit=8)
        if _honors:
            _recent = "；".join(
                "{}（{}）".format(h.get("title") or "", h.get("text") or "")[:80]
                for h in _honors[-3:]
            )
            fusion_facts.append(("honor.count", str(len(_honors)), "number"))
            fusion_facts.append(("honor.recent", _recent[:300], "state"))
    except Exception:
        pass
    # 人生编年：让下一场仍记得这一生走成了什么样。
    try:
        from ..narrative import life_memory as _life_memory

        _chron = await _life_memory.chronicle(session, char)
        if _chron:
            fusion_facts.append(("life.chronicle", _chron, "memory"))
    except Exception:
        pass

    memory_brief = ""
    try:
        _briefs = [str(m.summary or "").strip() for m in memories[:2] if getattr(m, "summary", "")]
        memory_brief = "；".join(b for b in _briefs if b)[:160]
    except Exception:
        memory_brief = ""

    title_list: List[str] = []
    try:
        _role = str((social or {}).get("role") or "")
        _rank = str((social or {}).get("rank") or "")
        if _role:
            title_list.append(_role)
        if _rank:
            title_list.append(_rank)
        _tier = str(getattr(identity, "tier", "") or "")
        if _tier:
            title_list.append(_tier)
    except Exception:
        title_list = []

    story_beats: List[str] = []
    story_pending: List[str] = []
    story_state: Dict[str, Any] = {}
    try:
        from .. import life_story as _story
        from .. import story_engine as _story_engine
        story_state = await _story_engine.state(session, char, gs)
        story_beats = await _story.recent_beats(session, char, 5)
        story_pending = await _story.pending_threads(session, char, 4)
    except Exception:
        story_beats = []
        story_pending = []
        story_state = {}
    req, fact_pack, request_id = build_scene_request(
        player=player,
        char=char,
        identity=identity,
        volume=volume,
        raw_text=raw_text,
        locale=locale,
        viewport_width=viewport_width,
        game_seconds=gs,
        intent=intent,
        kind=kind,
        memories=memory_hits,
        nearby=nearby_cards,
        continuity=continuity,
        persona=persona_profile,
        items=[str(getattr(i, "name_zh", "") or "") for i in own_items],
        scripted=scripted_combined,
        season=season_info,
        memory_brief=memory_brief,
        titles=title_list,
        extra_facts=fusion_facts,
        story_beats=story_beats,
        story_pending=story_pending,
        story_state=story_state,
    )

    if force_mock:
        from ..narrative.narrator import MockNarrator

        narrator = MockNarrator()
    else:
        narrator = get_narrator()
    started = time.time()
    if on_delta is not None and hasattr(narrator, "generate_stream"):
        result = await narrator.generate_stream(req, on_delta)
    else:
        result = await narrator.generate(req)
    latency_ms = int((time.time() - started) * 1000)

    blocks = [block_to_dict(b) for b in getattr(result, "blocks", ())]
    presence_action = action_result or focus_action
    if presence_action:
        try:
            from .. import action_effects as action_effects_mod

            if not action_effects_mod.model_mentions_action(blocks, presence_action):
                if blocks:
                    # 保留模型正文，只在开头钉住本次动作/对象（并追加过渡），不覆盖原文。
                    blocks = action_effects_mod.ensure_action_presence(blocks, presence_action, locale)
                    extra_meta["actionAppended"] = True
                else:
                    # 模型完全没给正文：才用确定性短场景兜底。
                    blocks = action_effects_mod.fallback_action_blocks(
                        action=presence_action,
                        locale=locale,
                        time_label=clock_labels(gs)["displayEn" if locale == "en" else "display"],
                        place_label=_scene_place_label(char, locale),
                        kind=kind,
                        hint=focus_hint,
                        fact_pack_hash=getattr(fact_pack, "hash", "") or "",
                    )
                    extra_meta["actionFallback"] = True
            else:
                blocks = action_effects_mod.ensure_action_presence(blocks, presence_action, locale)
        except Exception:
            pass
    try:
        from .. import causality as causality_mod

        blocks = causality_mod.ensure_scene_presence(blocks, causal_ctx, locale, turn=int(gs))
    except Exception:
        pass
    if not blocks:  # 极端兜底：narrator 返回空
        blocks = [
            {
                "scene_id": fact_hash_scene_id(fact_pack),
                "chunk_seq": 0,
                "kind": kind,
                "locale": locale,
                "time_label": clock_labels(gs)["display"],
                "place_label": _scene_place_label(char, locale),
                "body": [{"text": "你站在原地。四下无声。", "style": "body"}],
                "actions": [],
                "system": ["NARRATOR_EMPTY_FALLBACK"],
            }
        ]

    blocks = _sanitize_echo_blocks(blocks)
    # 全上下文一致性守卫：在落库/最终下发前做局部修正，不整段替换、不阻塞流。
    try:
        from ..narrative import coherence as coherence_mod

        coherence_report = coherence_mod.review_blocks(
            blocks, req, locale=locale, action_result=action_result
        )
        if coherence_report.get("meta", {}).get("repaired"):
            blocks = coherence_report["blocks"]
        extra_meta["coherence"] = coherence_report.get("meta", {})
    except Exception:
        logger.warning("coherence_guard_failed", exc_info=True)
    scene = await scene_repo.save_scene(
        character=char,
        player_id=player.id,
        kind=kind,
        locale=locale,
        blocks=blocks,
        game_seconds=gs,
        command_text=raw_text,
        client_command_id=client_command_id,
        place_label=_scene_place_label(char, locale),
        viewport_width=viewport_width,
        fact_pack_hash=getattr(fact_pack, "hash", None),
        degraded="D3" if (getattr(result, "fallback_used", False) or extra_meta.get("actionFallback")) else "D0",
    )
    for blk in blocks:
        blk["scene_id"] = scene.id
    scene.blocks = blocks
    if contract is not None:
        contract.scene_id = scene.id  # 回写：保证 DB 与 SSE 下发的 scene_id 一致

    await scene_repo.append_event(
        event_type="command.executed" if kind == "daily" else "encounter.approached",
        payload={
            "requestId": request_id,
            "intent": detect_intent(raw_text),
            "text": raw_text[:200],
            "actionId": action_id,
            "blocks": len(blocks),
            "locale": locale,
        },
        game_seconds=gs,
        scene_id=scene.id,
        character_id=char.id,
    )
    await scene_repo.record_llm_call(
        model=str(getattr(result, "model", "mock")),
        prompt_tokens=int(getattr(result, "prompt_tokens", 0) or 0),
        completion_tokens=int(getattr(result, "completion_tokens", 0) or 0),
        cost_cny=float(getattr(result, "cost_cny", 0.0) or 0.0),
        latency_ms=latency_ms,
        scene_id=scene.id,
        player_id=player.id,
        character_id=char.id,
        tier="B",
        locale=locale,
        purpose="scene_generate",
        mock=settings.use_mock_llm,
    )
    # 这一世的场景摘要入记忆（宿世之忆的原材料）
    first_body = ""
    for blk in blocks:
        body = blk.get("body") or []
        if body:
            first_body = str(body[0].get("text", ""))[:120]
            break
    if first_body:
        await char_repo.add_memory(
            character_id=char.id,
            soul_id=char.soul_id,
            summary=first_body,
            kind="this_life",
            game_seconds=gs,
            clarity=0.95,
        )
    # 人设驱动的三条长期牵挂：只按有意义的行为推进，不按点击次数
    try:
        from .. import threads as thread_mod

        thread_result = await thread_mod.record_action(session, char, raw_text, game_seconds=gs, kind=kind)
        if thread_result.get("gained"):
            extra_meta["threads"] = thread_result["gained"]
        if thread_result.get("milestones"):
            extra_meta["threadMilestones"] = thread_result["milestones"]
    except Exception:
        pass
    await session.flush()

    meta = {
        "sceneId": scene.id,
        "blocks": len(blocks),
        "degraded": scene.degraded,
        "gateTrace": [
            {
                "gate": str(getattr(g.gate, "value", getattr(g, "gate", ""))),
                "passed": bool(getattr(g, "passed", True)),
                "detail": getattr(g, "detail", ""),
            }
            for g in getattr(result, "gate_trace", ()) or ()
        ],
        "model": str(getattr(result, "model", "") or ""),
        "promptTokens": int(getattr(result, "prompt_tokens", 0) or 0),
        "completionTokens": int(getattr(result, "completion_tokens", 0) or 0),
        "costCny": float(getattr(result, "cost_cny", 0.0) or 0.0),
        "effects": list((action_result or {}).get("effects") or []),
        "sceneSeed": (continuity or {}).get("scene_seed") or {},
        "drama": (continuity or {}).get("drama") or {},
        "privateTimeline": timeline_mod.info(char) if timeline_mod.is_private(char) else {},
        "timelineLabel": clock_labels(gs)["display"] if timeline_mod.is_private(char) else "",
        "natural": natural or {},
        "continue": bool(is_continue),
        "worldClock": clock_labels(game_seconds),
        "pendingThreads": story_pending,
        **extra_meta,
    }
    # 给 Three.js 世界舞台一个轻量「舞台指令」；3D 是表现层，权威状态仍在服务端。
    try:
        from .. import openworld_map as _owm, stage_directive
        _node = _owm.get_region(char.location_id)
        if _node is None:
            meta["stage"] = {}
        else:
            _action_id = str((action_result or {}).get("actionId") or (natural or {}).get("matchedActionId") or "")
            meta["stage"] = stage_directive.build_stage(
                char,
                game_seconds,
                action_id=_action_id,
                effects=list((action_result or {}).get("effects") or []),
                present=list((continuity or {}).get("present") or []),
                locale=locale,
                focus_label=str((action_result or {}).get("actionLabel") or (natural or {}).get("actionLabel") or action_id or raw_text or ""),
                event=(await _season_event_title(session, char, game_seconds)) or "",
                seed=getattr(fact_pack, "hash", "") or "",
            )
    except Exception:
        meta["stage"] = {}
    return scene, meta


async def _season_event_title(session: Any, char: Any, game_seconds: int) -> str:
    try:
        from .. import season_events as season_event_mod
        row = await season_event_mod.ensure_event(session, char, game_seconds)
        if row is None:
            return ""
        payload = season_event_mod.payload(row, "zh")
        return str(payload.get("title") or "")
    except Exception:
        return ""


def fact_hash_scene_id(fact_pack: Any) -> str:
    return getattr(fact_pack, "scene_id", "") or repositories.new_id("sc")


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------


class CommandIn(BaseModel):
    text: str = Field(default="看", max_length=500)
    clientCommandId: Optional[str] = Field(default=None, max_length=64)
    actionId: Optional[str] = Field(default=None, max_length=40)
    locale: str = Field(default="zh", pattern="^(zh|en)$")
    viewport_width: int = Field(default=390, ge=240, le=5120)
    device: Optional[str] = None


async def _replay_scene(scene: models.Scene):
    yield sse_event("open", {"streaming": False, "replayed": True, "locale": scene.locale, "kind": scene.kind})
    for blk in _sanitize_echo_blocks(list(scene.blocks or [])):
        yield sse_frame(blk)
    yield sse_event("done", {
        "sceneId": scene.id, "blocks": len(scene.blocks or []), "degraded": scene.degraded,
        "replayed": True, "effects": [], "natural": {}, "continue": False,
    })


def _sanitize_echo_blocks(blocks: Any) -> Any:
    """清掉旧版本插进 Scene.blocks 的机械因果复读，避免它反复出现在正文/回放里。"""
    try:
        from ..causality import strip_mechanical_echo
    except Exception:
        return blocks
    for blk in blocks or []:
        for key in ("body", "dialogue"):
            for item in blk.get(key) or []:
                if isinstance(item, dict) and item.get("text"):
                    item["text"] = strip_mechanical_echo(str(item["text"]))
        if isinstance(blk.get("inner"), str):
            blk["inner"] = strip_mechanical_echo(blk["inner"])
    return blocks


@router.post("/v1/command")
async def issue_command(
    body: CommandIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    player_row = await session.get(models.Player, player_id)
    assert player_row is not None
    from .. import protocol as social_protocol
    from .. import actions as action_mod, activity as activity_mod

    from .. import timeline as timeline_mod

    if timeline_mod.is_private(char):
        try:
            from ..lifeclock import ensure_current_age

            await ensure_current_age(session, char)
        except Exception:
            pass
    gs_for_action = timeline_mod.scene_gs(char, game_seconds_now())
    if body.clientCommandId:
        existing = (
            await session.execute(
                select(models.Scene)
                .where(models.Scene.character_id == char.id)
                .where(models.Scene.client_command_id == body.clientCommandId)
                .limit(1)
            )
        ).scalar_one_or_none()
        if existing is not None:
            return StreamingResponse(_replay_scene(existing), media_type="text/event-stream", headers=SSE_HEADERS)
    action: Optional[Dict[str, Any]] = None
    natural: Optional[Dict[str, Any]] = None
    raw_text = "".join(ch for ch in (body.text or "").strip() if ch >= " " and ch != "\u007f") or "看"
    if body.actionId:
        try:
            action = await action_mod.resolve(session, char, body.actionId, gs_for_action, body.locale)
        except ValueError as exc:
            # 不把“此身此刻做不成”抛成错误：让它变成叙事里的受阻与后果。
            natural = {"matchedActionId": body.actionId, "matchedAlias": body.actionId, "reason": str(exc)}
            action = None
        if action is not None:
            raw_text = action["command"]
    else:
        # 先做精确动作匹配（保留旧客户端），再做自然语言解析。
        try:
            action = await action_mod.resolve(session, char, raw_text, gs_for_action, body.locale)
        except Exception:
            action = None
        if action is None:
            from .. import natural_language

            natural = await natural_language.analyze(session, char, raw_text, body.locale)
            if natural.get("actionId"):
                try:
                    action = await action_mod.resolve(session, char, str(natural["actionId"]), gs_for_action, body.locale)
                except Exception:
                    action = None
    action_result: Optional[Dict[str, Any]] = None
    if action is not None:
        activity_mod.advance(char, action, gs_for_action)
        # 先结算动作的确定性后果（粮、物、关系、地点、名望…），
        # 再把这些事实交给叙事；模型不得写反或写成无关的事。
        try:
            from .. import action_effects as action_effects_mod

            action_result = await action_effects_mod.apply(
                session, char, action, gs_for_action, body.locale,
                target_name=str((natural or {}).get("targetName") or ""),
            )
            try:
                from .. import daily as daily_mod

                await daily_mod.record_action(session, char, str(action.get("id") or ""), gs_for_action)
                from .. import prologue as prologue_mod

                await prologue_mod.record_action(session, char, str(action.get("id") or ""), gs_for_action)
            except Exception:
                pass
        except Exception:
            action_result = {"actionId": action.get("id"), "actionLabel": action.get("label"), "effects": [{"kind": "observe", "label": "此身做了这件事。"}]}
        # 时间与后果已花出去：先落库，避免后续叙事失败时被回滚
        await session.commit()
    if action_result is None:
        # 没有命中动作盘的文字也必须有后果：继续、受阻、自由行止各留下事件与效果。
        from .. import action_effects as action_effects_mod

        lower = raw_text.strip().lower()
        if lower in ("继续", "continue", "接着", "然后呢"):
            action_result = await action_effects_mod.record_continue(session, char, raw_text, gs_for_action)
        elif (natural or {}).get("matchedActionId"):
            action_result = await action_effects_mod.record_free(
                session, char, raw_text, gs_for_action,
                kind="blocked", label=str((natural or {}).get("reason") or "此身此刻做不成这件事。"), action_label="未成之事",
            )
        else:
            action_result = await action_effects_mod.record_free(session, char, raw_text, gs_for_action)
        await session.commit()
    social = await social_protocol.social_state(session, char)
    blocked = social_protocol.validate_action(social, raw_text)
    if blocked:
        # 礼法/年龄不允许的动作也放进叙事：写“被拦住”，而不是弹 HTTP 错误。
        from .. import action_effects as action_effects_mod

        natural = {**(natural or {}), "matchedActionId": str((natural or {}).get("matchedActionId") or "blocked"), "reason": blocked}
        action_result = await action_effects_mod.record_free(
            session, char, raw_text, gs_for_action, kind="blocked", label=blocked, action_label="未成之事"
        )
        await session.commit()

    async def _generate_with_retries(delta_cb: Any = None) -> Tuple[models.Scene, Dict[str, Any]]:
        last_exc: Optional[BaseException] = None
        # 1) 正常生成 + 重试；2) 最后一次强制 mock；3) 兜底场景（见事件流）。
        for attempt in range(3):
            try:
                return await generate_and_persist(
                    session=session,
                    player=player_row,
                    char=char,
                    raw_text=raw_text,
                    locale=body.locale,
                    viewport_width=body.viewport_width,
                    kind="daily",
                    on_delta=delta_cb if attempt == 0 else None,
                    action_id=body.actionId,
                    action_result=action_result,
                    natural=natural,
                    client_command_id=body.clientCommandId,
                    game_seconds=gs_for_action,
                )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                last_exc = exc
                logger.exception("scene_generation_attempt_failed attempt=%d type=%s", attempt + 1, type(exc).__name__)
                try:
                    await session.rollback()
                    await session.refresh(char)
                    await session.refresh(player_row)
                except Exception:
                    pass
                if attempt < 2:
                    await asyncio.sleep(0.6 * (attempt + 1))
        # 最后一次：完全不调用 LLM，使用按动作/局面生成的 mock，保证有场景可看。
        try:
            return await generate_and_persist(
                session=session,
                player=player_row,
                char=char,
                raw_text=raw_text,
                locale=body.locale,
                viewport_width=body.viewport_width,
                kind="daily",
                on_delta=None,
                action_id=body.actionId,
                action_result=action_result,
                natural=natural,
                client_command_id=body.clientCommandId,
                game_seconds=gs_for_action,
                force_mock=True,
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("scene_generation_mock_failed type=%s", type(exc).__name__)
            raise exc

    async def event_stream():
        # 先发 open（不等待模型），随后边生成边把增量 delta 推给前端；
        # 完整文本仍要过六闸，最终 message 块会替换掉草稿。
        yield sse_event(
            "open",
            {"streaming": True, "locale": body.locale, "kind": "daily"},
        )
        queue: "asyncio.Queue[str]" = asyncio.Queue()

        async def on_delta(text: str) -> None:
            # 英文场景不把中文草稿推给玩家（避免英文界面闪出中文段落）
            if body.locale == "en" and any("\u4e00" <= ch <= "\u9fff" for ch in text):
                return
            await queue.put(text)

        fallback_location_id = char.location_id
        # 实时流式：先把模型增量推给前端作为 provisional 草稿，定稿 blocks 到达后替换。
        # 草稿可能被一致性/闸门修补，因此前端必须把 provisional 与最终正文分层显示，
        # 不把草稿写进历史，也不因草稿触发后续动作。
        task = asyncio.create_task(_generate_with_retries(on_delta))
        pending = ""
        try:
            while True:
                try:
                    chunk = await asyncio.wait_for(queue.get(), timeout=0.08)
                except asyncio.TimeoutError:
                    if task.done():
                        break
                    continue
                pending += chunk
                if len(pending) >= 28:
                    yield sse_event("delta", {"text": pending})
                    pending = ""
            if pending:
                yield sse_event("delta", {"text": pending})
            scene, meta = await task
            meta["activity"] = activity_mod.state(char, gs_for_action, body.locale)
            if action is not None:
                meta["actionId"] = action.get("id")
                meta["actionLabel"] = action.get("label")
                meta["timeCost"] = action.get("timeCost")
                meta["effects"] = list((action_result or {}).get("effects") or [])
                meta["natural"] = natural or {}
            await session.commit()
        except Exception as exc:  # 已开始流式响应，不能再改 HTTP 状态
            task.cancel()
            # 用户永远不该看到“叙事生成失败”；最后兜底一张可读场景。
            logger.exception("scene_generation_all_failed type=%s", type(exc).__name__)
            try:
                from .. import locations as _loc

                place = _scene_place_label(char, body.locale, gs_for_action)
                fallback = {
                    "kind": "daily",
                    "locale": body.locale,
                    "chunk_seq": 0,
                    "time_label": clock_labels(gs_for_action)["display"],
                    "place_label": place,
                    "body": [{
                        "text": (
                            "你停在原地，把刚才的事在心里过了一遍。四下仍有声音，只是这一瞬，你先没有动。"
                            if body.locale == "zh" else
                            "You stand still and let the moment settle. The world is still making its small sounds; for now, you do not move."
                        ),
                        "style": "body",
                    }],
                    "actions": [],
                    "system": ["EMERGENCY_SCENE_FALLBACK"],
                }
                await session.commit()
                yield sse_frame(fallback)
                yield sse_event("done", {
                    "sceneId": None, "blocks": 1, "degraded": "D4",
                    "model": "safe-fallback", "effects": list((action_result or {}).get("effects") or []),
                    "natural": natural or {}, "emergency": True,
                })
            except Exception:
                logger.exception("emergency_scene_emit_failed")
                fallback = {
                    "kind": "daily", "locale": body.locale, "chunk_seq": 0,
                    "body": [{"text": "你站了一会儿。", "style": "body"}],
                    "actions": [], "system": ["EMERGENCY_SCENE_FALLBACK"],
                }
                yield sse_frame(fallback)
                yield sse_event("done", {"sceneId": None, "blocks": 1, "degraded": "D4", "model": "safe-fallback", "emergency": True})
            return

        for blk in list(scene.blocks or []):
            yield sse_frame(blk)
        yield sse_event("done", meta)

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers=SSE_HEADERS)


__all__ = [
    "MockNarrator",
    "block_to_dict",
    "build_scene_request",
    "detect_intent",
    "generate_and_persist",
    "get_narrator",
    "router",
    "SSE_HEADERS",
]
