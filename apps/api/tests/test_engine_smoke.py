"""核心引擎与时代内容模块的直连冒烟测试（补审计 §六 的零直接测试缺口）。

覆盖 5 个此前无直接测试的引擎的纯函数（确定性、离线可跑），以及全部 era_* 时代
内容模块的导入 + 公共 API 冒烟，捕获 import 期错误与基础逻辑回归。
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from jiazu_api import history_engine, interactions, inventory, natural_language, publicevents


# ---------------------------------------------------------------------------
# interactions：动作盘 / 关系阶段
# ---------------------------------------------------------------------------

def test_interactions_action_by_id_and_label():
    a = interactions.action_by_id("greet")
    assert a is not None and a["id"] == "greet"
    assert interactions.label(a, False) == "寒暄"
    assert interactions.label(a, True) == "Greet"
    assert interactions.action_by_id("does_not_exist") is None


def test_interactions_clamp():
    assert interactions._clamp(1.5) == 1.0
    assert interactions._clamp(-0.5) == 0.0
    assert interactions._clamp(0.3) == 0.3


def test_interactions_stage():
    def rel(strength=0.0, enmity=0.0):
        return SimpleNamespace(strength=strength, enmity=enmity)

    assert interactions._stage(rel(enmity=0.6)) == "enemy"
    assert interactions._stage(rel(strength=0.7, enmity=0.1)) == "close"
    assert interactions._stage(rel(strength=0.4, enmity=0.1)) == "friend"
    assert interactions._stage(rel(strength=0.1, enmity=0.0)) == "acquainted"
    assert interactions._stage(rel(strength=0.0, enmity=0.0)) == "stranger"


# ---------------------------------------------------------------------------
# natural_language：规则解析优先
# ---------------------------------------------------------------------------

def test_natural_language_norm_strips_punct_and_space():
    assert natural_language._norm(" 环顾 四周，看看！") == "环顾四周看看"
    assert natural_language._norm("Look Around!") == "lookaround"


def test_natural_language_find_alias_longest_match():
    assert natural_language._find_alias("环顾四周") == ("look", "环顾四周")
    assert natural_language._find_alias("仔细看") == ("look_closer", "仔细看")
    assert natural_language._find_alias("去市集看看") == ("market_go", "去市集")
    assert natural_language._find_alias("look closer") == ("look_closer", "look closer")


# ---------------------------------------------------------------------------
# history_engine：天下大事 → 个人影响
# ---------------------------------------------------------------------------

def test_history_engine_in_scope():
    char = SimpleNamespace(location_id="li_feng")
    assert history_engine._in_scope(char, "all") is True
    assert history_engine._in_scope(char, "zhouyuan") is True
    assert history_engine._in_scope(SimpleNamespace(location_id="elsewhere"), "zhouyuan") is False
    assert history_engine._in_scope(SimpleNamespace(location_id="x"), "x") is True


def test_history_engine_health_get_set():
    char = SimpleNamespace(attributes={"body": {"health": 80.0}})
    assert history_engine._health(char) == 80.0
    assert history_engine._health(SimpleNamespace(attributes=None)) == 70.0
    history_engine._set_health(char, 150.0)
    assert char.attributes["body"]["health"] == 100.0
    history_engine._set_health(char, -5.0)
    assert char.attributes["body"]["health"] == 1.0
    history_engine._set_health(char, 42.56)
    assert char.attributes["body"]["health"] == 42.6


def test_history_engine_impact_text():
    ev = SimpleNamespace(title_zh="牧野之战", kind="war")
    char = SimpleNamespace(gender="male")
    assert "听说" in history_engine._impact_text(ev, char, "adult", "commoner", False, 0.0, 0.0)
    assert "征发" in history_engine._impact_text(ev, char, "adult", "commoner", True, 0.0, 0.0)


# ---------------------------------------------------------------------------
# inventory：起始物数据完整性
# ---------------------------------------------------------------------------

def test_inventory_starter_items_complete():
    assert set(inventory.STARTER_ITEMS) == {"pre_qin", "han_wei", "tang_song", "ming_qing", "modern"}
    for era, items in inventory.STARTER_ITEMS.items():
        assert items, era
        for row in items:
            assert len(row) == 3, (era, row)
            name_zh, name_en, kind = row
            assert name_zh and name_en and kind in ("cloth", "tool", "money", "keepsake")


# ---------------------------------------------------------------------------
# publicevents：阶段 / 事件类型
# ---------------------------------------------------------------------------

def test_publicevents_phase():
    assert publicevents._phase({"resolved": True})["id"] == "resolved"
    assert publicevents._phase({"fund": 0.0, "target": 10.0})["id"] == "omen"
    assert publicevents._phase({"fund": 4.0, "target": 10.0})["id"] == "outbreak"
    assert publicevents._phase({"fund": 7.0, "target": 10.0})["id"] == "response"


def test_publicevents_kind():
    def state(p=0.5, s=0.5, m=0.5):
        return SimpleNamespace(prosperity=p, security=s, mood=m)

    assert publicevents._kind(state(p=0.3)) == "famine"
    assert publicevents._kind(state(p=0.8, s=0.3)) == "bandits"
    assert publicevents._kind(state(p=0.8, s=0.8, m=0.3)) == "epidemic"
    assert publicevents._kind(state(p=0.8, s=0.8, m=0.8)) == ""


# ---------------------------------------------------------------------------
# era_*：全部时代内容模块可导入且暴露公共 API
# ---------------------------------------------------------------------------

def test_all_era_modules_import_and_expose_api():
    era_files = sorted((Path(__file__).resolve().parents[1] / "jiazu_api").glob("era_*.py"))
    assert era_files, "应至少存在若干 era_*.py 模块"
    imported = 0
    for p in era_files:
        name = p.stem
        mod = __import__("jiazu_api." + name, fromlist=["*"])
        assert any(callable(getattr(mod, fn, None)) for fn in ("audit", "for_module", "validate")), name
        imported += 1
    assert imported >= 20
