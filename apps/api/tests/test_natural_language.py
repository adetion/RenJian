"""natural_language 动作解析引擎直接测试（规则层，离线可跑）。"""

from __future__ import annotations

from jiazu_api import natural_language as nl


# ---------------------------------------------------------------------------
# _norm：归一化（去空白/标点/大小写）
# ---------------------------------------------------------------------------


def test_norm_strips_punctuation_and_whitespace() -> None:
    assert nl._norm("  看，看！？  ") == "看看"
    assert nl._norm("Look around!") == "lookaround"
    assert nl._norm("给母亲请安。") == "给母亲请安"
    assert nl._norm("") == ""
    assert nl._norm(None) == ""


# ---------------------------------------------------------------------------
# _find_alias：最长匹配优先，避免「看」吃掉「细看」
# ---------------------------------------------------------------------------


def test_find_alias_longest_wins() -> None:
    # 「细看」应命中 look_closer 而不是 look
    aid, alias = nl._find_alias("仔细看这封信")
    assert aid == "look_closer"
    assert alias == "仔细看"

    # 「观天色」应命中 watch_sky 而不是 look
    aid, _ = nl._find_alias("观天色")
    assert aid == "watch_sky"


def test_find_alias_basic_hit() -> None:
    aid, alias = nl._find_alias("我看看周围")
    assert aid == "look"
    assert alias == "看看周围"


def test_find_alias_english_word_boundary() -> None:
    # "he" 不能命中「help」等；单词边界保护
    assert nl._find_alias("he said hello") is None


def test_find_alias_no_match_returns_none() -> None:
    assert nl._find_alias("今天天气不错") is None


def test_find_alias_english_alias_matches() -> None:
    aid, alias = nl._find_alias("look around")
    assert aid == "look"
    assert alias == "look around"


# ---------------------------------------------------------------------------
# ALIASES 完整性：每个 actionId 至少一个别名；中文别名非空
# ---------------------------------------------------------------------------


def test_aliases_have_nonempty_entries() -> None:
    assert nl.ALIASES
    for aid, aliases in nl.ALIASES.items():
        assert aid
        assert aliases, aid
        for a in aliases:
            assert a.strip(), aid


def test_social_verbs_subset_of_aliases() -> None:
    assert nl.SOCIAL_VERBS <= set(nl.ALIASES.keys())
