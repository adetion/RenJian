"""人设驱动的三条长期牵挂（P1.41）。

三条线不是三套抽奖，而是三种**有限、透明、可停下**的人生牵挂：
1. desire：未竟之愿——由 persona.desire 生成；
2. bond：人间羁绊——由 persona.value 与关系生成；
3. renown：身后之名——由 persona.fear/desire 与公开行为生成。

设计约束（合规）：
- 无随机掉落、无宝箱、无付费加速、无每日签到惩罚；
- 里程碑有限（5 阶），到达即圆满，不制造无限 grind；
- 进度由有意义的行为推动，不按在线时长/点击次数计；
- 玩家可随时停下；不制造错失恐惧。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from . import models, persona as persona_mod
from .repositories import new_id

THREAD_KEYS = ("desire", "bond", "renown")
MAX_STAGE = 5
STAGE_NAMES_ZH = ["起念", "初行", "有人知", "成事", "留痕", "圆满"]
STAGE_NAMES_EN = ["a thought", "a first step", "someone noticed", "it is done", "a mark remains", "fulfilled"]

KEYWORDS = {
    "desire": ("田", "学", "读", "医", "工", "粮", "练", "种", "织", "手艺", "愿", "想", "读书", "学艺"),
    "bond": ("母", "父", "家", "亲", "友", "妻", "夫", "子", "女", "媒", "婚", "赠", "信", "拜", "搭话", "见礼", "族", "抱", "扶"),
    "renown": ("乡", "里", "族", "榜", "义", "名", "公", "盟", "会", "官", "史", "乡评", "族议", "族会"),
}


def _profile(persona: models.Persona) -> Dict[str, Any]:
    return dict(persona.profile or {})


def _state(profile: Dict[str, Any]) -> Dict[str, Any]:
    return dict(profile.get("threads") or {})


def _primary(profile: Dict[str, Any]) -> str:
    """按人设决定“本命线”，不是随机。"""
    value = str(profile.get("value_zh") or "")
    desire = str(profile.get("desire_zh") or "")
    traits = profile.get("traits") or {}
    if value in ("好名", "重义") or desire in ("想被人记得", "想弄清一件旧事"):
        return "renown"
    if value in ("恋家", "重义") or desire in ("想让家人吃饱", "想护住一个人"):
        return "bond"
    if value in ("惜财",) or float(traits.get("忍", 0) or 0) >= 62:
        return "desire"
    return "desire"


def _title(key: str, profile: Dict[str, Any], en: bool) -> str:
    if key == "desire":
        return "The Unfinished Wish" if en else "未竟之愿"
    if key == "bond":
        return "Bonds of the Human World" if en else "人间羁绊"
    return "A Name After You" if en else "身后之名"


def _desc(key: str, profile: Dict[str, Any], en: bool) -> str:
    if key == "desire":
        want = profile.get("desire_en" if en else "desire_zh") or ("to live well" if en else "好好活下去")
        return ("What I want is not merely to survive: %s." % want) if en else ("我想做的，不只是活着：%s。" % want)
    if key == "bond":
        value = profile.get("value_en" if en else "value_zh") or ("family" if en else "家人")
        return ("The people I owe, protect and keep: %s." % value) if en else ("我与谁相欠、相护、相守：%s。" % value)
    fear = profile.get("fear_en" if en else "fear_zh") or ("being forgotten" if en else "被遗忘")
    return ("Will what I did be remembered? %s." % fear) if en else ("我做过的事，会不会被记住？%s。" % fear)


def _next_stage(progress: int) -> int:
    return min(MAX_STAGE, max(1, int(progress) + 1))


def ensure_threads(persona: models.Persona) -> Dict[str, Any]:
    profile = _profile(persona)
    state = _state(profile)
    changed = False
    for key in THREAD_KEYS:
        if key not in state:
            state[key] = {"progress": 0, "stage": 0, "lastText": "", "lastAt": 0}
            changed = True
    if changed:
        profile["threads"] = state
        persona.profile = profile
    return state


def view(char: models.Character, persona: models.Persona, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    profile = _profile(persona)
    state = dict(profile.get("threads") or {})
    primary = _primary(profile)
    out: List[Dict[str, Any]] = []
    for key in THREAD_KEYS:
        item = dict(state.get(key) or {})
        progress = max(0, min(MAX_STAGE, int(item.get("progress") or 0)))
        stage = max(0, min(MAX_STAGE, int(item.get("stage") or 0)))
        out.append(
            {
                "key": key,
                "title": _title(key, profile, en),
                "description": _desc(key, profile, en),
                "progress": progress,
                "max": MAX_STAGE,
                "stageLabel": (STAGE_NAMES_EN if en else STAGE_NAMES_ZH)[min(stage, MAX_STAGE)],
                "nextLabel": (STAGE_NAMES_EN if en else STAGE_NAMES_ZH)[_next_stage(progress)],
                "primary": key == primary,
                "fulfilled": progress >= MAX_STAGE,
            }
        )
    return {
        "primary": primary,
        "threads": out,
        "note": (
            "Finite, transparent, and stoppable: no loot, no streaks, no paid progress."
            if en else "有限、透明、可停下：无随机掉落、无签到惩罚、无付费推进。"
        ),
    }


async def record_action(
    session: AsyncSession,
    char: models.Character,
    text: str,
    *,
    game_seconds: int,
    kind: str = "daily",
) -> Dict[str, Any]:
    """把一次有意义的行为记入三条线；每次每条线最多 +1，绝不按点击次数计。"""
    identity = await session.get(models.Identity, char.identity_id)
    persona = await persona_mod.ensure_persona(session, char, identity)
    profile = _profile(persona)
    state = ensure_threads(persona)
    t = str(text or "")
    gained: Dict[str, int] = {}
    milestone_events: List[Dict[str, Any]] = []
    for key in THREAD_KEYS:
        if key not in state:
            continue
        words = KEYWORDS.get(key, ())
        if not any(w and w in t for w in words):
            continue
        if float(char.age_gy or 0.0) < 7 and key == "renown":
            continue
        item = dict(state[key])
        old = int(item.get("progress") or 0)
        if old >= MAX_STAGE:
            continue
        new = old + 1
        item.update(
            {
                "progress": new,
                "stage": new,
                "lastText": t[:60],
                "lastAt": int(game_seconds),
            }
        )
        state[key] = item
        gained[key] = 1
        if new in (1, 2, 3, 4, 5):
            milestone_events.append({"key": key, "stage": new})
    profile["threads"] = state
    persona.profile = profile
    for m in milestone_events:
        title = _title(m["key"], profile, False)
        session.add(
            models.Memory(
                id=new_id("me"),
                character_id=char.id,
                soul_id=char.soul_id,
                kind="this_life",
                summary="心之所向·%s：%s" % (title, STAGE_NAMES_ZH[m["stage"]]),
                clarity=1.0,
                game_seconds=int(game_seconds),
            )
        )
        session.add(
            models.Event(
                id=new_id("ev"),
                character_id=char.id,
                type="thread.milestone",
                payload={"thread": m["key"], "stage": m["stage"], "title": title},
                game_seconds=int(game_seconds),
            )
        )
        try:
            from . import honor as honor_mod

            await honor_mod.inscribe(
                session, char, code="thread.milestone", title="心之所向·" + title,
                text="{}：{}".format(title, STAGE_NAMES_ZH[m["stage"]]),
                source_kind="thread", source_id="{}:{}".format(m["key"], m["stage"]),
                game_seconds=int(game_seconds),
            )
        except Exception:
            pass
    return {"gained": gained, "milestones": milestone_events, "view": view(char, persona, "zh")}


async def record_thread(
    session: AsyncSession,
    char: models.Character,
    key: str,
    *,
    game_seconds: int,
    points: int = 1,
) -> None:
    """家族/婚配等非场景入口的轻量记账。"""
    if key not in THREAD_KEYS:
        return
    identity = await session.get(models.Identity, char.identity_id)
    persona = await persona_mod.ensure_persona(session, char, identity)
    profile = _profile(persona)
    state = ensure_threads(persona)
    item = dict(state.get(key) or {})
    old = int(item.get("progress") or 0)
    if old >= MAX_STAGE:
        return
    new = min(MAX_STAGE, old + max(1, int(points)))
    item.update({"progress": new, "stage": new, "lastText": "", "lastAt": int(game_seconds)})
    state[key] = item
    profile["threads"] = state
    persona.profile = profile
