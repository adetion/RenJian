"""纪元模块覆盖：每年主线唯一、eraTag 非空、并列政权（辽金西夏）可查、边界年不漏不叠。"""

from __future__ import annotations

from jiazu_api import stages


def test_every_year_has_a_primary_module():
    for y in range(0, 2996):
        m = stages.module_for(y)
        assert m["moduleId"], y
        assert m["startYear"] <= y <= m["endYear"], (y, m)


def test_era_tag_is_never_empty():
    allowed = {"pre_qin", "han_wei", "tang_song", "ming_qing", "modern"}
    for y in range(0, 2996):
        assert stages.module_for(y)["eraTag"] in allowed, y


def test_liao_jin_xia_reachable_as_co_module():
    for y in (2100, 2200, 2325):
        m = stages.module_for(y)
        ids = [c["moduleId"] for c in m.get("coModules", [])]
        assert "liao_jin_xia" in ids, (y, m)


def test_boundary_years_are_unambiguous():
    assert stages.module_for(841)["moduleId"] == "western_han"
    assert stages.module_for(843)["moduleId"] == "western_han"
    assert stages.module_for(1953)["moduleId"] == "tang"
    assert stages.module_for(1954)["moduleId"] == "five_dynasties"
    assert stages.module_for(2325)["moduleId"] == "southern_song"
    assert stages.module_for(2326)["moduleId"] == "yuan"
    assert stages.module_for(2690)["moduleId"] == "ming"
    assert stages.module_for(2691)["moduleId"] == "qing"


def test_current_falls_back_to_module_era_tag():
    card = stages.current(1800, "某年", "")
    assert card["eraTag"] == "tang_song"
