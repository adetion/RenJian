"""inventory 随身物品引擎直接测试（起始物、赠予、使用、序列化）。"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from sqlalchemy import select

from conftest import incarnate
from jiazu_api import inventory, models


# ---------------------------------------------------------------------------
# STARTER_ITEMS：五个纪元都有一组起始物
# ---------------------------------------------------------------------------


def test_starter_items_cover_all_eras() -> None:
    for era in ("pre_qin", "han_wei", "tang_song", "ming_qing", "modern"):
        assert era in inventory.STARTER_ITEMS, era
        items = inventory.STARTER_ITEMS[era]
        assert items, era
        for name_zh, name_en, kind in items:
            assert name_zh and name_en and kind


def test_starter_items_have_valid_kinds() -> None:
    for items in inventory.STARTER_ITEMS.values():
        for _, _, kind in items:
            assert kind in ("cloth", "tool", "money", "keepsake"), kind


# ---------------------------------------------------------------------------
# item_payload：序列化（zh/en、品相标签）
# ---------------------------------------------------------------------------


def _item(**kw) -> SimpleNamespace:
    base = dict(
        id="it_1", name_zh="陶罐", name_en="clay jar", kind="tool",
        qty=1, condition=1.0, provenance="降生时家中置办", story="家常器物",
        source="starter", meta={},
    )
    base.update(kw)
    return SimpleNamespace(**base)


def test_item_payload_zh() -> None:
    out = inventory.item_payload(_item(), "zh")
    assert out["name"] == "陶罐"
    assert out["conditionLabel"] == "完好"


def test_item_payload_en() -> None:
    out = inventory.item_payload(_item(), "en")
    assert out["name"] == "clay jar"
    assert out["conditionLabel"] == "intact"


def test_item_payload_condition_labels() -> None:
    assert inventory.item_payload(_item(condition=0.5), "zh")["conditionLabel"] == "有损"
    assert inventory.item_payload(_item(condition=0.2), "zh")["conditionLabel"] == "将坏"
    assert inventory.item_payload(_item(condition=0.5), "en")["conditionLabel"] == "worn"


# ---------------------------------------------------------------------------
# grant_starter：幂等 + 发满一组
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_grant_starter_idempotent(client, session) -> None:
    data = await incarnate(client, name="起始物")
    cid = data["character"]["characterId"]
    char = await session.get(models.Character, cid)
    # 清空降生时自动发的物品，验证引擎直接发放
    for it in (await session.execute(select(models.Item).where(models.Item.character_id == cid))).scalars().all():
        await session.delete(it)
    await session.flush()

    first = await inventory.grant_starter(session, char, "pre_qin")
    assert len(first) >= 3
    kinds = {it.kind for it in first}
    assert "cloth" in kinds and "money" in kinds

    # 已有物品时不再重复发
    second = await inventory.grant_starter(session, char, "pre_qin")
    assert second == []
    await session.rollback()


@pytest.mark.asyncio
async def test_grant_starter_modern_era(client, session) -> None:
    data = await incarnate(client, name="现代物")
    cid = data["character"]["characterId"]
    char = await session.get(models.Character, cid)
    for it in (await session.execute(select(models.Item).where(models.Item.character_id == cid))).scalars().all():
        await session.delete(it)
    await session.flush()

    items = await inventory.grant_starter(session, char, "modern")
    assert items
    names = {it.name_zh for it in items}
    assert "手机" in names
    await session.rollback()


# ---------------------------------------------------------------------------
# gift_item / use_item 前置校验（无需完整关系网）
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_gift_item_rejects_too_young(client, session) -> None:
    data = await incarnate(client, name="幼童", age=2.0)
    cid = data["character"]["characterId"]
    char = await session.get(models.Character, cid)
    with pytest.raises(ValueError) as e:
        await inventory.gift_item(session, char, "it_x", "ch_y", 0)
    assert "TOO_YOUNG" in str(e.value)
    await session.rollback()


@pytest.mark.asyncio
async def test_use_item_rejects_missing(client, session) -> None:
    data = await incarnate(client, name="用物者", age=20.0)
    cid = data["character"]["characterId"]
    char = await session.get(models.Character, cid)
    with pytest.raises(ValueError) as e:
        await inventory.use_item(session, char, "it_none", 0)
    assert "NO_ITEM" in str(e.value)
    await session.rollback()
