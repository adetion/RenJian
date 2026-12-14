"""P2.16 行路：当前地点 + 邻地移动。"""

from __future__ import annotations

import hashlib

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import locations as loc_mod
from .. import models
from ..repositories import new_id
from . import clock_labels, current_player_id, game_seconds_now, get_db, require_character

router = APIRouter(tags=["locations"])


class MoveIn(BaseModel):
    locationId: str = Field(max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/locations")
async def list_locations(
    locale: str = "zh",
    char: models.Character = Depends(require_character),
) -> dict:
    return loc_mod.location_payload(char.location_id, locale)


@router.post("/v1/move")
async def move(
    body: MoveIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if char.life_state not in ("alive", "dying"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此生已终，不能行路")
    from .. import protocol as social_protocol

    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canTravel"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("travel", "年幼，不能独自远行。"))
    target = body.locationId
    if target not in loc_mod.LOCATIONS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="并无此地")
    if target not in loc_mod.neighbors_of(char.location_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此地不相邻，不能一日可达")
    old = char.location_id
    gs = game_seconds_now()
    # 与 /v1/world/travel 对齐行路体力，避免双移动系统体力不一致。
    attrs = dict(char.attributes or {})
    _stats = dict(attrs.get("equipmentStats") or {})
    _defense = min(6.0, float(_stats.get("defense") or 0.0) * 1.1)
    _travel_fatigue = max(1.0, min(18.0, 4.0 - _defense))
    attrs["fatigue"] = min(100.0, float(attrs.get("fatigue") or 0.0) + _travel_fatigue)
    attrs["travelCount"] = int(attrs.get("travelCount") or 0) + 1
    char.attributes = attrs
    char.location_id = target

    # 行路小事件（确定性随机，避免每次移动都风平浪静）
    idx = int(hashlib.sha256((char.id + str(gs)).encode("utf-8")).hexdigest()[:8], 16)
    travel_event = None
    if idx % 100 < 45:
        pool = [
            ("rain", "途中遇雨，衣袍湿透，寻了处破庙歇脚。"),
            ("refugee", "路遇流民，分了口粮，听他们说东边又打仗了。"),
            ("merchant", "同行有商旅，听了一路他乡的物价与人情。"),
            ("lost", "岔路走错了一程，多绕了半日，倒也见了一片好田。"),
            ("official", "遇上驿卒换马，被盘问了几句，才放行。"),
        ]
        kind, text = pool[idx % len(pool)]
        travel_event = {"kind": kind, "text": text}

    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="character.moved",
            payload={
                "from": old,
                "to": target,
                "toName": loc_mod.location_label(target, body.locale),
                "travelEvent": travel_event,
            },
            game_seconds=gs,
        )
    )
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="travel", source_id=target, code="travel.move", domain="travel", zh="你从{}走到{}。{}".format(loc_mod.location_label(old, body.locale), loc_mod.location_label(target, body.locale), (travel_event or {}).get("text", "")), en="You traveled to {}.".format(loc_mod.location_label(target, "en")), severity=0.2, due_in_days=3, effects={"memory": "你走过一段路。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {
        "from": old,
        "location": loc_mod.location_payload(target, body.locale),
        "message": "你收拾行装，往{}去。".format(loc_mod.location_label(target, body.locale)),
        "travelEvent": travel_event,
        "worldClock": clock_labels(gs),
    }
