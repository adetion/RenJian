"""历史节拍：王朝更替作为全服「亲历」时刻，幂等写入《纪元志》并广播天下。

只在共享世界时钟跨越朝代边界时触发一次；用 scope="era_beat" 的 ChronicleEntry
标记（place_id 复用存 moduleId 作唯一键），任何角色 bootstrap 都能安全触发、不重复。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, stages
from .repositories import new_id

GS_YEAR = 31_556_952
BEAT_SCOPE = "era_beat"
WORLD_EVENT_SCOPE = "world_event"


async def _last_beat(session: AsyncSession) -> Optional[models.ChronicleEntry]:
    return (
        await session.execute(
            select(models.ChronicleEntry)
            .where(models.ChronicleEntry.scope == BEAT_SCOPE)
            .order_by(models.ChronicleEntry.game_year.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def tick(session: AsyncSession, gs: int) -> Optional[str]:
    """当前世界年所属王朝与《纪元志》最近节拍不同时，记一条改朝换代节拍。

    返回新写入的朝代名，无变化则返回 None。
    """
    year = int(gs) // GS_YEAR
    try:
        mod = stages.module_for(year)
    except Exception:
        return None
    mid = str((mod or {}).get("moduleId") or "")
    dynasty = str((mod or {}).get("dynasty") or "")
    if not mid or not dynasty:
        return None
    exists = (
        await session.execute(
            select(models.ChronicleEntry.id)
            .where(
                models.ChronicleEntry.scope == BEAT_SCOPE,
                models.ChronicleEntry.place_id == mid,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if exists:
        return None
    prev = await _last_beat(session)
    prev_name = prev.title if prev is not None and prev.title else ""
    if prev_name and prev_name != dynasty:
        body = "{}已矣，{}肇兴。旧朝人物俱入史，新朝人物始登场。".format(prev_name, dynasty)
    else:
        body = "{}肇兴，天下始有此名。".format(dynasty)
    session.add(
        models.ChronicleEntry(
            id=new_id("ce"),
            scope=BEAT_SCOPE,
            place_id=mid,  # 复用 place_id 存 moduleId，作幂等唯一键
            character_id=None,
            title=dynasty,
            body=body,
            game_year=year,
        )
    )
    try:
        from . import announcements

        await announcements.announce(
            session,
            module_id=mid,
            text="改朝换代：{}。{}".format(dynasty, body),
            game_seconds=int(gs),
        )
    except Exception:
        pass
    await session.flush()
    return dynasty


async def tick_world_events(session: AsyncSession, gs: int) -> list:
    """把已播种的具名天下大事（ScriptedEvent，identity_id 为空）在共享时钟跨过其年份时，
    幂等写入《纪元志》(scope=world_event) 并广播天下。返回新写入的标题列表。
    """
    year = int(gs) // GS_YEAR
    due = list(
        (
            await session.execute(
                select(models.ScriptedEvent)
                .where(
                    models.ScriptedEvent.identity_id.is_(None),
                    models.ScriptedEvent.kind == "world_event",
                    models.ScriptedEvent.game_year <= year,
                )
                .order_by(models.ScriptedEvent.game_year)
            )
        )
        .scalars()
        .all()
    )
    written: list = []
    for ev in due:
        title = str(ev.title_zh or ev.title_en or "")
        if not title:
            continue
        exists = (
            await session.execute(
                select(models.ChronicleEntry.id)
                .where(
                    models.ChronicleEntry.scope == WORLD_EVENT_SCOPE,
                    models.ChronicleEntry.place_id == ev.id,
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        if exists:
            continue
        try:
            mid = str((stages.module_for(int(ev.game_year)) or {}).get("moduleId") or "")
        except Exception:
            mid = str(ev.era_tag or "western_zhou")
        body = "是岁，{}。".format(title)
        if ev.source_ref:
            body += "（{}）".format(ev.source_ref)
        session.add(
            models.ChronicleEntry(
                id=new_id("ce"),
                scope=WORLD_EVENT_SCOPE,
                place_id=ev.id,  # 复用 place_id 存 scripted_event id，作幂等唯一键
                character_id=None,
                title=title,
                body=body,
                game_year=int(ev.game_year),
            )
        )
        try:
            await announcements.announce(
                session,
                module_id=mid,
                text="天下有变：{}。".format(title),
                game_seconds=int(gs),
            )
        except Exception:
            pass
        written.append(title)
    if written:
        await session.flush()
    return written


async def beats(session: AsyncSession, limit: int = 12) -> list:
    rows = list(
        (
            await session.execute(
                select(models.ChronicleEntry)
                .where(models.ChronicleEntry.scope == BEAT_SCOPE)
                .order_by(models.ChronicleEntry.game_year.asc())
                .limit(max(1, min(50, limit)))
            )
        )
        .scalars()
        .all()
    )
    return [
        {"moduleId": r.place_id, "dynasty": r.title, "body": r.body, "gameYear": r.game_year}
        for r in rows
    ]
