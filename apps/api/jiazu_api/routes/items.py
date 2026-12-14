"""P2.18 随身物品：列表与赠予。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select

from .. import equipment as equipment_mod
from .. import inventory
from .. import models
from .. import timeline as timeline_mod
from ..repositories import new_id
from . import clock_labels, current_player_id, game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["items"])

SLOT_BY_KIND = {"tool": "hand", "cloth": "body", "keepsake": "charm", "misc": "other"}
SLOT_LABELS = {
    "hand": ("手中", "in hand"),
    "body": ("身上", "on body"),
    "charm": ("所佩", "keepsake"),
    "other": ("随身", "carried"),
}


def _equipment_payload(session: AsyncSession, char: models.Character, locale: str = "zh") -> dict:
    """装备/随身槽：真实持久状态，存于 character.attributes JSON，不改表。"""
    equipment = dict((char.attributes or {}).get("equipment") or {})
    return {
        "slots": equipment,
        "items": {str(k): str(v) for k, v in equipment.items()},
        "labels": {k: (v[1] if locale == "en" else v[0]) for k, v in SLOT_LABELS.items()},
        "capacity": int((char.attributes or {}).get("bagCapacity") or 12),
        "stats": equipment_mod.stats_of(char),
    }


class UseItemIn(BaseModel):
    itemId: str = Field(max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class EquipItemIn(BaseModel):
    itemId: str = Field(max_length=32)
    slot: str = Field(default="", max_length=16)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class UnequipIn(BaseModel):
    slot: str = Field(min_length=1, max_length=16)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class DiscardItemIn(BaseModel):
    itemId: str = Field(max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class GiftItemIn(BaseModel):
    itemId: str = Field(max_length=32)
    targetCharacterId: str = Field(max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/items")
async def list_items(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    items = await inventory.list_items(session, char)
    return {
        "items": [inventory.item_payload(i, locale) for i in items],
        "count": len(items),
        "categories": sorted({i.kind for i in items}),
    }


@router.get("/v1/items/equipment")
async def get_equipment(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    payload = _equipment_payload(session, char, locale)
    if not payload.get("stats") or not any(float(v or 0) for v in payload["stats"].values()):
        equipment = dict((char.attributes or {}).get("equipment") or {})
        payload["stats"] = await equipment_mod.stats_for(session, equipment) if equipment else {}
    return payload


@router.get("/v1/items/{item_id}")
async def item_detail(
    item_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    item = await session.get(models.Item, item_id)
    if item is None or item.character_id != char.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此物不在你行囊中")
    events = list(
        (
            await session.execute(
                select(models.Event)
                .where(models.Event.character_id == char.id)
                .where(models.Event.type.in_(["item.used", "family.item_gift", "item.received"]))
                .order_by(models.Event.game_seconds.desc())
                .limit(12)
            )
        )
        .scalars()
        .all()
    )
    return {
        "item": inventory.item_payload(item, locale),
        "events": [
            {
                "type": e.type,
                "gameSeconds": int(e.game_seconds or 0),
                "text": str((e.payload or {}).get("itemName") or ""),
            }
            for e in events
            if str((e.payload or {}).get("itemId")) == item.id
        ],
    }


@router.post("/v1/items/equip")
async def equip_item(
    body: EquipItemIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    item = await session.get(models.Item, body.itemId)
    if item is None or item.character_id != char.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此物不在你行囊中")
    slot = body.slot.strip() or SLOT_BY_KIND.get(item.kind, "")
    if slot not in SLOT_LABELS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="这件东西不能这样随身携带。")
    attrs = dict(char.attributes or {})
    equipment = dict(attrs.get("equipment") or {})
    for key, val in list(equipment.items()):
        if val == item.id:
            equipment.pop(key, None)
    equipment[slot] = item.id
    attrs["equipment"] = equipment
    attrs["equipmentStats"] = await equipment_mod.stats_for(session, equipment)
    char.attributes = attrs
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="item.equipped",
        payload={"itemId": item.id, "itemName": item.name_zh, "slot": slot},
        game_seconds=timeline_mod.scene_gs(char, game_seconds_now()),
    ))
    await session.commit()
    return {"slot": slot, "itemId": item.id, "itemName": item.name_zh, "equipment": _equipment_payload(session, char, body.locale)}


@router.post("/v1/items/unequip")
async def unequip_item(
    body: UnequipIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    attrs = dict(char.attributes or {})
    equipment = dict(attrs.get("equipment") or {})
    if body.slot not in equipment:
        return {"slot": body.slot, "equipment": _equipment_payload(session, char, body.locale)}
    equipment.pop(body.slot, None)
    attrs["equipment"] = equipment
    attrs["equipmentStats"] = await equipment_mod.stats_for(session, equipment)
    char.attributes = attrs
    await session.commit()
    return {"slot": body.slot, "equipment": _equipment_payload(session, char, body.locale)}


@router.post("/v1/items/expand")
async def expand_bag(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    attrs = dict(char.attributes or {})
    capacity = int(attrs.get("bagCapacity") or 12)
    if capacity >= 24:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="行囊已扩到最大。")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    cost = 10.0
    if household is None or float(household.wealth_bei or 0.0) < cost:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="家中钱财不足十贝，不能扩囊。")
    household.wealth_bei = round(float(household.wealth_bei or 0.0) - cost, 2)
    capacity = min(24, capacity + 6)
    attrs["bagCapacity"] = capacity
    char.attributes = attrs
    await session.commit()
    return {"capacity": capacity, "cost": cost, "message": "行囊加了一层，能多放六件东西。"}


@router.post("/v1/items/discard")
async def discard_item(
    body: DiscardItemIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    item = await session.get(models.Item, body.itemId)
    if item is None or item.character_id != char.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此物不在你行囊中")
    if item.kind == "money":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="钱财不能丢弃，可存入家中。")
    name = item.name_zh or item.name_en or ""
    attrs = dict(char.attributes or {})
    equipment = dict(attrs.get("equipment") or {})
    for slot, item_id in list(equipment.items()):
        if item_id == item.id:
            equipment.pop(slot, None)
    if equipment != (attrs.get("equipment") or {}):
        attrs["equipment"] = equipment
        attrs["equipmentStats"] = await equipment_mod.stats_for(session, equipment)
        char.attributes = attrs
    await session.delete(item)
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id,
        type="item.discarded", payload={"itemId": body.itemId, "itemName": name},
        game_seconds=gs,
    ))
    await session.commit()
    return {"itemId": body.itemId, "itemName": name, "message": ("你丢下了{}。".format(name) if body.locale != "en" else "You put down {}.".format(name)), "worldClock": clock_labels(gs)}


@router.post("/v1/items/gift")
async def gift_item(
    body: GiftItemIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await inventory.gift_item(session, char, body.itemId, body.targetCharacterId, gs)
    except ValueError as exc:
        code = str(exc)
        if code == "NO_ITEM":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此物不在你行囊中")
        if code == "NOT_CLOSE":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="只能赠予同户、同宗或盟族之人")
        if code == "REMOTE":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="对方不在当前地点，不能直接交接物品；可先写信约定。")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法赠予：{}".format(code))
    if body.locale == "en":
        result = {**result, "message": result.get("messageEn") or "Used: {}".format(result.get("itemName", ""))}
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="item", source_id=body.itemId, code="item.gift", domain="relationship", zh="你赠出了{}。这份赠礼会留在对方与自己的记忆里。".format(result.get("itemName") or ""), en="You gave an item.", severity=0.2, due_in_days=7, effects={"memory": "你赠出过一件旧物。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}


@router.post("/v1/items/use")
async def use_item(
    body: UseItemIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await inventory.use_item(session, char, body.itemId, gs)
    except ValueError as exc:
        if str(exc) == "TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚在襁褓，不能自己用物。")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此物不在你行囊中")
    if body.locale == "en":
        result = {**result, "message": result.get("messageEn") or "Used: {}".format(result.get("itemName", ""))}
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="item", source_id=body.itemId, code="item.use", domain="inner", zh="你用了{}。此物从此不再只是行囊里的东西。".format(result.get("itemName") or ""), en="You used an item.", severity=0.15, due_in_days=5, effects={"memory": "你用了一件随身物。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}
