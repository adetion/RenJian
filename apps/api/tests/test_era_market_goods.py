"""市集货品按朝代模块切换。"""

from __future__ import annotations

from jiazu_api import market, stages


def test_every_module_has_market_goods():
    assert len(market.MODULE_GOODS) == 20
    for module in stages.MODULES:
        rows = market.goods_for("pre_qin", module[0])
        assert len(rows) >= 3
        assert all(g["name"] and g["goodsId"] for g in rows)


def test_module_goods_differ_by_period():
    zhou = {g["goodsId"] for g in market.goods_for("pre_qin", "western_zhou")}
    song = {g["goodsId"] for g in market.goods_for("tang_song", "northern_song")}
    modern = {g["goodsId"] for g in market.goods_for("modern", "republic")}
    assert "iron_plough" not in zhou
    assert "celadon" in song
    assert "matches" in modern


def test_region_specialty_only_appears_at_its_place():
    chengdu = market.goods_for("han_wei", "western_han", "wh_chengdu")
    assert any(g["name"] == "蜀锦" for g in chengdu)
    luoyang = market.goods_for("han_wei", "western_han", "wh_luoyang")
    assert all(g["name"] != "蜀锦" for g in luoyang)


def test_region_specialty_keys_exist_in_map():
    from jiazu_api import openworld_map
    for rid in market.REGION_SPECIALTY:
        assert openworld_map.get_region(rid) is not None, rid
