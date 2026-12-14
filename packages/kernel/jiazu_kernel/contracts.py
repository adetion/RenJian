"""《人间》内核共享契约（contracts）。

铁律：
- 本包（jiazu_kernel）是纯领域层：不得 import FastAPI / SQLAlchemy / httpx / 任何 I/O。
- 时间、随机、ID 生成一律通过参数注入（见 Clock / Rng / IdGen 协议）。
- 所有跨模块传递的结构都在本文件定义；改动需同步 docs/16 与 API 层。

时间口径（v2.2 双速率）：
- ``GameTime`` 内部只存**世界历游戏秒**（自 game_year 0 起算，int）。
- 世界历速率 ≈ 10.146 游戏日/现实小时；场景历 = 1 游戏日/现实小时。
- 任何函数若需要「现实时长」，必须显式注明是 world 还是 scene。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal, Mapping, Protocol, Sequence

# ---------------------------------------------------------------------------
# 基础枚举
# ---------------------------------------------------------------------------


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"


class Locale(str, Enum):
    ZH = "zh"
    EN = "en"


class DeviceKind(str, Enum):
    PHONE = "phone"
    TABLET = "tablet"
    DESKTOP = "desktop"
    TERMINAL = "terminal"


class IdlState(str, Enum):
    """身份登记册六态（全项目唯一口径，实现以 08.7.2 为准）。"""

    AVAILABLE = "available"
    RESERVED = "reserved"
    ACTIVE = "active"          # 含 pending_birth 子相位
    DECEASED = "deceased"
    SEALED = "sealed"
    VETOED = "vetoed"


class ClaimState(str, Enum):
    RESERVED = "reserved"
    ACTIVE = "active"
    SEALED = "sealed"


class VolumeState(str, Enum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    FAST_FORWARDING = "fast_forwarding"
    SETTLED = "settled"
    ARCHIVED = "archived"


class LifeStage(str, Enum):
    INFANT = "infant"          # 0-3
    CHILD = "child"            # 4-11
    YOUTH = "youth"            # 12-17
    ADULT = "adult"            # 18-39
    MIDDLE = "middle"          # 40-54
    ELDER = "elder"            # 55+


class IntentType(str, Enum):
    LOOK = "look"
    MOVE = "move"
    TALK = "talk"
    ASK = "ask"
    ACT = "act"
    WAIT = "wait"
    SLEEP = "sleep"
    PANEL = "panel"
    SOCIAL = "social"
    MEMORY = "memory"
    SYSTEM = "system"


class SceneKind(str, Enum):
    DAILY = "daily"
    RITUAL = "ritual"
    CONFLICT = "conflict"
    CRISIS = "crisis"
    ENCOUNTER = "encounter"     # 萍水相逢
    FAREWELL = "farewell"
    DEATH = "death"
    COURT = "court"
    MARKET = "market"
    WAR = "war"
    LETTER = "letter"
    DREAM = "dream"             # 宿忆/梦境
    FAST_FORWARD = "fast_forward"  # 岁月如流摘要
    CHRONICLE = "chronicle"


class GateName(str, Enum):
    RULE = "G1"
    KNOWLEDGE = "G2"
    CAUSAL = "G3"
    PERSONA = "G4"
    REGISTER = "G5"
    BILINGUAL = "G6"


class StrangerKind(str, Enum):
    """陌生人三类（16.3）。"""

    NPC = "npc"                     # 背景人口实时显影
    MATERIALIZED = "materialized"   # 显影池有名小人物
    PLAYER = "player"               # 真实玩家


class RelationStage(str, Enum):
    STRANGER = "stranger"
    ACQUAINTED = "acquainted"   # 相识
    FAMILIAR = "familiar"       # 熟人
    BONDED = "bonded"           # 关系人（恩义/仇怨）


class Sex(str, Enum):  # 兼容旧名
    MALE = "male"
    FEMALE = "female"


# ---------------------------------------------------------------------------
# 时间
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ClockConfig:
    """双速率时钟配置（默认值见 balance.py，可由环境变量覆盖）。"""

    life_span_gy: float = 60.0
    life_target_real_days: float = 90.0
    scene_rate_gd_per_hour: float = 1.0
    bubble_quota_real_hours: float = 6.0

    @property
    def world_rate_gd_per_hour(self) -> float:
        """世界历：游戏日 / 现实小时（寿命目标反推）。"""
        return self.life_span_gy * 365.2425 / (self.life_target_real_days * 24.0)

    @property
    def world_rate_gd_per_day(self) -> float:
        return self.world_rate_gd_per_hour * 24.0

GAME_SECONDS_PER_YEAR: int = 31_556_952  # 365.2425 * 86400


@dataclass(frozen=True, order=True)
class GameTime:
    """世界历时间点：自 game_year 0-01-01 00:00 起的游戏秒。"""

    game_seconds: int

    @property
    def game_days(self) -> float:
        return self.game_seconds / 86_400.0

    @property
    def game_year(self) -> int:
        # 整数运算，避免浮点年份在 ~62% 的年份少 1（contracts 曾用 game_days // 365.2425）。
        return self.game_seconds // GAME_SECONDS_PER_YEAR

    @property
    def day_of_year(self) -> float:
        return (self.game_seconds % GAME_SECONDS_PER_YEAR) / 86_400.0

    def plus_gd(self, gd: float) -> "GameTime":
        return GameTime(self.game_seconds + int(round(gd * 86_400)))


@dataclass(frozen=True)
class TimeDebt:
    """时间债：世界历与场景历之差（游戏日）。"""

    game_days: float
    reason: str = "scene_bubble"

    @property
    def is_empty(self) -> bool:
        return self.game_days <= 0.0001


@dataclass(frozen=True)
class TimeBudget:
    """一次会话/时泡的额度与结算结果。"""

    quota_real_hours: float
    used_real_hours: float
    debt: TimeDebt

    @property
    def remaining_real_hours(self) -> float:
        return max(0.0, self.quota_real_hours - self.used_real_hours)


# ---------------------------------------------------------------------------
# 人物 / 世界快照（只读，供叙事层使用）
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CharacterSnapshot:
    character_id: str
    identity_id: str
    name: str
    gender: Gender
    birth_game_seconds: int
    age_gy: float
    household_id: str | None
    family_id: str | None
    zong_id: str | None
    titles: tuple[str, ...] = ()
    attributes: Mapping[str, float] = field(default_factory=dict)
    is_first_life: bool = False
    first_life_grace_active: bool = False
    memory_brief: str = ""
    soul_id: str | None = None
    items: tuple[str, ...] = ()
    persona: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class LocationSnapshot:
    location_id: str
    name: str
    kind: str                     # 里/邑/市/驿/道/宫/寺...
    region_id: str | None = None
    parent_id: str | None = None
    weather: str | None = None
    season_label: str | None = None


@dataclass(frozen=True)
class WorldSnapshot:
    clock_generation: int
    game_seconds: int
    year_label: str               # 例如「成王三年」
    volume_id: str | None
    volume_state: VolumeState
    location: LocationSnapshot
    scripted_events_due: tuple[str, ...] = ()
    public_flags: Mapping[str, str] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# 陌生人与社交（16.3）
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StrangerCard:
    stranger_id: str
    kind: StrangerKind
    display_name: str | None      # 未相识前可为 None（「一个挑担的年轻人」）
    hint: str                     # 半知信息：衣着/口音/行当
    relation_stage: RelationStage = RelationStage.STRANGER
    knownness: float = 0.0        # 0..1 知道多少
    location_id: str | None = None
    can_approach: bool = True
    is_minor: bool = False


@dataclass(frozen=True)
class BoardPost:
    post_id: str
    board_id: str                 # 里门/市/驿/县衙...
    author_label: str
    text: str
    game_seconds: int
    expires_game_seconds: int | None = None
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Letter:
    letter_id: str
    from_character_id: str
    to_character_id: str | None    # None=公开张贴
    sender_label: str
    body: str
    game_seconds: int
    read: bool = False
    locale: Locale = Locale.ZH


@dataclass(frozen=True)
class RelationEdge:
    from_character_id: str
    to_character_id: str
    stage: RelationStage
    strength: float = 0.0          # 0..1
    trust: float = 0.0             # 0..1
    enmity: float = 0.0            # 0..1
    obligation: float = 0.0        # 0..1
    last_contact_game_seconds: int | None = None
    history: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# 命令 / 场景
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Command:
    request_id: str
    player_id: str
    character_id: str
    locale: Locale
    raw_text: str
    intent: IntentType | None = None
    target: str | None = None
    args: Mapping[str, Any] = field(default_factory=dict)
    device: DeviceKind | None = None


@dataclass(frozen=True)
class SceneAction:
    label: str
    command: str
    hint: str | None = None


@dataclass(frozen=True)
class Paragraph:
    text: str
    style: Literal["body", "inner", "letter", "edict", "chronicle", "dream"] = "body"


@dataclass(frozen=True)
class DialogueTurn:
    speaker: str
    text: str
    emotion: str | None = None


@dataclass(frozen=True)
class SceneBlock:
    """发给客户端的一「屏」文本。三端共用，禁止分端写叙事逻辑。"""

    scene_id: str
    chunk_seq: int
    kind: SceneKind
    locale: Locale
    time_label: str
    place_label: str
    body: tuple[Paragraph, ...] = ()
    dialogue: tuple[DialogueTurn, ...] = ()
    inner: str | None = None
    actions: tuple[SceneAction, ...] = ()
    system: tuple[str, ...] = ()
    weather: str | None = None
    fact_pack_hash: str | None = None
    meta: Mapping[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# 叙事 / 事实包 / 闸门
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Fact:
    key: str
    value: str
    kind: str = "state"           # state|event|person|place|number|memory


@dataclass(frozen=True)
class FactPack:
    """同一事实包是双语的唯一真相；中英只翻译文本层。"""

    scene_id: str
    facts: tuple[Fact, ...]
    hash: str
    locale_neutral: bool = True


@dataclass(frozen=True)
class MemoryHit:
    memory_id: str
    kind: str                     # this_life|past_life|innate
    summary: str
    clarity: float


@dataclass(frozen=True)
class SceneRequest:
    command: Command
    world: WorldSnapshot
    character: CharacterSnapshot
    locale: Locale
    kind: SceneKind
    fact_pack: FactPack | None = None
    memories: tuple[MemoryHit, ...] = ()
    nearby: tuple[StrangerCard, ...] = ()
    viewport_width_px: int = 390
    reduced_motion: bool = False
    mock: bool = False
    era_tag: str = "pre_qin"
    scripted_events: tuple = ()
    continuity: Mapping[str, object] | None = None


@dataclass(frozen=True)
class GateResult:
    gate: GateName
    passed: bool
    detail: str = ""
    hard_failure: bool = False


@dataclass(frozen=True)
class GenerationResult:
    blocks: tuple[SceneBlock, ...]
    gate_trace: tuple[GateResult, ...] = ()
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_cny: float = 0.0
    fallback_used: bool = False


# ---------------------------------------------------------------------------
# 依赖注入协议
# ---------------------------------------------------------------------------


class Rng(Protocol):
    def random(self) -> float: ...
    def randint(self, a: int, b: int) -> int: ...
    def choice(self, seq: Sequence[Any]) -> Any: ...
    def fork(self, stream: str) -> "Rng": ...


class IdGen(Protocol):
    def new_id(self, prefix: str) -> str: ...


class Narrator(Protocol):
    async def generate(self, req: SceneRequest) -> GenerationResult: ...


class LlmClient(Protocol):
    async def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.8,
        max_tokens: int = 1200,
        stream: bool = False,
    ) -> str: ...
