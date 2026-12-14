"""世俗礼法协议（P1.37）：年龄/身份/地位/角色/性别决定「能做什么、怎么应对」。

不是简单的 UI 开关：API 与叙事提示共用同一份判定。
- 0–2 岁：尚在襁褓，不能言语/独行/入市/见外客；
- 3–6 岁：能说话，但不可独自出户、入市、与外人搭话；
- 7–14 岁：可随家人入市，但仍不可独自远行、与陌生成人搭话、议婚；
- 15 岁以后：成人礼数；婚配仍须媒妁，不可自行「提亲」。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models

INFANT_END = 3.0
CHILD_END = 7.0
STUDENT_END = 15.0
ELDER_START = 50.0


def age_stage(age: float) -> str:
    a = float(age or 0.0)
    if a < INFANT_END:
        return "infant"
    if a < CHILD_END:
        return "child"
    if a < STUDENT_END:
        return "student"
    if a < ELDER_START:
        return "adult"
    return "elder"


def stage_label(stage: str, locale: str = "zh") -> str:
    if locale == "en":
        return {"infant": "infant", "child": "child", "student": "youth", "adult": "adult", "elder": "elder"}.get(stage, stage)
    return {"infant": "襁褓", "child": "幼童", "student": "少年", "adult": "成人", "elder": "长者"}.get(stage, stage)


def _rank(zong: Optional[models.Zong], household: Optional[models.Household], identity: Optional[models.Identity]) -> str:
    register = (getattr(household, "register_kind", "") or "").lower()
    if register in ("servant", "bond", "slave", "臣妾"):
        return "servant"
    rank = (getattr(zong, "zong_rank", "") or "").lower() if zong is not None else ""
    if rank in ("king", "state", "minister", "daifu"):
        return "noble"
    return "commoner"


def _role(char: models.Character, household: Optional[models.Household], parent_edge: bool) -> str:
    if household is not None and household.head_character_id == char.id:
        return "head"
    if char.spouse_character_id:
        return "spouse"
    if parent_edge:
        return "child"
    return "member"


def _occupation(rank: str, char: models.Character) -> str:
    attrs = dict(char.attributes or {})
    if attrs.get("occupation"):
        return str(attrs["occupation"])
    occ = str((attrs.get("society") or {}).get("occupation") or "")
    labels = {"shi": "士", "nong": "农", "gong": "工", "shang": "商", "yi": "医", "li": "吏", "jun": "军", "wu": "巫", "yi_servant": "役"}
    if occ:
        return labels.get(occ, occ)
    return "未载"


async def social_state(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    identity = await session.get(models.Identity, char.identity_id)
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    parent_edge = False
    if identity is not None:
        parent_edge = (
            await session.execute(
                select(models.LineageEdge.id).where(models.LineageEdge.child_identity_id == identity.id).limit(1)
            )
        ).scalar_one_or_none() is not None
    age = float(char.age_gy or 0.0)
    stage = age_stage(age)
    rank = _rank(zong, household, identity)
    role = _role(char, household, parent_edge)
    occupation = _occupation(rank, char)
    can_speak = age >= INFANT_END
    can_walk_alone = age >= CHILD_END
    # 7–14 岁可随长辈出入，但不能独自买卖；独立入市从成年起。
    can_market = age >= 15.0
    can_travel = age >= STUDENT_END
    can_meet_strangers = age >= STUDENT_END
    # 7–14 岁可随长辈出入，可同里/同族/邻人作有限来往；陌生人社交仍从成年起。
    can_meet_neighbors = age >= CHILD_END
    can_socialize = can_meet_strangers or can_meet_neighbors
    can_marry = age >= 15.0 and not char.spouse_character_id
    caps = {
        "canSpeak": can_speak,
        "canWalkAlone": can_walk_alone,
        "canMarket": can_market,
        "canTravel": can_travel,
        "canMeetStrangers": can_meet_strangers,
        "canMeetNeighbors": can_meet_neighbors,
        "canSocialize": can_socialize,
        "canMarry": can_marry,
        "canRequestMatchmaker": can_marry,
        "canDirectPropose": False,
        "canUseBag": age >= 3.0,
        "canManageHousehold": age >= 18.0,
    }
    # 不同身份/角色的礼数标签；前端只展示可执行项
    greeting = {
        "noble": "见礼",
        "commoner": "搭话",
        "servant": "垂手候命",
    }.get(rank, "搭话")
    if stage in ("infant", "child"):
        greeting = "唤一声"
    reasons = {}
    if not can_speak:
        reasons["social"] = "尚在襁褓，不能言语、不能独自出门。"
    elif not can_walk_alone:
        reasons["social"] = "年幼，须有长辈在侧，不能独自出户、入市或与外人搭话。"
    elif not can_meet_strangers:
        reasons["strangers"] = "尚未成人，不可独自与陌生外客搭话。"
        reasons["neighbors"] = "可同里、同族、邻人作有限来往；出门仍须长辈在侧。"
    if not can_market:
        reasons["market"] = "年幼，不能独自入市买卖。"
    if not can_travel:
        reasons["travel"] = "年幼，不能独自远行；须随长辈。"
    if not can_marry:
        reasons["marriage"] = "年幼，尚未到议婚年龄；婚配须由长辈与媒妁主持。"
    return {
        "age": round(age, 2),
        "stage": stage,
        "ageGy": round(float(age or 0.0), 2),
        "stageLabel": stage_label(stage),
        "rank": rank,
        "rankLabel": {"noble": "贵族", "commoner": "庶人", "servant": "臣役"}.get(rank, rank),
        "identityTier": getattr(identity, "tier", "") if identity is not None else "",
        "identityTierLabel": {
            "crowned": "史册有名者", "materialized": "显影者", "presumed": "推定身份",
            "inferred": "推定身份", "cohort": "编户齐民",
        }.get(getattr(identity, "tier", "") if identity is not None else "", "编户齐民"),
        "role": role,
        "roleLabel": {"head": "户主", "spouse": "配偶", "child": "子女", "member": "家人"}.get(role, role),
        "occupation": occupation,
        "gender": char.gender,
        "locationId": char.location_id,
        "capabilities": caps,
        "greeting": greeting,
        "tabVisibility": {
            "market": can_market,
            "social": can_socialize,
            "travel": can_travel,
            "bag": age >= 3.0,
        },
        "reasons": reasons,
        "matchmakerRequired": True,
    }


# 文本层硬拦截：不依赖模型自律，也不依赖前端按钮
import re as _re

_SOCIAL_WORDS = _re.compile(r"提亲|求婚|求娶|求嫁|私奔|幽会|约会|搭讪|搭话|结交")
_MARRIAGE_WORDS = _re.compile(r"提亲|求婚|求娶|求嫁|议婚|说媒|娶妻|嫁人|成亲|私奔")
_TRAVEL_WORDS = _re.compile(r"出门|出户|远行|前往|去往|动身|上路|启程|赶路|入市|去市集|去集市")
_INFANT_ALLOWED = _re.compile(
    r"^(看|听|睡|哭|吃|望|瞧|等|醒|翻身|伸手|咂嘴|睁眼|闭眼|"
    r"look|listen|sleep|cry|eat|wait|wake|stir|reach|open my eyes|close my eyes|"
    r"继续|接着|然后呢|continue)$",
    _re.IGNORECASE,
)


def validate_action(social: Dict[str, Any], text: str) -> Optional[str]:
    """返回拒绝原因；None 表示可以交给叙事引擎。"""
    caps = social.get("capabilities") or {}
    stage = social.get("stage", "")
    t = (text or "").strip()
    if not t:
        return None
    if not caps.get("canSpeak") and not _INFANT_ALLOWED.match(t):
        return social.get("reasons", {}).get("social", "尚在襁褓，不能言语。")
    if _MARRIAGE_WORDS.search(t):
        if not caps.get("canMarry"):
            return social.get("reasons", {}).get("marriage", "年幼，尚不能议婚。")
        # 即使成年，也不允许主角自行提亲；须走请媒流程
        return "婚配须由长辈请媒说合；请勿自行提亲。"
    if _SOCIAL_WORDS.search(t) and not caps.get("canMeetStrangers"):
        return social.get("reasons", {}).get("social", "年幼，不可与外人搭话。")
    if _TRAVEL_WORDS.search(t) and not caps.get("canTravel"):
        return social.get("reasons", {}).get("travel", "年幼，不能独自远行。")
    return None
