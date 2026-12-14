"""多世遗物：一件旧物从上一世传到下一世。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import inventory, models
from .repositories import new_id


async def leave_one(session: AsyncSession, char: models.Character) -> Optional[models.Heirloom]:
    items = await inventory.list_items(session, char)
    if not items:
        return None
    item = next((x for x in items if (x.kind or "") != "money"), items[0])
    heirloom = models.Heirloom(
        id=new_id("hl"), soul_id=char.soul_id or "", from_character_id=char.id, from_name=char.name,
        item_name=item.name_zh, kind=(item.kind or "keepsake"), story=(item.story or item.provenance or "一件旧物")[:500], status="waiting",
    )
    session.add(heirloom)
    await session.flush()
    return heirloom


async def claim(session: AsyncSession, char: models.Character, game_seconds: int = 0) -> List[models.Item]:
    if not char.soul_id:
        return []
    rows = list(
        (
            await session.execute(
                select(models.Heirloom)
                .where(models.Heirloom.soul_id == char.soul_id, models.Heirloom.status == "waiting")
                .order_by(models.Heirloom.created_at)
            )
        )
        .scalars()
        .all()
    )
    made: List[models.Item] = []
    for row in rows:
        item = models.Item(
            id=new_id("it"), character_id=char.id, name_zh=row.item_name or "先人旧物", name_en=row.item_name or "heirloom",
            kind=(row.kind or "keepsake"), qty=1, source="heirloom", provenance="先人遗物：{}".format(row.from_name or "某位先人"),
            story=row.story or "它从上一世传下来，边角已经磨得发亮。", condition=0.65,
            meta={"heirloomId": row.id, "fromName": row.from_name},
        )
        session.add(item)
        row.status = "claimed"
        row.claimed_by_character_id = char.id
        made.append(item)
    # 遗物不是数值，是一条会自己开口的旧事
    try:
        from . import models as _models
        from .repositories import new_id as _new_id

        for item in made:
            session.add(_models.DramaThread(
                id=_new_id("dt"), character_id=char.id, domain="legend",
                title="先人遗物：{}".format(item.name_zh)[:60],
                stakes="这件旧物背后有一段没有说完的旧事。", actors=[str((item.meta or {}).get("fromName") or "先人")],
                clock="不知何时", clues=["旧物的边角有一道不属于这一世的磨痕"], outcomes=["查下去", "供起来", "送走"],
            ))
            session.add(_models.Event(id=_new_id("ev"), character_id=char.id, type="heirloom.claimed",
                                      payload={"item": item.name_zh, "from": str((item.meta or {}).get("fromName") or "")}, game_seconds=int(game_seconds or 0)))
    except Exception:
        pass
    await session.flush()
    return made


async def list_for(session: AsyncSession, char: models.Character) -> List[Dict[str, Any]]:
    rows = list((await session.execute(select(models.Heirloom).where(models.Heirloom.soul_id == char.soul_id).order_by(models.Heirloom.created_at.desc()).limit(20))).scalars().all()) if char.soul_id else []
    return [{"id": x.id, "from": x.from_name, "item": x.item_name, "kind": x.kind, "story": x.story, "status": x.status} for x in rows]
