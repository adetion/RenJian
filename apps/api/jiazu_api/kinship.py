"""亲缘谱系：把 lineage_edges 组织成可读的世代树（家谱深度）。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .i18n import name_en

GS_YEAR = 31_556_952

ROLE_ZH = {"father": "父", "mother": "母", "adopt": "养亲", "guardian": "监护"}
ROLE_EN = {"father": "father", "mother": "mother", "adopt": "adoptive parent", "guardian": "guardian"}


def _age(char: Optional[models.Character], protagonist: models.Character) -> Optional[float]:
    if char is None:
        return None
    if not char.is_npc:
        return round(max(0.0, float(char.age_gy or 0.0)), 1)
    # NPC 年龄优先用 household refresh 维护的 age_gy。绝不能把「玩家旧纪元出生秒」
    # 与「新时代出生的 NPC 出生秒」直接相减：赛季重置/穿越回卷会把新生儿算成几十岁。
    age = float(char.age_gy or 0.0)
    if 0.0 <= age < 100.0:
        return round(age, 1)
    base = int(protagonist.birth_game_seconds or int(protagonist.birth_gy or 0) * GS_YEAR)
    if int(char.birth_game_seconds or 0) > 0:
        return round(max(0.0, float(protagonist.age_gy or 0.0) + (base - int(char.birth_game_seconds)) / GS_YEAR), 1)
    return None


def _node(identity: models.Identity, char: Optional[models.Character], protagonist: models.Character, relation: str, generation: int, locale: str) -> Dict[str, Any]:
    age = _age(char, protagonist)
    return {
        "identityId": identity.id,
        "characterId": char.id if char else None,
        "name": identity.full_name,
        "nameEn": name_en(identity.full_name),
        "relation": relation,
        "generation": generation,
        "gender": identity.gender,
        "ageGy": age,
        "ageUnknown": age is None,
        "lifeState": (char.life_state if char else "unknown"),
        "isNpc": bool(char.is_npc) if char else True,
        "birthGy": int(identity.birth_gy or 0),
    }


async def _resolve(session: AsyncSession, identities: List[models.Identity]) -> Dict[str, models.Character]:
    if not identities:
        return {}
    ids = [i.id for i in identities]
    rows = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.identity_id.in_(ids))
                .order_by(models.Character.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    out: Dict[str, models.Character] = {}
    for c in rows:
        out.setdefault(c.identity_id, c)
    return out


async def _parents(session: AsyncSession, identity_ids: List[str]) -> List[models.LineageEdge]:
    if not identity_ids:
        return []
    return list(
        (
            await session.execute(
                select(models.LineageEdge).where(models.LineageEdge.child_identity_id.in_(identity_ids))
            )
        )
        .scalars()
        .all()
    )


async def _children(session: AsyncSession, identity_ids: List[str]) -> List[models.LineageEdge]:
    if not identity_ids:
        return []
    return list(
        (
            await session.execute(
                select(models.LineageEdge).where(models.LineageEdge.parent_identity_id.in_(identity_ids))
            )
        )
        .scalars()
        .all()
    )


async def build_tree(session: AsyncSession, char: models.Character, locale: str = "zh") -> Dict[str, Any]:
    identity = await session.get(models.Identity, char.identity_id)
    if identity is None:
        return {"ancestors": [], "descendants": [], "siblings": []}
    seen: Set[str] = {identity.id}
    ancestors: List[Dict[str, Any]] = []
    ancestor_edges: List[Dict[str, Any]] = []
    frontier = [identity]
    for depth in range(1, 5):
        if not frontier:
            break
        edges = await _parents(session, [i.id for i in frontier])
        parent_ids = [e.parent_identity_id for e in edges if e.parent_identity_id not in seen]
        if not parent_ids:
            break
        parents = list(
            (await session.execute(select(models.Identity).where(models.Identity.id.in_(parent_ids))))
            .scalars()
            .all()
        )
        chars = await _resolve(session, parents)
        for e in edges:
            if e.child_identity_id in seen:
                ancestor_edges.append({"from": e.parent_identity_id, "to": e.child_identity_id, "role": e.role})
        for p in parents:
            if p.id in seen:
                continue
            seen.add(p.id)
            role = next((e.role for e in edges if e.parent_identity_id == p.id), "father")
            rel = (ROLE_EN if locale == "en" else ROLE_ZH).get(role, role)
            ancestors.append(_node(p, chars.get(p.id), char, rel, -depth, locale))
        frontier = parents

    descendants: List[Dict[str, Any]] = []
    frontier = [identity]
    for depth in range(1, 5):
        if not frontier:
            break
        edges = await _children(session, [i.id for i in frontier])
        child_ids = [e.child_identity_id for e in edges if e.child_identity_id not in seen]
        if not child_ids:
            break
        kids = list(
            (await session.execute(select(models.Identity).where(models.Identity.id.in_(child_ids))))
            .scalars()
            .all()
        )
        chars = await _resolve(session, kids)
        for k in kids:
            if k.id in seen:
                continue
            seen.add(k.id)
            descendants.append(_node(k, chars.get(k.id), char, ("child" if locale == "en" else "子"), depth, locale))
        frontier = kids

    # 兄弟姊妹：父母的其他子女
    siblings: List[Dict[str, Any]] = []
    parent_edges = await _parents(session, [identity.id])
    parent_ids = [e.parent_identity_id for e in parent_edges]
    if parent_ids:
        sib_edges = await _children(session, parent_ids)
        sib_ids = [e.child_identity_id for e in sib_edges if e.child_identity_id != identity.id and e.child_identity_id not in seen]
        if sib_ids:
            sibs = list(
                (await session.execute(select(models.Identity).where(models.Identity.id.in_(sib_ids))))
                .scalars()
                .all()
            )
            chars = await _resolve(session, sibs)
            for s in sibs:
                siblings.append(_node(s, chars.get(s.id), char, ("sibling" if locale == "en" else "兄弟姊妹"), 0, locale))

    return {
        "ancestors": ancestors,
        "descendants": descendants,
        "siblings": siblings,
        "edges": ancestor_edges,
        "generations": {
            "ancestors": sorted({n["generation"] for n in ancestors}),
            "descendants": sorted({n["generation"] for n in descendants}),
        },
        "note": "谱系以父/母/养亲边为骨架；未入谱的旁支与失载者不强行补全。" if locale != "en" else "The tree follows recorded parent/adoptive edges; unrecorded branches are left blank.",
    }
