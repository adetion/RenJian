"""真实玩家之间的人际互动：寒暄、请教、称赞、调侃、争执、道歉、相助、倾诉、约定……

只允许真实玩家角色；NPC 不进入这里（NPC 走家族/邂逅叙事）。
每个动作都有关系后果，但不会强制对方“产生”情绪——对方会在自己的往来里看到。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, persona as persona_mod

INTERACTIONS: List[Dict[str, Any]] = [
    {"id": "greet", "label_zh": "寒暄", "label_en": "Greet", "group": "礼", "strength": 0.03, "trust": 0.01},
    {"id": "talk", "label_zh": "攀谈", "label_en": "Talk", "group": "谈", "strength": 0.05, "trust": 0.01},
    {"id": "ask", "label_zh": "请教", "label_en": "Ask advice", "group": "谈", "strength": 0.02, "trust": 0.04, "obligation": 0.02},
    {"id": "praise", "label_zh": "称赞", "label_en": "Praise", "group": "情", "strength": 0.03, "trust": 0.05},
    {"id": "tease", "label_zh": "调侃", "label_en": "Tease", "group": "情", "strength": 0.06, "trust": 0.01, "enmity": 0.02},
    {"id": "comfort", "label_zh": "劝慰", "label_en": "Comfort", "group": "情", "strength": 0.04, "trust": 0.05},
    {"id": "help", "label_zh": "相助", "label_en": "Lend help", "group": "义", "strength": 0.04, "trust": 0.05, "obligation": 0.03},
    {"id": "confide", "label_zh": "倾诉", "label_en": "Confide", "group": "近", "strength": 0.05, "trust": 0.06, "min_trust": 0.25},
    {"id": "quarrel", "label_zh": "争执", "label_en": "Quarrel", "group": "争", "strength": -0.06, "enmity": 0.08},
    {"id": "apologize", "label_zh": "道歉", "label_en": "Apologize", "group": "和", "strength": 0.02, "trust": 0.04, "enmity": -0.10},
    {"id": "thank", "label_zh": "道谢", "label_en": "Give thanks", "group": "和", "strength": 0.03, "trust": 0.03, "obligation": -0.05},
    {"id": "promise", "label_zh": "约定", "label_en": "Make a promise", "group": "义", "strength": 0.03, "trust": 0.04, "obligation": 0.05},
    {"id": "break", "label_zh": "断交", "label_en": "Break ties", "group": "绝", "strength": -0.20, "trust": -0.10, "enmity": 0.20, "min_strength": 0.10},
]


def action_by_id(action_id: str) -> Optional[Dict[str, Any]]:
    for a in INTERACTIONS:
        if a["id"] == action_id:
            return a
    return None


def label(action: Dict[str, Any], en: bool) -> str:
    return str(action.get("label_en") if en else action.get("label_zh"))


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(v)))


async def _relation(session: AsyncSession, from_id: str, to_id: str) -> models.Relation:
    r = (
        await session.execute(
            select(models.Relation).where(
                models.Relation.from_character_id == from_id,
                models.Relation.to_character_id == to_id,
            )
        )
    ).scalar_one_or_none()
    if r is None:
        r = models.Relation(id=__import__("jiazu_api.repositories", fromlist=["new_id"]).new_id("rl"),
                            from_character_id=from_id, to_character_id=to_id, stage="stranger",
                            strength=0.0, trust=0.0, enmity=0.0, obligation=0.0, history=[])
        session.add(r)
        await session.flush()
    return r


def _stage(rel: models.Relation) -> str:
    enmity = float(rel.enmity or 0.0)
    strength = float(rel.strength or 0.0)
    if enmity >= 0.5:
        return "enemy"
    if strength >= 0.65 and enmity < 0.2:
        return "close"
    if strength >= 0.3 and enmity < 0.3:
        return "friend"
    if strength > 0.0:
        return "acquainted"
    return "stranger"


def _options(actor: models.Character, target: models.Character, rel: models.Relation, actor_persona: Dict, target_persona: Dict, en: bool) -> List[Dict[str, Any]]:
    out = []
    for a in INTERACTIONS:
        reason = None
        if a.get("min_trust") and float(rel.trust or 0.0) < float(a["min_trust"]):
            reason = "交情尚浅，不能说这样的话。" if not en else "Not enough trust for this."
        if a.get("min_strength") and float(rel.strength or 0.0) < float(a["min_strength"]):
            reason = "尚无交情，谈不上断交。" if not en else "There is no tie to break."
        # 人设：不同人对同一动作的“顺手程度”不同；只影响推荐，不封锁
        recommended = False
        value = actor_persona.get("value_zh" if not en else "value_en") or ""
        if a["id"] in ("help", "promise", "thank") and value in ("重义", "loyalty"):
            recommended = True
        if a["id"] in ("comfort", "confide") and value in ("恋家", "family"):
            recommended = True
        if a["id"] in ("praise", "talk") and value in ("好名", "reputation"):
            recommended = True
        out.append({
            "id": a["id"],
            "label": label(a, en),
            "group": a.get("group", ""),
            "available": reason is None,
            "reason": reason,
            "recommended": recommended,
            "requiresTrust": a.get("min_trust", 0),
        })
    out.sort(key=lambda x: (not x["recommended"], not x["available"]))
    return out


def _target_mods(action: Dict[str, Any], target_persona: Dict[str, Any]) -> Tuple[float, float, float]:
    """目标的人设只做小幅修正，不替目标决定情绪。"""
    mult = 1.0
    value = target_persona.get("value_zh") or ""
    fear = target_persona.get("fear_zh") or ""
    if action["id"] in ("praise", "talk") and value == "好名":
        mult += 0.25
    if action["id"] in ("help", "thank") and value == "重义":
        mult += 0.2
    if action["id"] == "quarrel" and fear in ("怕事", "被遗忘"):
        mult += 0.2
    return mult, mult, mult
