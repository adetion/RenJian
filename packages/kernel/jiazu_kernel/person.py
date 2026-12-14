"""人物与人生：年龄 / 人生阶段 / 首世之护 / 死亡概率 / 魂与记忆。

权威口径：
- ``docs/03-人物与人生系统.md`` §03.2.11（memory）、§03.3.6（首世之护）、
  §03.8.2（记忆整理 keepScore）、§03.9（记忆与轮回 / 宿慧 0.5%）、§03.11（数值表）。
- 时间一律为**世界历**游戏秒（``GameTime.game_seconds``）；本模块不 import clock.py，
  只做纯换算，避免双时钟混用。

本模块纯领域、无 I/O；随机一律通过注入的 ``contracts.Rng``。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from . import balance
from .contracts import CharacterSnapshot, GameTime, Gender, LifeStage, Rng

#: 一游戏年的游戏秒（与 contracts.GameTime 口径一致）。
GAME_SECONDS_PER_YEAR = 365.2425 * 86_400.0
GAME_SECONDS_PER_DAY = 86_400.0

#: 记忆种类（03.2.11）：今生 / 宿世之忆 / 宿慧。
MEMORY_KINDS: Tuple[str, ...] = ("this_life", "past_life", "innate")

#: 记忆表达形式（03.9.5 时代认知滤镜）：越清晰越接近「说破」。
MEMORY_EXPRESSION_FORMS: Tuple[str, ...] = ("dream", "intuition", "deja_vu", "fragment", "clear")

#: 首世之护免疫的死因（03.3.6）：只有随机疾病/饥荒/意外被免疫。
RANDOM_DEATH_CAUSES: Tuple[str, ...] = (
    "disease",
    "random_disease",
    "famine",
    "random_famine",
    "accident",
    "random_accident",
    "random",
)

#: 首世之护**不**免疫的死因（史实灾异 / 战争 / 族诛 / 处决）。
SCRIPTED_DEATH_CAUSES: Tuple[str, ...] = (
    "scripted",
    "scripted_disaster",
    "war_massacre",
    "family_execution",
    "execution",
)

#: 记忆整理参数（03.8.2）。
KEEP_K_DEFAULT = balance.MEMORY_KEEP_DEFAULT
KEEP_K_INNATE = balance.MEMORY_KEEP_INNATE
KEEP_K_SHORT_LIFE = balance.MEMORY_KEEP_SHORT_LIFE


# ---------------------------------------------------------------------------
# 基础换算
# ---------------------------------------------------------------------------


def _to_game_seconds(value: Any) -> float:
    if isinstance(value, GameTime):
        return float(value.game_seconds)
    return float(value)


def age_gy(now_seconds: Any, birth_game_seconds: Any) -> float:
    """游戏年龄（游戏年，世界历）；未到出生时刻返回负数（未降生）。"""
    return (_to_game_seconds(now_seconds) - _to_game_seconds(birth_game_seconds)) / GAME_SECONDS_PER_YEAR


def life_stage(age: float) -> LifeStage:
    """按 ``balance.STAGE_BOUNDS_GY`` 判定人生阶段（左闭右开；§03.3.2）。"""
    value = float(age)
    if value < 0:
        return LifeStage.INFANT
    for stage in (
        LifeStage.INFANT,
        LifeStage.CHILD,
        LifeStage.YOUTH,
        LifeStage.ADULT,
        LifeStage.MIDDLE,
        LifeStage.ELDER,
    ):
        _, high = stage_bounds(stage)
        if value < high:
            return stage
    return LifeStage.ELDER


def stage_bounds(stage: LifeStage) -> Tuple[float, float]:
    bounds = balance.STAGE_BOUNDS_GY[stage.value]
    return (float(bounds[0]), float(bounds[1]))


def _normalise_gender(value: Any) -> str:
    if isinstance(value, Gender):
        return value.value
    raw = str(value).strip().lower()
    if raw in ("m", "male", "男"):
        return Gender.MALE.value
    if raw in ("f", "female", "女"):
        return Gender.FEMALE.value
    raise ValueError("非法性别：{!r}".format(value))


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


# ---------------------------------------------------------------------------
# 人物
# ---------------------------------------------------------------------------


@dataclass
class Character:
    """人物（角色卡内存镜像）。字段对齐 ``contracts.CharacterSnapshot`` 的超集。"""

    id: str
    identity_id: str
    soul_id: Optional[str] = None
    name: str = ""
    gender: str = "male"
    birth_game_seconds: int = 0
    death_game_seconds: Optional[int] = None
    family_id: Optional[str] = None
    household_id: Optional[str] = None
    attributes: Dict[str, float] = field(default_factory=dict)
    is_first_life: bool = True
    # v2.0 / 04 章：宗法归属与前世世数
    zong_id: Optional[str] = None
    life_no: int = 1
    titles: Tuple[str, ...] = ()
    grace_consumed: bool = False

    def __post_init__(self) -> None:
        self.id = str(self.id)
        self.identity_id = str(self.identity_id)
        self.name = str(self.name or "")
        self.gender = _normalise_gender(self.gender)
        self.birth_game_seconds = int(self.birth_game_seconds)
        if self.death_game_seconds is not None:
            self.death_game_seconds = int(self.death_game_seconds)
        if self.soul_id is not None:
            self.soul_id = str(self.soul_id)
        self.life_no = int(self.life_no)
        if self.life_no != 1:
            # 只有首世享有首世之护（03.3.6）。
            self.is_first_life = False
        self.attributes = {str(k): float(v) for k, v in dict(self.attributes or {}).items()}
        self.titles = tuple(str(t) for t in self.titles or ())

    # -- 时间 / 生命 ------------------------------------------------------

    def age_at(self, now_seconds: Any) -> float:
        """世界历年龄（游戏年）。"""
        return age_gy(now_seconds, self.birth_game_seconds)

    def is_alive(self, now_seconds: Any) -> bool:
        if self.death_game_seconds is None:
            return True
        return _to_game_seconds(now_seconds) < float(self.death_game_seconds)

    def stage_at(self, now_seconds: Any) -> LifeStage:
        return life_stage(self.age_at(now_seconds))

    def grace_active(self, now_seconds: Any) -> bool:
        return first_life_grace_active(self, now_seconds=now_seconds)

    def die_at(self, now_seconds: Any) -> bool:
        """标记死亡（幂等）；返回本次是否真的由生转死。"""
        if self.death_game_seconds is not None:
            return False
        self.death_game_seconds = int(_to_game_seconds(now_seconds))
        return True

    # -- 叙事层快照 -------------------------------------------------------

    def snapshot(
        self,
        now_seconds: Any,
        *,
        memory_brief: str = "",
        titles: Optional[Sequence[str]] = None,
    ) -> CharacterSnapshot:
        """构造 ``contracts.CharacterSnapshot``（只读，供叙事层使用）。"""
        age = self.age_at(now_seconds)
        return CharacterSnapshot(
            character_id=self.id,
            identity_id=self.identity_id,
            name=self.name,
            gender=Gender(self.gender),
            birth_game_seconds=self.birth_game_seconds,
            age_gy=age,
            household_id=self.household_id,
            family_id=self.family_id,
            zong_id=self.zong_id,
            titles=tuple(titles) if titles is not None else self.titles,
            attributes=dict(self.attributes),
            is_first_life=self.is_first_life,
            first_life_grace_active=first_life_grace_active(self, age=age),
            memory_brief=memory_brief,
            soul_id=self.soul_id,
        )


# ---------------------------------------------------------------------------
# 首世之护（03.3.6）
# ---------------------------------------------------------------------------


def first_life_grace_active(
    character: Character,
    age: Optional[float] = None,
    now_seconds: Any = None,
) -> bool:
    """首世之护是否生效：`life_no == 1` 且年龄 ≤ 12 游戏岁（C4）。

    需要给出 ``age`` 或 ``now_seconds`` 之一；``grace_consumed`` 后提前终止。
    """
    if not character.is_first_life or character.grace_consumed:
        return False
    if age is None:
        if now_seconds is None:
            raise ValueError("first_life_grace_active 需要 age 或 now_seconds")
        age = age_gy(now_seconds, character.birth_game_seconds)
    return 0.0 <= float(age) <= balance.FIRST_LIFE_GRACE_GY


# ---------------------------------------------------------------------------
# 死亡概率（03.8.1 / balance 简化表）
# ---------------------------------------------------------------------------


def _base_annual_death_probability(age: float) -> float:
    """分年龄段的年死亡概率基线（由 balance 常量摊平成「每年」）。"""
    value = float(age)
    if value < 0:
        return 0.0
    infant = float(balance.MORTALITY_INFANT)          # 0–3 岁累计
    child = float(balance.MORTALITY_CHILD)            # 3–12 岁累计
    adult = float(balance.MORTALITY_ADULT_PER_GY)     # 成年后每年
    if value < 1.0:
        # 把婴幼儿累计死亡率摊到 0–3 三个游戏年。
        return 1.0 - (1.0 - infant) ** (1.0 / 3.0)
    if value < 3.0:
        return 1.0 - (1.0 - infant) ** (1.0 / 3.0)
    if value < float(balance.FIRST_LIFE_GRACE_GY):
        return 1.0 - (1.0 - child) ** (1.0 / 9.0)
    if value < 40.0:
        return adult
    # Gompertz 式加速：40 岁后每年 +5%，55 岁后再 +10%。
    ramp = 1.0 + (value - 40.0) * 0.05
    if value >= 55.0:
        ramp *= 1.0 + (value - 55.0) * 0.10
    return adult * ramp


def death_probability(
    character: Character,
    age: float,
    rng: Optional[Rng] = None,
    cause: str = "random",
) -> float:
    """本游戏年的死亡概率 ∈ [0, 0.95]（03.8.1 的简化实现）。

    - 首世之护：``cause`` 为随机死因且 age ≤ 12 → **0.0**（C4）；
      剧本级灾难（``SCRIPTED_DEATH_CAUSES``）不受护。
    - 体质（``attributes['constitution']``）调整基线。
    - 传入 ``rng`` 时叠加 ±10% 的年景扰动（不传则返回纯基线）。
    """
    value = float(age)
    if value < 0:
        return 0.0
    normalised_cause = str(cause or "random").strip().lower()
    if (
        normalised_cause in RANDOM_DEATH_CAUSES
        and first_life_grace_active(character, age=value)
    ):
        return 0.0
    base = _base_annual_death_probability(value)
    constitution = _clamp(float(character.attributes.get("constitution", 0.55)), 0.05, 0.98)
    health_factor = _clamp(1.6 - 1.2 * constitution, 0.4, 1.8)
    probability = base * health_factor
    if rng is not None:
        # 年景 / 个体厄运的小幅扰动：只影响当次结算，不改变长期均值。
        probability *= 0.9 + 0.2 * float(rng.random())
    return _clamp(probability, 0.0, 0.95)


def death_roll(
    character: Character,
    now_seconds: Any,
    rng: Rng,
    cause: str = "random",
) -> bool:
    """掷一次年度死亡判定；命中则写 ``death_game_seconds``（唯一死亡入口的简化版）。"""
    if not character.is_alive(now_seconds):
        return False
    age = character.age_at(now_seconds)
    probability = death_probability(character, age, rng=rng, cause=cause)
    if probability <= 0.0:
        return False
    if float(rng.random()) < probability:
        character.die_at(now_seconds)
        return True
    return False


# ---------------------------------------------------------------------------
# 魂 / 记忆
# ---------------------------------------------------------------------------


@dataclass
class Soul:
    """魂（玩家侧私产，不属于世界状态；03.9.2）。"""

    soul_id: str
    incarnation_count: int = 0
    innate_wisdom: bool = False
    memory_retention: float = 1.0
    lives: List[Dict[str, Any]] = field(default_factory=list)
    sealed_memory_ids: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.soul_id = str(self.soul_id)
        self.incarnation_count = int(self.incarnation_count)
        self.memory_retention = float(self.memory_retention)
        self.lives = list(self.lives or [])
        self.sealed_memory_ids = [str(m) for m in self.sealed_memory_ids or []]

    @property
    def life_no(self) -> int:
        """当前世的编号（首世 = 1）。"""
        return self.incarnation_count + 1

    @property
    def is_first_life(self) -> bool:
        return self.incarnation_count == 0

    def keep_k(self, previous_life_span_gy: Optional[float] = None) -> int:
        """本世应搬运的记忆条数 K（03.8.2：普通 8 / 宿慧 16 / 短命 5）。"""
        if self.innate_wisdom:
            return KEEP_K_INNATE
        if previous_life_span_gy is not None and float(previous_life_span_gy) <= 15.0:
            return KEEP_K_SHORT_LIFE
        return KEEP_K_DEFAULT

    def record_life(self, life: Dict[str, Any]) -> None:
        """死亡结算时登记一世（lives[] 史册索引）。"""
        self.lives.append(dict(life))
        self.incarnation_count = max(self.incarnation_count, len(self.lives))


@dataclass
class Memory:
    """记忆条目（03.2.11 memory.entries 的内存镜像）。"""

    clarity: float
    kind: str = "this_life"
    summary: str = ""
    sealed: bool = False
    memory_id: str = ""
    strength: float = 1.0
    source_life_no: Optional[int] = None
    content_type: str = "event"
    expression_form: str = "clear"
    trigger: Tuple[str, ...] = ()
    recall_count: int = 0
    acquired_at_gs: Optional[int] = None
    last_recalled_gs: Optional[int] = None
    emotion_weight: float = 0.0
    unfinished: float = 0.0
    causal: float = 0.0

    def __post_init__(self) -> None:
        kind = str(self.kind or "this_life").strip().lower()
        if kind not in MEMORY_KINDS:
            raise ValueError("非法记忆种类：{!r}（应为 {}）".format(self.kind, "/".join(MEMORY_KINDS)))
        self.kind = kind
        self.clarity = _clamp(float(self.clarity), 0.0, 1.0)
        self.strength = _clamp(float(self.strength), 0.0, 1.0)
        self.summary = str(self.summary or "")
        self.sealed = bool(self.sealed)
        self.memory_id = str(self.memory_id or "")
        if self.source_life_no is not None:
            self.source_life_no = int(self.source_life_no)
        self.content_type = str(self.content_type or "event")
        self.expression_form = str(self.expression_form or "clear")
        self.trigger = tuple(str(t) for t in self.trigger or ())
        self.recall_count = int(self.recall_count)
        self.emotion_weight = _clamp(float(self.emotion_weight), 0.0, 1.0)
        self.unfinished = _clamp(float(self.unfinished), 0.0, 1.0)
        self.causal = _clamp(float(self.causal), 0.0, 1.0)

    @property
    def is_innate(self) -> bool:
        return self.kind == "innate"

    def decayed_strength(self, age: float, env_factor: float = 1.0) -> float:
        """按当前游戏年龄淡化后的强度；封忆恒为 0（03.9.4）。"""
        if self.sealed:
            return 0.0
        return retention(age, s0=self.strength, env_factor=env_factor)

    def keep_score(self) -> float:
        """记忆整理评分（03.8.2 keepScore）：决定带走什么、放下什么。"""
        recall_norm = min(1.0, self.recall_count / 5.0)
        return (
            0.35 * self.strength
            + 0.25 * self.emotion_weight
            + 0.20 * self.unfinished
            + 0.12 * self.causal
            + 0.08 * recall_norm
        )


def retention(age: float, s0: float = 1.0, env_factor: float = 1.0) -> float:
    """记忆淡化曲线（03.9.4）：``s0 * (0.55*e^(-age/12) + 0.45*e^(-age/40)) * env_factor``。

    ``age`` 为游戏年；返回 [0, 1]，随年龄单调递减。
    （55+ 的「回光」是**事件**而非曲线本身，由叙事层另行叠加，不在此函数内。）
    """
    value = max(0.0, float(age))
    curve = 0.55 * math.exp(-value / 12.0) + 0.45 * math.exp(-value / 40.0)
    return _clamp(float(s0) * curve * float(env_factor), 0.0, 1.0)


def keep_top_k(memories: Iterable[Memory], k: int) -> List[Memory]:
    """按 keepScore 保留 top-K；``innate`` 永久锚点必留（03.8.2）。

    - 封忆（``sealed``）条目不参与搬运。
    - innate 优先占位；若 innate 数量超过 K，则 innate 全留（不得清空宿慧）。
    """
    items = [m for m in memories if isinstance(m, Memory)]
    keep_count = int(k)
    if keep_count < 0:
        keep_count = 0
    innate = [m for m in items if m.is_innate and not m.sealed]
    others = [(index, m) for index, m in enumerate(items) if not m.is_innate and not m.sealed]
    others.sort(key=lambda pair: (-pair[1].keep_score(), pair[0]))
    slots = max(0, keep_count - len(innate))
    selected = list(innate) + [memory for _, memory in others[:slots]]
    # 输出顺序：宿慧在前，其余按 keepScore 降序（确定性）。
    selected.sort(key=lambda m: (0 if m.is_innate else 1, -m.keep_score(), m.memory_id))
    return selected


# ---------------------------------------------------------------------------
# 宿慧（03.9.6）
# ---------------------------------------------------------------------------


def innate_probability(life_no: int = 1, karmic_strength: float = 0.0) -> float:
    """宿慧概率：基础 0.5%，第 3 世起 ×1.5，上一世缘法 > 0.9 再 ×1.5，上限 2%。"""
    probability = float(balance.INNATE_WISDOM_RATE)
    if int(life_no) >= 3:
        probability *= 1.5
    if float(karmic_strength) > 0.9:
        probability *= 1.5
    return min(probability, 0.02)


def roll_innate(
    rng: Rng,
    *,
    life_no: int = 1,
    karmic_strength: float = 0.0,
) -> bool:
    """降生时一次性掷宿慧（默认 0.5%）。首世无前世，传入 life_no=1 时按基础率判定。"""
    return float(rng.random()) < innate_probability(life_no=life_no, karmic_strength=karmic_strength)


__all__ = [
    "Character",
    "GAME_SECONDS_PER_DAY",
    "GAME_SECONDS_PER_YEAR",
    "KEEP_K_DEFAULT",
    "KEEP_K_INNATE",
    "KEEP_K_SHORT_LIFE",
    "MEMORY_EXPRESSION_FORMS",
    "MEMORY_KINDS",
    "Memory",
    "RANDOM_DEATH_CAUSES",
    "SCRIPTED_DEATH_CAUSES",
    "Soul",
    "age_gy",
    "death_probability",
    "death_roll",
    "first_life_grace_active",
    "innate_probability",
    "keep_top_k",
    "life_stage",
    "retention",
    "roll_innate",
    "stage_bounds",
]
