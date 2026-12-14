"""最小埋点：付费漏斗/留存；不采集正文。"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models
from ..repositories import new_id
from . import current_player_id, get_db

router = APIRouter(tags=["analytics"])


class EventIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    props: Dict[str, Any] = Field(default_factory=dict)


@router.post("/v1/analytics/event")
async def event(
    body: EventIn,
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> dict:
    # 只保留标量属性，限制长度，避免把整段正文写进分析库
    clean = {}
    for k, v in list(body.props.items())[:20]:
        if isinstance(v, (str, int, float, bool)) or v is None:
            clean[str(k)[:32]] = (v[:120] if isinstance(v, str) else v)
    session.add(models.AnalyticsEvent(id=new_id("an"), player_id=player_id, name=body.name[:64], props=clean))
    await session.commit()
    return {"ok": True}


@router.get("/v1/admin/analytics/funnel")
async def admin_funnel(
    x_admin_token: str = Header(default=""),
    session: AsyncSession = Depends(get_db),
) -> dict:
    from sqlalchemy import distinct, func, select
    from ..config import settings

    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=403, detail="管理员 token 无效")
    total = int((await session.execute(select(func.count()).select_from(models.Player))).scalar_one() or 0)

    async def uniq(name: str) -> int:
        return int(
            (
                await session.execute(
                    select(func.count(distinct(models.AnalyticsEvent.player_id))).where(
                        models.AnalyticsEvent.name == name,
                        models.AnalyticsEvent.player_id.is_not(None),
                    )
                )
            ).scalar_one()
            or 0
        )

    incarnated = await uniq("incarnate")
    scene = await uniq("scene_done")
    daily = await uniq("daily_complete")
    return {
        "players": total,
        "incarnated": incarnated,
        "sceneDone": scene,
        "dailyComplete": daily,
        "activation": round(incarnated / total, 3) if total else 0,
        "sceneRate": round(scene / incarnated, 3) if incarnated else 0,
        "dailyRate": round(daily / incarnated, 3) if incarnated else 0,
    }


@router.get("/v1/admin/analytics/summary")
async def admin_summary(
    x_admin_token: str = Header(default=""),
    session: AsyncSession = Depends(get_db),
) -> dict:
    from sqlalchemy import func, select
    from ..config import settings

    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=403, detail="管理员 token 无效")
    rows = list(
        (
            await session.execute(
                select(models.AnalyticsEvent.name, func.count()).group_by(models.AnalyticsEvent.name)
            )
        ).all()
    )
    return {"events": {name: int(count) for name, count in rows}}
