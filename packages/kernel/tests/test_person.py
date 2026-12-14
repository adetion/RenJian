"""人物 / 人生 / 首世之护 / 记忆轮回（03 章）单元测试。"""

from __future__ import annotations

import random

import pytest

from jiazu_kernel import balance
from jiazu_kernel.contracts import GameTime, Gender, LifeStage
from jiazu_kernel.person import (
    GAME_SECONDS_PER_YEAR,
    Character,
    Memory,
    Soul,
    age_gy,
    death_probability,
    death_roll,
    first_life_grace_active,
    innate_probability,
    keep_top_k,
    life_stage,
    retention,
    roll_innate,
    stage_bounds,
)


class SeqRng:
    """确定性测试随机源：按给定序列循环返回 ``random()``。"""

    def __init__(self, values=(0.0,)):
        self.values = [float(v) for v in values]
        self.index = 0
        self.calls = 0

    def random(self):
        value = self.values[self.index % len(self.values)]
        self.index += 1
        self.calls += 1
        return value

    def randint(self, a, b):
        if b < a:
            raise ValueError
        return a + int(self.random() * (b - a + 1))

    def choice(self, seq):
        return seq[self.randint(0, len(seq) - 1)]

    def fork(self, stream):
        return SeqRng(self.values)


def years(value):
    """游戏年 → 游戏秒。"""
    return int(round(value * GAME_SECONDS_PER_YEAR))


def make_character(**overrides):
    data = {
        "id": "C-1",
        "identity_id": "IDL-0001",
        "soul_id": "SOUL-1",
        "name": "鲁季",
        "gender": "male",
        "birth_game_seconds": 0,
        "family_id": "HH-1",
        "household_id": "HH-1",
        "attributes": {"constitution": 0.55},
        "is_first_life": True,
    }
    data.update(overrides)
    return Character(**data)


# ---------------------------------------------------------------------------
# 年龄 / 阶段
# ---------------------------------------------------------------------------


def test_age_gy_supports_seconds_and_gametime():
    assert age_gy(years(10), 0) == pytest.approx(10.0)
    assert age_gy(GameTime(years(10)), 0) == pytest.approx(10.0)
    assert age_gy(years(5), years(2)) == pytest.approx(3.0)
    assert age_gy(0, years(1)) < 0.0  # 未降生


def test_life_stage_boundaries():
    assert life_stage(-1) is LifeStage.INFANT
    assert life_stage(0) is LifeStage.INFANT
    assert life_stage(2.99) is LifeStage.INFANT
    assert life_stage(3.0) is LifeStage.CHILD
    assert life_stage(11.99) is LifeStage.CHILD
    assert life_stage(12.0) is LifeStage.YOUTH
    assert life_stage(18.0) is LifeStage.ADULT
    assert life_stage(40.0) is LifeStage.MIDDLE
    assert life_stage(55.0) is LifeStage.ELDER
    assert life_stage(120.0) is LifeStage.ELDER
    assert stage_bounds(LifeStage.CHILD) == (3.0, 12.0)


def test_character_age_stage_alive():
    character = make_character()
    assert character.age_at(years(30)) == pytest.approx(30.0)
    assert character.stage_at(years(30)) is LifeStage.ADULT
    assert character.is_alive(years(100)) is True
    assert character.die_at(years(60)) is True
    assert character.die_at(years(61)) is False  # 幂等
    assert character.is_alive(years(61)) is False


# ---------------------------------------------------------------------------
# 首世之护（03.3.6）
# ---------------------------------------------------------------------------


def test_first_life_grace_window():
    character = make_character()
    assert first_life_grace_active(character, age=0.0) is True
    assert first_life_grace_active(character, now_seconds=years(5)) is True
    assert first_life_grace_active(character, age=balance.FIRST_LIFE_GRACE_GY) is True
    assert first_life_grace_active(character, age=12.0001) is False
    assert first_life_grace_active(character, now_seconds=years(13)) is False


def test_first_life_grace_disabled_for_reincarnation_and_consumed():
    reincarnated = make_character(is_first_life=True, life_no=2)
    assert reincarnated.is_first_life is False
    assert first_life_grace_active(reincarnated, age=5) is False

    consumed = make_character(grace_consumed=True)
    assert first_life_grace_active(consumed, age=5) is False


def test_first_life_grace_requires_age_or_now():
    with pytest.raises(ValueError):
        first_life_grace_active(make_character())


# ---------------------------------------------------------------------------
# 死亡概率（03.8.1）
# ---------------------------------------------------------------------------


def test_death_probability_zero_during_first_life_grace():
    character = make_character()
    for age in (0.0, 3.0, 5.0, 11.9, 12.0):
        assert death_probability(character, age, rng=SeqRng([0.0])) == 0.0
        for cause in ("disease", "famine", "accident"):
            assert death_probability(character, age, cause=cause) == 0.0


def test_death_probability_scripted_disaster_bypasses_grace():
    character = make_character()
    probability = death_probability(character, 5.0, cause="war_massacre")
    assert probability > 0.0


def test_death_probability_positive_after_grace_and_bounded():
    character = make_character()
    assert death_probability(character, 20.0) > 0.0
    assert death_probability(character, 70.0) > death_probability(character, 20.0)
    for age in (0.5, 2.0, 6.0, 30.0, 70.0, 200.0):
        assert 0.0 <= death_probability(character, age) <= 0.95


def test_death_probability_uses_constitution():
    weak = make_character(attributes={"constitution": 0.2})
    strong = make_character(attributes={"constitution": 0.9})
    assert death_probability(weak, 50.0) > death_probability(strong, 50.0)


def test_death_roll_first_life_survives_and_adult_dies():
    baby = make_character()
    rng = SeqRng([0.0])
    assert death_roll(baby, years(5), rng) is False     # 首世之护
    assert baby.death_game_seconds is None
    assert rng.calls == 0                                # 概率为 0 时不消耗随机数

    adult = make_character(is_first_life=False, life_no=2, attributes={"constitution": 0.2})
    assert death_roll(adult, years(60), SeqRng([0.0])) is True
    assert adult.death_game_seconds == years(60)


# ---------------------------------------------------------------------------
# 快照
# ---------------------------------------------------------------------------


def test_character_snapshot_fields():
    character = make_character(attributes={"STR": 0.6, "constitution": 0.55}, titles=("士",))
    snapshot = character.snapshot(years(20), memory_brief="梦中有水")
    assert snapshot.character_id == "C-1"
    assert snapshot.identity_id == "IDL-0001"
    assert snapshot.name == "鲁季"
    assert snapshot.gender is Gender.MALE
    assert snapshot.age_gy == pytest.approx(20.0)
    assert snapshot.household_id == "HH-1"
    assert snapshot.titles == ("士",)
    assert snapshot.is_first_life is True
    assert snapshot.first_life_grace_active is False
    assert snapshot.memory_brief == "梦中有水"
    assert snapshot.soul_id == "SOUL-1"


# ---------------------------------------------------------------------------
# 淡化曲线（03.9.4）
# ---------------------------------------------------------------------------


def test_retention_curve_is_monotonic_and_normalised():
    assert retention(0.0) == pytest.approx(1.0)
    ages = [0.0, 3.0, 7.0, 12.0, 25.0, 40.0, 55.0, 80.0]
    values = [retention(age) for age in ages]
    assert all(earlier >= later for earlier, later in zip(values, values[1:]))
    assert retention(0.0, s0=0.5) == pytest.approx(0.5)
    assert retention(0.0, env_factor=0.7) == pytest.approx(0.7)
    assert retention(0.0, s0=3.0) == 1.0  # clamp
    assert 0.0 < retention(40.0) < 0.25


def test_memory_decayed_strength_and_sealed():
    memory = Memory(0.8, summary="见水", strength=0.8)
    assert memory.decayed_strength(0.0) == pytest.approx(0.8)
    assert memory.decayed_strength(40.0) < 0.2
    memory.sealed = True
    assert memory.decayed_strength(0.0) == 0.0


# ---------------------------------------------------------------------------
# 记忆整理 / 搬运（03.8.2）
# ---------------------------------------------------------------------------


def test_keep_score_orders_emotionally_weighted_memory_higher():
    plain = Memory(0.5, summary="某日下雨", strength=0.5)
    heavy = Memory(0.5, summary="母亲临终", strength=0.5, emotion_weight=1.0, unfinished=1.0)
    assert heavy.keep_score() > plain.keep_score()


def test_keep_top_k_selects_by_score_and_skips_sealed():
    memories = [
        Memory(0.5, memory_id="M%d" % i, summary="m%d" % i, strength=0.1 * i) for i in range(10)
    ]
    memories.append(Memory(1.0, memory_id="SEALED", summary="封忆", strength=1.0, sealed=True))
    chosen = keep_top_k(memories, 3)
    assert len(chosen) == 3
    assert [m.memory_id for m in chosen] == ["M9", "M8", "M7"]
    assert all(not m.sealed for m in chosen)


def test_keep_top_k_never_drops_innate():
    innate = Memory(1.0, kind="innate", memory_id="INN", summary="宿慧", strength=0.01)
    normal = Memory(1.0, memory_id="N1", summary="今生", strength=0.99)
    assert [m.memory_id for m in keep_top_k([normal, innate], 1)] == ["INN"]
    assert len(keep_top_k([normal, innate], 2)) == 2


def test_memory_rejects_unknown_kind_and_clamps_clarity():
    with pytest.raises(ValueError):
        Memory(0.5, kind="future")
    assert Memory(5.0).clarity == 1.0
    assert Memory(-1.0).clarity == 0.0


# ---------------------------------------------------------------------------
# 魂 / 宿慧（03.9.2 / 03.9.6）
# ---------------------------------------------------------------------------


def test_soul_life_no_and_keep_k():
    soul = Soul("SOUL-1")
    assert soul.life_no == 1 and soul.is_first_life is True
    assert soul.keep_k() == balance.MEMORY_KEEP_DEFAULT
    assert soul.keep_k(previous_life_span_gy=10.0) == balance.MEMORY_KEEP_SHORT_LIFE
    soul.innate_wisdom = True
    assert soul.keep_k(previous_life_span_gy=10.0) == balance.MEMORY_KEEP_INNATE


def test_soul_record_life_increments_incarnation():
    soul = Soul("SOUL-1")
    soul.record_life({"lifeNo": 1, "summaryZh": "士之子，殁于役"})
    assert soul.incarnation_count == 1
    assert soul.life_no == 2
    assert soul.is_first_life is False
    assert len(soul.lives) == 1


def test_innate_probability_caps():
    assert innate_probability(1) == pytest.approx(balance.INNATE_WISDOM_RATE)
    assert innate_probability(3) == pytest.approx(0.0075)
    assert innate_probability(3, karmic_strength=0.95) == pytest.approx(0.01125)
    assert innate_probability(10, karmic_strength=1.0) == pytest.approx(0.01125)
    assert innate_probability(10, karmic_strength=1.0) <= 0.02


def test_roll_innate_statistically_matches_half_percent():
    rng = random.Random(2026)
    trials = 100_000
    hits = sum(1 for _ in range(trials) if roll_innate(rng))
    rate = hits / trials
    assert abs(rate - balance.INNATE_WISDOM_RATE) <= 0.001, rate
