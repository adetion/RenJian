"""宿忆因果谱：一世结束时留下未了之缘，下一世仍可看见。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, persona as persona_mod
from .repositories import new_id


async def record_on_death(session: AsyncSession, char: models.Character, identity: Optional[models.Identity]) -> List[models.KarmaThread]:
    if char.life_state != "dead" or not char.soul_id:
        return []
    existing = list(
        (
            await session.execute(
                select(models.KarmaThread).where(
                    models.KarmaThread.from_character_id == char.id,
                    models.KarmaThread.soul_id == char.soul_id,
                )
            )
        )
        .scalars()
        .all()
    )
    if existing:
        return existing
    out: List[models.KarmaThread] = []
    rels = list(
        (
            await session.execute(
                select(models.Relation)
                .where(models.Relation.from_character_id == char.id)
                .order_by(models.Relation.strength.desc(), models.Relation.enmity.desc())
                .limit(5)
            )
        )
        .scalars()
        .all()
    )
    for r in rels:
        target = await session.get(models.Character, r.to_character_id)
        if target is None or target.id == char.id:
            continue
        if float(r.enmity or 0) >= 0.25:
            kind, weight = "enmity", min(1.0, float(r.enmity))
            summary = "对{}的怨气未消。".format(target.name)
        elif float(r.obligation or 0) >= 0.05:
            kind, weight = "debt", min(1.0, float(r.obligation))
            summary = "欠着{}一份人情。".format(target.name)
        elif float(r.trust or 0) >= 0.25:
            kind, weight = "grace", min(1.0, float(r.trust))
            summary = "记着{}的恩义。".format(target.name)
        else:
            kind, weight = "tie", min(1.0, float(r.strength or 0.1))
            summary = "与{}有一段未了的往来。".format(target.name)
        out.append(
            models.KarmaThread(
                id=new_id("km"),
                soul_id=char.soul_id,
                from_character_id=char.id,
                to_character_id=target.id,
                to_identity_id=target.identity_id,
                kind=kind,
                summary=summary,
                weight=round(weight, 2),
                state="open",
                created_game_seconds=int(char.death_game_seconds or 0),
                meta={"targetName": target.name},
            )
        )
    # 未竟之愿：不指向具体人，只留下这一世的牵挂
    try:
        p = await persona_mod.ensure_persona(session, char, identity)
        profile = dict(p.profile or {})
        desire = profile.get("desire_zh") or profile.get("desire_en")
        if desire:
            out.append(
                models.KarmaThread(
                    id=new_id("km"),
                    soul_id=char.soul_id,
                    from_character_id=char.id,
                    to_character_id=None,
                    to_identity_id=None,
                    kind="wish",
                    summary="未竟之愿：{}。".format(desire),
                    weight=0.5,
                    state="open",
                    created_game_seconds=int(char.death_game_seconds or 0),
                    meta={"desire": desire},
                )
            )
    except Exception:
        pass
    for t in out:
        session.add(t)
    if out:
        await session.flush()
    return out


def _kind_label(kind: str, en: bool) -> str:
    if en:
        return {"enmity": "enmity", "debt": "debt", "grace": "grace", "tie": "tie", "wish": "unfinished wish"}.get(kind, kind)
    return {"enmity": "怨", "debt": "人情", "grace": "恩义", "tie": "往来", "wish": "未竟之愿"}.get(kind, kind)


async def view(session: AsyncSession, char: models.Character, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    if not char.soul_id:
        return {"nodes": [], "edges": [], "count": 0}
    chars = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.soul_id == char.soul_id)
                .order_by(models.Character.incarnation_index)
            )
        )
        .scalars()
        .all()
    )
    edges = list(
        (
            await session.execute(
                select(models.KarmaThread)
                .where(models.KarmaThread.soul_id == char.soul_id)
                .order_by(models.KarmaThread.state, models.KarmaThread.weight.desc())
            )
        )
        .scalars()
        .all()
    )
    nodes = [
        {
            "characterId": c.id,
            "name": c.name,
            "incarnation": int(c.incarnation_index or 1),
            "lifeState": c.life_state,
            "birthGy": c.birth_gy,
            "deathGy": (int(c.death_game_seconds // 31_556_952) if c.death_game_seconds else None),
            "current": c.id == char.id,
        }
        for c in chars
    ]
    return {
        "soulId": char.soul_id,
        "count": len(edges),
        "nodes": nodes,
        "edges": [
            {
                "karmaId": e.id,
                "kind": e.kind,
                "kindLabel": _kind_label(e.kind, en),
                "summary": e.summary,
                "state": e.state,
                "weight": round(float(e.weight or 0), 2),
                "fromCharacterId": e.from_character_id,
                "toCharacterId": e.to_character_id,
                "toIdentityId": e.to_identity_id,
            }
            for e in edges
        ],
        "note": "Karma edges are what the soul carries; they can be settled or left unfinished."
        if en
        else "这些是魂里留下的未了之缘；可以了结，也可以带着走。",
    }


async def settle_for_target(session: AsyncSession, char: models.Character, target: models.Character, game_seconds: int = 0) -> int:
    if not char.soul_id:
        return 0
    rows = list(
        (
            await session.execute(
                select(models.KarmaThread).where(
                    models.KarmaThread.soul_id == char.soul_id,
                    models.KarmaThread.to_identity_id == target.identity_id,
                    models.KarmaThread.state == "open",
                )
            )
        )
        .scalars()
        .all()
    )
    for r in rows:
        r.state = "settled"
        r.settled_game_seconds = int(game_seconds or 0)
    return len(rows)
