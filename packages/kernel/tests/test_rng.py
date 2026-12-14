"""rng.py 回归测试：可复现、可 fork、跨进程稳定。

核心契约（docs/16 §6）：同 seed 序列必一致；不同 seed 必不同；fork 子流互相独立；
重放（固定 seed）必须逐位重现，因此这里同时钉死若干「黄金值」。
"""

from __future__ import annotations

import pytest

from jiazu_kernel.rng import DeterministicRng, seed_from_text


# --- 固定种子 / 固定文本的黄金值（算法回归；跨平台应逐位一致） ---------------
GOLDEN_RANDOMS_SEED42 = [
    0.08386297105988216,
    0.3789802506626686,
    0.6800434110281394,
    0.9246929453253876,
    0.9918039142821028,
]
GOLDEN_RANDINTS_SEED42 = [10, 48, 87, 98, 92, 97, 74, 87]
GOLDEN_CHOICES_SEED42 = ["a", "b", "c", "d", "d", "d", "c", "d"]
GOLDEN_SEED_TEXT = {
    "hello": 3238736544897475342,
    "world": 5219289759600458575,
    "成王三年": 15582897266400074595,
}


def _randoms(rng: DeterministicRng, n: int) -> list:
    return [rng.random() for _ in range(n)]


# ---------------------------------------------------------------------------
# 复现性
# ---------------------------------------------------------------------------


def test_same_seed_same_sequence() -> None:
    a = DeterministicRng.from_seed(42)
    b = DeterministicRng.from_seed(42)
    assert _randoms(a, 100) == _randoms(b, 100)


def test_golden_sequence_seed42() -> None:
    """算法规格回归：xoshiro256** + splitmix64 播种的输出不得漂移。"""
    assert _randoms(DeterministicRng.from_seed(42), 5) == GOLDEN_RANDOMS_SEED42
    rng = DeterministicRng.from_seed(42)
    assert [rng.randint(0, 99) for _ in range(8)] == GOLDEN_RANDINTS_SEED42


def test_different_seed_different_sequence() -> None:
    assert _randoms(DeterministicRng.from_seed(1), 20) != _randoms(
        DeterministicRng.from_seed(2), 20
    )
    # 相邻种子（splitmix64 播种的意义）
    assert _randoms(DeterministicRng.from_seed(0), 5) != _randoms(
        DeterministicRng.from_seed(1), 5
    )


def test_seed_normalized_to_64_bit() -> None:
    """负种子 / 超 64 位种子都可接受，且按 64 位截断归一。"""
    assert _randoms(DeterministicRng.from_seed(-1), 5) == _randoms(
        DeterministicRng.from_seed((1 << 64) - 1), 5
    )
    assert _randoms(DeterministicRng.from_seed(1 << 64), 5) == _randoms(
        DeterministicRng.from_seed(0), 5
    )


def test_from_seed_accepts_text() -> None:
    assert _randoms(DeterministicRng.from_seed("成王三年"), 5) == _randoms(
        DeterministicRng.from_seed(seed_from_text("成王三年")), 5
    )


def test_seed_from_text_is_stable() -> None:
    for text, expected in GOLDEN_SEED_TEXT.items():
        assert seed_from_text(text) == expected
    assert seed_from_text("") == seed_from_text("")
    assert seed_from_text("甲") != seed_from_text("乙")
    with pytest.raises(TypeError):
        seed_from_text(42)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# fork
# ---------------------------------------------------------------------------


def test_fork_same_stream_is_reproducible() -> None:
    a = DeterministicRng.from_seed(7).fork("world")
    b = DeterministicRng.from_seed(7).fork("world")
    assert _randoms(a, 50) == _randoms(b, 50)


def test_fork_independent_of_parent_draw_position() -> None:
    """命名流：父 RNG 已经抽了多少次，不影响同 stream 的子流。"""
    parent = DeterministicRng.from_seed(7)
    for _ in range(17):
        parent.random()
    child = parent.fork("world")
    fresh = DeterministicRng.from_seed(7).fork("world")
    assert _randoms(child, 20) == _randoms(fresh, 20)


def test_fork_does_not_consume_parent() -> None:
    parent = DeterministicRng.from_seed(9)
    parent.fork("life")
    after_fork = _randoms(parent, 20)
    fresh = _randoms(DeterministicRng.from_seed(9), 20)
    assert after_fork == fresh


def test_fork_does_not_share_state() -> None:
    """子流与父流互不影响：任意一方抽数不改变另一方。"""
    parent = DeterministicRng.from_seed(11)
    child = parent.fork("a")
    child_first = _randoms(child, 10)
    _randoms(parent, 100)  # 父流狂抽
    child_next = _randoms(child, 10)  # 子流继续自己的序列
    assert child_next != child_first
    # 重新派生同一子流，确认与父流抽数无关
    again = DeterministicRng.from_seed(11).fork("a")
    assert _randoms(again, 20) == child_first + child_next


def test_fork_different_streams_diverge() -> None:
    root = DeterministicRng.from_seed(13)
    assert _randoms(root.fork("world"), 10) != _randoms(root.fork("narrative"), 10)


def test_fork_nested_paths_diverge() -> None:
    root = DeterministicRng.from_seed(13)
    assert _randoms(root.fork("a").fork("b"), 10) != _randoms(
        root.fork("b").fork("a"), 10
    )


def test_fork_empty_stream_rejected() -> None:
    with pytest.raises(ValueError):
        DeterministicRng.from_seed(1).fork("")
    with pytest.raises(TypeError):
        DeterministicRng.from_seed(1).fork(123)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 分布 / 边界
# ---------------------------------------------------------------------------


def test_random_in_unit_interval() -> None:
    rng = DeterministicRng.from_seed(5)
    values = _randoms(rng, 5000)
    assert all(0.0 <= v < 1.0 for v in values)
    assert len(set(values)) > 4000  # 不应大量重复


def test_randint_inclusive_bounds_and_coverage() -> None:
    rng = DeterministicRng.from_seed(3)
    values = [rng.randint(3, 7) for _ in range(500)]
    assert min(values) == 3
    assert max(values) == 7
    assert set(values) == {3, 4, 5, 6, 7}


def test_randint_negative_range() -> None:
    rng = DeterministicRng.from_seed(4)
    values = [rng.randint(-5, 2) for _ in range(500)]
    assert min(values) == -5
    assert max(values) == 2


def test_randint_single_value_range() -> None:
    rng = DeterministicRng.from_seed(4)
    assert [rng.randint(9, 9) for _ in range(5)] == [9] * 5
    with pytest.raises(ValueError):
        rng.randint(5, 1)
    with pytest.raises(TypeError):
        rng.randint("a", 1)  # type: ignore[arg-type]


def test_choice_and_empty() -> None:
    rng = DeterministicRng.from_seed(3)
    picks = [rng.choice(["a", "b", "c", "d"]) for _ in range(200)]
    assert set(picks) == {"a", "b", "c", "d"}
    with pytest.raises(IndexError):
        rng.choice([])


def test_choice_golden_sequence() -> None:
    rng = DeterministicRng.from_seed(42)
    assert [rng.choice(["a", "b", "c", "d"]) for _ in range(8)] == GOLDEN_CHOICES_SEED42


def test_shuffle_is_permutation_and_deterministic() -> None:
    base = list(range(20))
    a = list(base)
    b = list(base)
    DeterministicRng.from_seed(21).shuffle(a)
    DeterministicRng.from_seed(21).shuffle(b)
    assert a == b
    assert sorted(a) == base
    assert a != base


def test_shuffle_empty_and_singleton() -> None:
    empty: list = []
    DeterministicRng.from_seed(1).shuffle(empty)
    assert empty == []
    one = [1]
    DeterministicRng.from_seed(1).shuffle(one)
    assert one == [1]


def test_uniform_and_gauss_statistics() -> None:
    rng = DeterministicRng.from_seed(1)
    us = [rng.uniform(-2.0, 3.0) for _ in range(5000)]
    assert min(us) >= -2.0
    assert max(us) < 3.0

    rng = DeterministicRng.from_seed(1)
    samples = [rng.gauss(10.0, 2.0) for _ in range(20000)]
    mean = sum(samples) / len(samples)
    std = (sum((x - mean) ** 2 for x in samples) / len(samples)) ** 0.5
    assert mean == pytest.approx(10.0, abs=0.1)
    assert std == pytest.approx(2.0, abs=0.1)


def test_gauss_is_reproducible() -> None:
    rng_a = DeterministicRng.from_seed(2)
    rng_b = DeterministicRng.from_seed(2)
    assert [rng_a.gauss() for _ in range(20)] == [rng_b.gauss() for _ in range(20)]


def test_getrandbits() -> None:
    rng = DeterministicRng.from_seed(42)
    assert rng.getrandbits(0) == 0
    assert [rng.getrandbits(16) for _ in range(5)] == [5496, 24836, 44567, 60600, 64998]
    widths = {16, 53, 64, 70, 128}
    rng = DeterministicRng.from_seed(6)
    for width in sorted(widths):
        value = rng.getrandbits(width)
        assert 0 <= value < (1 << width)
    with pytest.raises(ValueError):
        rng.getrandbits(-1)


# ---------------------------------------------------------------------------
# 协议 / 禁止事项
# ---------------------------------------------------------------------------


def test_implements_contracts_rng_surface() -> None:
    """contracts.Rng 协议要求 random / randint / choice / fork 全部具备。"""
    rng = DeterministicRng.from_seed(1)
    for name in ("random", "randint", "choice", "fork"):
        assert callable(getattr(rng, name))


def test_no_stdlib_random_dependency() -> None:
    """不用标准库 random（其算法不保证跨版本稳定），也不用内置 hash。"""
    import jiazu_kernel.rng as rng_module

    source = open(rng_module.__file__, "r", encoding="utf-8").read()
    assert "import random" not in source
    assert "from random" not in source
    assert "from random import" not in source
