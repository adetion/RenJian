"""P1.11 刚性史实生命周期（史实人物必然卒年等）。"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models


async def historical_death(session: AsyncSession, identity_id: Optional[str]) -> Optional[models.ScriptedEvent]:
    """返回该身份的史载卒年事件（无则 None）。"""
    if not identity_id:
        return None
    return (
        await session.execute(
            select(models.ScriptedEvent)
            .where(
                models.ScriptedEvent.identity_id == identity_id,
                models.ScriptedEvent.kind == "death",
            )
            .order_by(models.ScriptedEvent.game_year)
            .limit(1)
        )
    ).scalar_one_or_none()


def historical_death_age(event: Optional[models.ScriptedEvent], birth_gy: Optional[int]) -> Optional[float]:
    if event is None or birth_gy is None:
        return None
    age = float(int(event.game_year) - int(birth_gy))
    return age if age > 0 else None


async def scripted_events_after(
    session: AsyncSession, identity_id: Optional[str], min_game_year: int
) -> list:
    """该身份尚未发生/未来的史实事件（按年份）。"""
    if not identity_id:
        return []
    rows = (
        await session.execute(
            select(models.ScriptedEvent)
            .where(
                models.ScriptedEvent.identity_id == identity_id,
                models.ScriptedEvent.game_year >= int(min_game_year),
            )
            .order_by(models.ScriptedEvent.game_year)
        )
    ).scalars()
    return list(rows)


async def scripted_events_between(
    session: AsyncSession, identity_id: Optional[str], gy_start: int, gy_end: int
) -> list:
    if not identity_id:
        return []
    rows = (
        await session.execute(
            select(models.ScriptedEvent)
            .where(
                models.ScriptedEvent.identity_id == identity_id,
                models.ScriptedEvent.game_year > int(gy_start),
                models.ScriptedEvent.game_year <= int(gy_end),
            )
            .order_by(models.ScriptedEvent.game_year)
        )
    ).scalars()
    return list(rows)


async def historical_brief(session: AsyncSession, identity_id: Optional[str], locale: str = "zh") -> Optional[dict]:
    """史实人物严格生平：姓名、生卒、已知史载事件，供叙事硬约束。"""
    if not identity_id:
        return None
    ident = await session.get(models.Identity, identity_id)
    if ident is None or ident.tier not in ("crowned", "materialized", "presumed"):
        return None
    death = await historical_death(session, identity_id)
    events = list(
        (
            await session.execute(
                select(models.ScriptedEvent)
                .where(models.ScriptedEvent.identity_id == identity_id)
                .order_by(models.ScriptedEvent.game_year)
            )
        ).scalars().all()
    )
    def _label(year: int) -> str:
        try:
            from jiazu_kernel.calendar import year_label as _kernel_year_label  # type: ignore

            return str(_kernel_year_label(int(year) * 31_556_952, locale))
        except Exception:
            return str(year)

    return {
        "name": ident.full_name,
        "birthYear": int(ident.birth_gy),
        "birthLabel": _label(int(ident.birth_gy)),
        "deathYear": int(death.game_year) if death is not None else None,
        "deathLabel": _label(int(death.game_year)) if death is not None else None,
        "sourceRef": ident.source_ref or "",
        "events": [
            {
                "year": int(e.game_year),
                "label": _label(int(e.game_year)),
                "title": e.title_zh if locale != "en" else (e.title_en or e.title_zh),
                "kind": e.kind,
                "source": e.source_ref or "",
            }
            for e in events
        ],
    }


async def apply_personal_due(session: AsyncSession, char: models.Character, game_seconds: int) -> list:
    """把该史实人物已到年份的个人史载事件落成记忆/事件；卒年另行结算。"""
    if char is None or not char.identity_id:
        return []
    ident = await session.get(models.Identity, char.identity_id)
    if ident is None or ident.tier not in ("crowned", "materialized", "presumed"):
        return []
    gy = int(game_seconds) // 31_556_952
    rows = list(
        (
            await session.execute(
                select(models.ScriptedEvent)
                .where(models.ScriptedEvent.identity_id == ident.id)
                .where(models.ScriptedEvent.kind != "death")
                .where(models.ScriptedEvent.game_year <= gy)
                .order_by(models.ScriptedEvent.game_year)
            )
        ).scalars().all()
    )
    if not rows:
        return []
    existing = list(
        (
            await session.execute(
                select(models.Event).where(
                    models.Event.character_id == char.id,
                    models.Event.type == "history.personal",
                )
            )
        ).scalars().all()
    )
    done = {str((e.payload or {}).get("eventId")) for e in existing}
    out = []
    for ev in rows:
        if ev.id in done:
            continue
        text = "【史载】{}（{}）".format(ev.title_zh, ev.game_year)
        session.add(models.Event(
            id=__import__("jiazu_api.repositories", fromlist=["new_id"]).new_id("ev"),
            character_id=char.id, type="history.personal",
            payload={"eventId": ev.id, "title": ev.title_zh, "gameYear": int(ev.game_year)},
            game_seconds=int(game_seconds),
        ))
        session.add(models.Memory(
            id=__import__("jiazu_api.repositories", fromlist=["new_id"]).new_id("me"),
            character_id=char.id, soul_id=char.soul_id, kind="this_life",
            summary=text[:400], clarity=1.0, game_seconds=int(game_seconds),
        ))
        out.append({"eventId": ev.id, "title": ev.title_zh, "gameYear": int(ev.game_year)})
    await session.flush()
    return out
