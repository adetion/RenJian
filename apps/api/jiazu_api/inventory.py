"""P2.18 随身物品：起始物、查询、赠予。"""

from __future__ import annotations

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id
from .textfix import repair_mojibake

STARTER_ITEMS: Dict[str, List[tuple]] = {
    "pre_qin": [
        ("麻布深衣", "hemp robe", "cloth"),
        ("陶罐", "clay jar", "tool"),
        ("贝若干", "cowrie shells", "money"),
        ("竹简数片", "bamboo slips", "keepsake"),
    ],
    "han_wei": [
        ("曲裾深衣", "curved-hem robe", "cloth"),
        ("五铢钱数枚", "wu-zhu coins", "money"),
        ("木牍数片", "wooden tablets", "keepsake"),
    ],
    "tang_song": [
        ("圆领袍", "round-collar robe", "cloth"),
        ("开元通宝数文", "kaiyuan coins", "money"),
        ("纸卷数卷", "paper scrolls", "keepsake"),
    ],
    "ming_qing": [
        ("道袍", "Daoist robe", "cloth"),
        ("碎银几钱", "silver fragments", "money"),
        ("书箱", "book chest", "tool"),
    ],
    "modern": [
        ("手机", "mobile phone", "tool"),
        ("钥匙一串", "a ring of keys", "tool"),
        ("旧照片", "an old photograph", "keepsake"),
    ],
}


async def grant_starter(session: AsyncSession, char: models.Character, era_tag: str = "pre_qin") -> List[models.Item]:
    """降生/转世时发随身物（幂等：已有物品则跳过）。"""
    existing = (
        await session.execute(select(models.Item.id).where(models.Item.character_id == char.id).limit(1))
    ).scalar_one_or_none()
    if existing:
        return []
    items: List[models.Item] = []
    for name_zh, name_en, kind in STARTER_ITEMS.get(era_tag, STARTER_ITEMS["pre_qin"]):
        story = {
            "cloth": "降生时家中给的旧衣，针脚里还带着母亲手上的温度。",
            "tool": "家常器物，边缘已有磕碰；在这个时代，工具就是活路。",
            "money": "几枚贝，是家里能拿出的全部现钱；花一枚就少一枚。",
            "keepsake": "没有价钱的旧物；它记着你从哪里来。",
        }.get(kind, "一件随身旧物。")
        item = models.Item(
            id=new_id("it"),
            character_id=char.id,
            name_zh=name_zh,
            name_en=name_en,
            kind=kind,
            qty=1,
            era_tag=era_tag,
            source="starter",
            provenance="降生时家中置办" if kind != "money" else "家中最后一点现钱",
            story=story,
            condition=1.0,
        )
        session.add(item)
        items.append(item)
    await session.flush()
    return items


async def list_items(session: AsyncSession, char: models.Character) -> List[models.Item]:
    rows = (
        await session.execute(
            select(models.Item).where(models.Item.character_id == char.id).order_by(models.Item.created_at)
        )
    ).scalars()
    return list(rows)


async def gift_item(
    session: AsyncSession,
    giver: models.Character,
    item_id: str,
    target_character_id: str,
    game_seconds: int,
) -> dict:
    if float(giver.age_gy or 0.0) < 3.0:
        raise ValueError("TOO_YOUNG")
    item = await session.get(models.Item, item_id)
    if item is None or item.character_id != giver.id:
        raise ValueError("NO_ITEM")
    target = await session.get(models.Character, target_character_id)
    if target is None or target.life_state != "alive":
        raise ValueError("NO_TARGET")
    if target.location_id != giver.location_id:
        raise ValueError("REMOTE")
    same_house = bool(giver.household_id) and giver.household_id == target.household_id
    same_zong = bool(giver.zong_id) and giver.zong_id == target.zong_id
    allied = False
    if not (same_house or same_zong) and giver.zong_id and target.zong_id:
        a, b = sorted([giver.zong_id, target.zong_id])
        allied = (
            await session.execute(
                select(models.Alliance.id).where(
                    models.Alliance.zong_id_a == a,
                    models.Alliance.zong_id_b == b,
                    models.Alliance.state == "active",
                )
            )
        ).scalar_one_or_none() is not None
    if not (same_house or same_zong or allied):
        raise ValueError("NOT_CLOSE")
    meta = dict(item.meta or {})
    meta.setdefault("giftHistory", []).append(
        {"from": giver.id, "fromName": giver.name, "to": target.id, "toName": target.name, "gameSeconds": int(game_seconds)}
    )
    item.meta = meta
    item.character_id = target.id
    item.provenance = "{}所赠".format(giver.name)
    item.story = "{}把{}交给了{}。".format(giver.name, item.name_zh, target.name)
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=giver.id,
            type="family.item_gift",
            payload={"itemId": item.id, "itemName": item.name_zh, "toCharacterId": target.id, "toName": target.name},
            game_seconds=int(game_seconds),
        )
    )
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=target.id,
            type="item.received",
            payload={"itemId": item.id, "itemName": item.name_zh, "fromName": giver.name},
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {
        "itemId": item.id,
        "itemName": item.name_zh,
        "toCharacterId": target.id,
        "toName": target.name,
        "message": "你把{}赠给了{}。".format(item.name_zh, target.name),
    }


async def use_item(
    session: AsyncSession, char: models.Character, item_id: str, game_seconds: int
) -> dict:
    """使用/消耗物品（P2.20 最小效果：食物饱腹、钱财入家产、衣物/工具/信物留痕）。"""
    if float(char.age_gy or 0.0) < 3.0:
        raise ValueError("TOO_YOUNG")
    item = await session.get(models.Item, item_id)
    if item is None or item.character_id != char.id:
        raise ValueError("NO_ITEM")
    kind = (item.kind or "misc").strip()
    if float(item.condition or 1.0) <= 0.02:
        raise ValueError("BROKEN")
    attrs = dict(char.attributes or {})
    consumed = False
    if kind == "food":
        attrs["satiety"] = min(100.0, float(attrs.get("satiety") or 50.0) + 40.0)
        consumed = True
        message = "你吃了{}，腹中暖了些。".format(item.name_zh)
    elif kind == "money":
        household = await session.get(models.Household, char.household_id) if char.household_id else None
        gain = 5.0
        if household is not None:
            household.wealth_bei = round(float(household.wealth_bei or 0.0) + gain, 2)
        consumed = True
        message = "你把{}兑成了家产（+{} 贝）。".format(item.name_zh, gain)
    elif kind == "cloth":
        attrs["dressed"] = item.name_zh
        message = "你换上{}。".format(item.name_zh)
    elif kind == "tool":
        attrs["last_tool"] = item.name_zh
        message = "你摆弄了一阵{}。".format(item.name_zh)
    else:
        attrs["keepsake_used"] = item.name_zh
        await char_repo_add_memory(session, char, "你摩挲着{}：{}".format(item.name_zh, item.story or "想起一些旧事。"), game_seconds)
        message = "你摩挲着{}，想起一些旧事。".format(item.name_zh)
    char.attributes = attrs
    item.condition = round(max(0.0, float(item.condition or 1.0) - (0.05 if not consumed else 0.0)), 2)
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="item.used",
            payload={"itemId": item.id, "itemName": item.name_zh, "kind": kind, "consumed": consumed},
            game_seconds=int(game_seconds),
        )
    )
    if consumed:
        await session.delete(item)
    await session.flush()
    return {"itemId": item.id, "itemName": item.name_zh, "kind": kind, "consumed": consumed, "message": message}


async def char_repo_add_memory(session: AsyncSession, char: models.Character, summary: str, game_seconds: int) -> None:
    from .repositories import CharacterRepo

    await CharacterRepo(session).add_memory(
        character_id=char.id, soul_id=char.soul_id, summary=summary, kind="this_life", game_seconds=int(game_seconds), clarity=0.85
    )


def item_payload(item: models.Item, locale: str = "zh") -> dict:
    en = locale == "en"
    name_zh = repair_mojibake(item.name_zh)
    name_en = repair_mojibake(item.name_en)
    provenance = repair_mojibake(item.provenance)
    story = repair_mojibake(item.story)
    return {
        "itemId": item.id,
        "name": (name_en or name_zh) if en else name_zh,
        "nameEn": name_en,
        "kind": item.kind,
        "qty": int(item.qty or 1),
        "condition": round(float(item.condition or 1.0), 2),
        "conditionLabel": ("完好" if float(item.condition or 1.0) >= 0.8 else ("有损" if float(item.condition or 1.0) >= 0.35 else "将坏")) if not en else ("intact" if float(item.condition or 1.0) >= 0.8 else ("worn" if float(item.condition or 1.0) >= 0.35 else "failing")),
        "provenance": provenance,
        "story": story,
        "source": item.source,
        "meta": dict(item.meta or {}),
    }
