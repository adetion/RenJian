"""P3.1 独立人格：确定性生成 + 全局指纹唯一。

目标：30k 在线时，每个角色（含 NPC）都有且只有一个不可重复的人格档案；
人格由角色/身份/时代/灵魂信息确定性派生，存库后稳定不变。
"""

from __future__ import annotations

import hashlib
import json
from typing import Dict, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id

SPEECH = [
    ("寡言", "sparse of speech"),
    ("话慢，句短", "slow, short sentences"),
    ("爱用譬喻", "speaks in analogies"),
    ("声音低，常带笑", "low voice, often amused"),
    ("说话直，不绕弯", "blunt, never roundabout"),
    ("好问细节", "asks after details"),
    ("常引旧事", "cites old matters"),
    ("沉默时多，开口时重", "silent often, weighty when speaking"),
]
VALUES = [
    ("重义", "loyalty"),
    ("惜财", "thrift"),
    ("恋家", "family"),
    ("好名", "reputation"),
    ("怕事", "caution"),
    ("敬鬼神", "reverence"),
    ("重然诺", "keeping promises"),
]
HABITS = [
    ("早起扫院", "sweeps the yard at dawn"),
    ("夜坐听雨", "sits up listening to rain"),
    ("摩挲旧物", "rubs old keepsakes"),
    ("饭后走一圈", "walks after meals"),
    ("爱修补器物", "mends things"),
    ("把话记在简上", "notes words on slips"),
]
FEARS = [
    ("怕欠人情", "owing others"),
    ("怕背井离乡", "leaving home"),
    ("怕族人争产", "kin quarrelling over property"),
    ("怕兵灾", "war"),
    ("怕被遗忘", "being forgotten"),
]
DESIRES = [
    ("想让家人吃饱", "feed the family"),
    ("想有一块自己的田", "own a field"),
    ("想被人记得", "be remembered"),
    ("想弄清一件旧事", "settle an old matter"),
    ("想护住一个人", "protect someone"),
]
TABOOS = [
    ("不食牛肉", "will not eat beef"),
    ("不饮生水", "will not drink raw water"),
    ("不与同姓争讼", "will not sue kin"),
    ("不说亡者名讳", "will not name the dead"),
]


def _pick(pool, idx: int):
    return pool[idx % len(pool)]


def build_profile(char: models.Character, identity: Optional[models.Identity], salt: int = 0) -> Tuple[Dict, int, str]:
    material = "|".join(
        [
            char.id,
            char.identity_id,
            str(char.soul_id or ""),
            str(char.incarnation_index),
            str(salt),
        ]
    )
    digest = hashlib.sha256(material.encode("utf-8")).digest()
    seed = int.from_bytes(digest[:8], "big") & 0x7FFFFFFFFFFFFFFF
    idxs = [int.from_bytes(digest[i : i + 2], "big") for i in range(8, 24, 2)]
    profile = {
        "traits": {
            "刚": idxs[0] % 101,
            "柔": idxs[1] % 101,
            "敏": idxs[2] % 101,
            "讷": idxs[3] % 101,
            "忍": idxs[4] % 101,
        },
        "speech_zh": _pick(SPEECH, idxs[5])[0],
        "speech_en": _pick(SPEECH, idxs[5])[1],
        "value_zh": _pick(VALUES, idxs[0])[0],
        "value_en": _pick(VALUES, idxs[0])[1],
        "habit_zh": _pick(HABITS, idxs[1])[0],
        "habit_en": _pick(HABITS, idxs[1])[1],
        "fear_zh": _pick(FEARS, idxs[2])[0],
        "fear_en": _pick(FEARS, idxs[2])[1],
        "desire_zh": _pick(DESIRES, idxs[3])[0],
        "desire_en": _pick(DESIRES, idxs[3])[1],
        "taboo_zh": _pick(TABOOS, idxs[4])[0],
    }
    canonical = json.dumps(profile, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    # 指纹只由人格档案本身决定：不同角色若生成完全相同的人格会被唯一约束拦下并换 salt
    fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return profile, seed, fingerprint


async def ensure_persona(
    session: AsyncSession, char: models.Character, identity: Optional[models.Identity] = None
) -> models.Persona:
    """幂等：确保角色有人格；唯一约束兜底并处理并发/碰撞。"""
    existing = (
        await session.execute(
            select(models.Persona).where(models.Persona.character_id == char.id)
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    for salt in range(8):
        profile, seed, fingerprint = build_profile(char, identity, salt)
        persona = models.Persona(
            id=new_id("pe"),
            character_id=char.id,
            fingerprint=fingerprint,
            seed=seed,
            profile=profile,
            era_tag=identity.era_tag if identity is not None else "pre_qin",
        )
        try:
            async with session.begin_nested():
                session.add(persona)
                await session.flush()
            return persona
        except IntegrityError:
            # 并发创建/指纹碰撞：若角色人格已被别人建好则直接取回，否则换 salt 重试
            found = (
                await session.execute(
                    select(models.Persona).where(models.Persona.character_id == char.id)
                )
            ).scalar_one_or_none()
            if found is not None:
                return found
            continue
    raise RuntimeError("PERSONA_INSERT_CONFLICT")


def summarize(profile: Dict, locale: str = "zh") -> str:
    if locale == "en":
        traits = profile.get("traits") or {}
        return "speech: {s}; values: {v}; habit: {h}; fear: {f}; desire: {d}".format(
            s=profile.get("speech_en", ""),
            v=profile.get("value_en", ""),
            h=profile.get("habit_en", ""),
            f=profile.get("fear_en", ""),
            d=profile.get("desire_en", ""),
        ) + "; traits " + ", ".join("{}={}".format(k, v) for k, v in traits.items())
    traits = profile.get("traits") or {}
    return "性情：{s}；所重：{v}；习惯：{h}；所惧：{f}；所愿：{d}；五行偏性：{t}".format(
        s=profile.get("speech_zh", ""),
        v=profile.get("value_zh", ""),
        h=profile.get("habit_zh", ""),
        f=profile.get("fear_zh", ""),
        d=profile.get("desire_zh", ""),
        t=", ".join("{}={}".format(k, v) for k, v in traits.items()),
    )


# ---------------------------------------------------------------------------
# 当前人设 / 自省 / 人设漂移（P1.40）
# ---------------------------------------------------------------------------

TRAIT_LABELS = {
    "刚": ("刚", "firm"), "柔": ("柔", "gentle"),
    "敏": ("敏", "quick"), "讷": ("讷", "reserved"), "忍": ("忍", "enduring"),
}
AGE_STAGE_LABELS = {
    "infant": ("襁褓", "infant"),
    "child": ("幼童", "child"),
    "student": ("少年", "youth"),
    "adult": ("成人", "adult"),
    "elder": ("长者", "elder"),
}


def age_stage(age: float) -> str:
    a = float(age or 0.0)
    if a < 3:
        return "infant"
    if a < 7:
        return "child"
    if a < 15:
        return "student"
    if a < 55:
        return "adult"
    return "elder"


def current_view(char: models.Character, persona: models.Persona, locale: str = "zh") -> Dict:
    """当前可见的人设：年龄阶段决定哪些人格侧面已经“显”出来。"""
    en = locale == "en"
    profile = dict(persona.profile or {})
    age = float(char.age_gy or 0.0)
    stage = age_stage(age)
    stage_label = AGE_STAGE_LABELS[stage][1 if en else 0]
    growth = list(profile.get("growth") or [])[-8:]
    traits = {
        k: int(v) for k, v in (profile.get("traits") or {}).items()
        if k in TRAIT_LABELS
    }
    masked = stage in ("infant", "child")
    view = {
        "age": round(age, 2),
        "stage": stage,
        "stageLabel": stage_label,
        "masked": masked,
        "traits": traits,
        "traitLabels": {
            k: (TRAIT_LABELS[k][1] if en else TRAIT_LABELS[k][0]) for k in traits
        },
        "speech": None if masked else profile.get("speech_en" if en else "speech_zh"),
        "value": None if masked else profile.get("value_en" if en else "value_zh"),
        "habit": None if masked else profile.get("habit_en" if en else "habit_zh"),
        "fear": None if masked else profile.get("fear_en" if en else "fear_zh"),
        "desire": None if masked else profile.get("desire_en" if en else "desire_zh"),
        "taboo": profile.get("taboo_en" if en else "taboo_zh") if not masked else None,
        "growth": [
            {
                "text": g.get("text", ""),
                "changes": g.get("changes") or {},
                "gameSeconds": g.get("gameSeconds", 0),
            }
            for g in growth
        ],
        "canReflect": stage not in ("infant", "child"),
        "summary": summarize(profile, "en" if en else "zh"),
        "fingerprint": persona.fingerprint,
    }
    if masked:
        view["note"] = (
            "Not yet able to speak of itself; only innate temperament is visible."
            if en else "尚不能自省；只见天性，声口、习惯与所愿尚未显。"
        )
    return view


def _drift_for_text(text: str, profile: Dict) -> Dict[str, int]:
    """感悟 → 小幅度性情漂移；不是数值游戏，每次最多动一两项。"""
    t = text or ""
    changes: Dict[str, int] = {}
    rules = [
        (("家", "亲", "母", "父", "护", "守", "孩子"), {"柔": 1, "忍": 1}),
        (("义", "诺", "信", "担当", "助", "救"), {"刚": 1, "忍": 1}),
        (("怕", "退", "让", "忍", "等", "熬"), {"忍": 1, "刚": -1}),
        (("学", "问", "读", "明白", "想通", "知"), {"敏": 1, "讷": -1}),
        (("静", "坐", "听", "看", "雨"), {"讷": 1, "敏": -1}),
        (("家", "田", "粮", "吃饱", "活"), {"忍": 1}),
    ]
    for words, delta in rules:
        if any(w in t for w in words):
            for k, v in delta.items():
                changes[k] = changes.get(k, 0) + v
    # 玩家自己的话如果没有关键词，也给一个很小的“自我确认”，避免完全无变化
    if not changes:
        changes["忍"] = 1
    out = {}
    for k, v in changes.items():
        if k not in ("刚", "柔", "敏", "讷", "忍"):
            continue
        out[k] = 1 if v > 0 else -1
    return out


async def reflect(
    session: AsyncSession,
    char: models.Character,
    persona: models.Persona,
    text: str,
    game_seconds: int,
    locale: str = "zh",
) -> Dict:
    """记下一次自省，并让人设发生一点可追溯的变化。"""
    en = locale == "en"
    clean = " ".join((text or "").split())[:120]
    if not clean:
        # 没写具体的话：由最近一场经历替玩家起一个「自省」的引子，而不是空泛模板
        last = (
            await session.execute(
                select(models.Scene)
                .where(models.Scene.character_id == char.id)
                .order_by(models.Scene.game_seconds.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        command = (getattr(last, "command_text", "") or "").strip()
        place = (getattr(last, "place_label", "") or "").strip()
        profile_for_text = dict(persona.profile or {})
        desire = profile_for_text.get("desire_en" if en else "desire_zh") or ""
        if en:
            clean = (
                "In %s, I did `%s`. Looking back, I begin to see what I truly want: %s."
                % (place or "this place", command or "sit still", desire or "to live well")
            )
        else:
            clean = "在%s，我%s。回头想，我好像更清楚自己%s。" % (
                place or "此间", ("做了「%s」" % command) if command else "坐了很久", desire or "想好好活下去"
            )
    profile = dict(persona.profile or {})
    traits = dict(profile.get("traits") or {})
    changes = _drift_for_text(clean, profile)
    applied = {}
    for k, delta in changes.items():
        old = int(traits.get(k, 50))
        new = max(0, min(100, old + delta))
        if new != old:
            traits[k] = new
            applied[k] = new - old
    profile["traits"] = traits
    growth = list(profile.get("growth") or [])
    entry = {
        "text": clean,
        "changes": applied,
        "gameSeconds": int(game_seconds),
        "place": char.location_id,
    }
    growth.append(entry)
    profile["growth"] = growth[-20:]
    profile["last_insight"] = clean
    persona.profile = profile  # 整体赋值，确保 JSON 变更被 SQLAlchemy 捕获
    session.add(
        models.Memory(
            id=new_id("me"),
            character_id=char.id,
            soul_id=char.soul_id,
            kind="this_life",
            summary=("省身：" if not en else "Self-reflection: ") + clean,
            clarity=1.0,
            game_seconds=int(game_seconds),
        )
    )
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="persona.insight",
            payload={"text": clean, "changes": applied},
            game_seconds=int(game_seconds),
        )
    )
    return {"insight": clean, "changes": applied, "growth": growth[-8:]}
