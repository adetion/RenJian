"""天下大事：按朝代改叫法，但不改目标/份子/结算机制。"""

from __future__ import annotations


def test_world_event_flavour_by_dynasty():
    from jiazu_api import worldevent

    river = next(t for t in worldevent.TEMPLATES if t["id"] == "riverworks")
    assert worldevent._flavor(river, "tang")["zh"] == "疏浚漕渠"
    assert worldevent._flavor(river, "ming")["zh"] == "修治黄河"
    # 未配置朝代保持原名，不误改
    assert worldevent._flavor(river, "")["zh"] == river["zh"]
    assert river["id"] == "riverworks"  # 机制字段不变


def test_module_id_derived_from_year():
    from jiazu_api import worldevent

    # 唐约公元 7—10 世纪：用 1800 年（内部记年）应落在唐
    assert worldevent._module_id_for(1800 * worldevent.GS_YEAR) == "tang"
