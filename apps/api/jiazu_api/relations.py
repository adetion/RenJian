"""关系谱：亲缘、友朋、人情、恩怨，双向可见。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .i18n import name_en


def category(strength: float, trust: float, enmity: float, obligation: float) -> str:
    if enmity >= 0.2:
        return "enemy"
    if obligation >= 0.05:
        return "debt"
    if trust >= 0.3 or strength >= 0.45:
        return "close"
    return "acquaintance"


async def _char_map(session: AsyncSession, ids: List[str]) -> Dict[str, models.Character]:
    ids = list({i for i in ids if i})
    if not ids:
        return {}
    rows = list((await session.execute(select(models.Character).where(models.Character.id.in_(ids)))).scalars().all())
    return {c.id: c for c in rows}


async def view(session: AsyncSession, char: models.Character, locale: str = "zh", limit: int = 50) -> Dict[str, Any]:
    en = locale == "en"
    rels = list(
        (
            await session.execute(
                select(models.Relation)
                .where(or_(models.Relation.from_character_id == char.id, models.Relation.to_character_id == char.id))
                .order_by(models.Relation.strength.desc(), models.Relation.last_contact_gs.desc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    other_ids = [r.to_character_id if r.from_character_id == char.id else r.from_character_id for r in rels]
    chars = await _char_map(session, other_ids)
    # 因果提示
    karma_map: Dict[str, str] = {}
    if char.soul_id:
        karma_rows = list(
            (
                await session.execute(
                    select(models.KarmaThread).where(
                        models.KarmaThread.soul_id == char.soul_id,
                        models.KarmaThread.state == "open",
                        models.KarmaThread.to_identity_id.is_not(None),
                    )
                )
            )
            .scalars()
            .all()
        )
        for k in karma_rows:
            karma_map[str(k.to_identity_id)] = k.summary

    def row(r: models.Relation) -> Optional[Dict[str, Any]]:
        other_id = r.to_character_id if r.from_character_id == char.id else r.from_character_id
        other = chars.get(other_id)
        if other is None:
            return None
        cat = category(float(r.strength or 0), float(r.trust or 0), float(r.enmity or 0), float(r.obligation or 0))
        return {
            "relationId": r.id,
            "toCharacterId": other.id,
            "name": other.name,
            "nameEn": name_en(other.name),
            "direction": "out" if r.from_character_id == char.id else "in",
            "stage": r.stage,
            "category": cat,
            "categoryLabel": {"enemy": "恩怨" if not en else "enmity", "debt": "人情" if not en else "obligation", "close": "亲近" if not en else "close", "acquaintance": "相识" if not en else "acquaintance"}[cat],
            "isRealPlayer": not bool(other.is_npc),
            "locationId": other.location_id,
            "strength": round(float(r.strength or 0), 3),
            "trust": round(float(r.trust or 0), 3),
            "enmity": round(float(r.enmity or 0), 3),
            "obligation": round(float(r.obligation or 0), 3),
            "lastContactGameSeconds": r.last_contact_gs,
            "history": list(r.history or [])[-6:],
            "karmaHint": karma_map.get(other.identity_id, ""),
        }

    relations = [x for x in (row(r) for r in rels) if x]
    # 亲缘：父母、子女、配偶
    kin: List[Dict[str, Any]] = []
    if char.identity_id:
        p_edges = list(
            (
                await session.execute(
                    select(models.LineageEdge).where(models.LineageEdge.child_identity_id == char.identity_id)
                )
            )
            .scalars()
            .all()
        )
        c_edges = list(
            (
                await session.execute(
                    select(models.LineageEdge).where(models.LineageEdge.parent_identity_id == char.identity_id)
                )
            )
            .scalars()
            .all()
        )
        ids = [e.parent_identity_id for e in p_edges] + [e.child_identity_id for e in c_edges]
        if char.spouse_character_id:
            ids.append((await session.get(models.Character, char.spouse_character_id)).identity_id if await session.get(models.Character, char.spouse_character_id) else "")
        ident_rows = list(
            (await session.execute(select(models.Identity).where(models.Identity.id.in_([i for i in ids if i])))).scalars().all()
        )
        char_rows = list(
            (await session.execute(select(models.Character).where(models.Character.identity_id.in_([i.id for i in ident_rows])))).scalars().all()
        )
        by_identity = {c.identity_id: c for c in char_rows}
        labels = {"father": "父", "mother": "母", "adopt": "养亲"}
        for e in p_edges:
            c = by_identity.get(e.parent_identity_id)
            ident = next((i for i in ident_rows if i.id == e.parent_identity_id), None)
            kin.append({"characterId": c.id if c else None, "name": ident.full_name if ident else "", "nameEn": name_en(ident.full_name) if ident else "", "relation": labels.get(e.role, e.role), "relationEn": e.role})
        for e in c_edges:
            c = by_identity.get(e.child_identity_id)
            ident = next((i for i in ident_rows if i.id == e.child_identity_id), None)
            kin.append({"characterId": c.id if c else None, "name": ident.full_name if ident else "", "nameEn": name_en(ident.full_name) if ident else "", "relation": "养子女" if e.role == "adopt" else "子女", "relationEn": "adopted child" if e.role == "adopt" else "child"})
        if char.spouse_character_id:
            sp = await session.get(models.Character, char.spouse_character_id)
            if sp is not None:
                kin.append({"characterId": sp.id, "name": sp.name, "nameEn": name_en(sp.name), "relation": "配偶", "relationEn": "spouse"})

    groups: Dict[str, List[Dict[str, Any]]] = {"kin": kin, "close": [], "debt": [], "enemy": [], "acquaintance": []}
    for r in relations:
        groups.setdefault(r["category"], []).append(r)
    return {
        "count": len(relations),
        "kin": kin,
        "groups": groups,
        "relations": relations,
        "note": "关系是双向的：你记得别人，别人也可能记得你。" if not en else "Relations run both ways: others may remember you too.",
    }


async def detail(session: AsyncSession, char: models.Character, target_id: str, locale: str = "zh") -> Dict[str, Any]:
    target = await session.get(models.Character, target_id)
    if target is None:
        raise ValueError("NO_TARGET")
    rows = list(
        (
            await session.execute(
                select(models.Relation).where(
                    or_(
                        (models.Relation.from_character_id == char.id) & (models.Relation.to_character_id == target.id),
                        (models.Relation.from_character_id == target.id) & (models.Relation.to_character_id == char.id),
                    )
                )
            )
        )
        .scalars()
        .all()
    )
    return {
        "target": {"characterId": target.id, "name": target.name, "nameEn": name_en(target.name), "isNpc": bool(target.is_npc), "lifeState": target.life_state},
        "relations": [
            {
                "direction": "out" if r.from_character_id == char.id else "in",
                "stage": r.stage,
                "strength": round(float(r.strength or 0), 3),
                "trust": round(float(r.trust or 0), 3),
                "enmity": round(float(r.enmity or 0), 3),
                "obligation": round(float(r.obligation or 0), 3),
                "history": list(r.history or []),
            }
            for r in rows
        ],
        "note": "若双向都有记忆，说明这段关系不是单方面的。" if locale != "en" else "If both directions have memory, the tie is not one-sided.",
    }
