"""世界状态：世界钟 / 卷（Volume）/ 刚性史实事件（ScriptedEvent）。

权威口径：
- ``docs/16`` §2（双速率世界钟：世界历 ≈10.146 游戏日/现实小时）。
- ``docs/02`` §02.6（卷 Volume 与岁月如流状态机）、``docs/01`` §01.7（刚性史实年表，C6）。
- 历史刚性（C6）：史实事件**到点必发、不可改写**；玩家只能改变个人/家族的微观命运。
- 时间换算不 import clock.py：``advance_world`` 接受可注入的 clock（duck-typed），
  未注入时用 ``balance.WORLD_RATE_GD_PER_HOUR`` 直算世界历（世界历是唯一权威）。

本模块纯领域、无 I/O。
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from . import balance
from .contracts import GameTime, LocationSnapshot, VolumeState, WorldSnapshot

GAME_SECONDS_PER_YEAR = 365.2425 * 86_400.0
GAME_SECONDS_PER_DAY = 86_400.0


class WorldError(Exception):
    """世界状态错误（错误码前缀 ``JZ-WLD-``）。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__("[{}] {}".format(code, message))
        self.code = code
        self.message = message


def _as_volume_state(value: Any) -> VolumeState:
    if isinstance(value, VolumeState):
        return value
    try:
        return VolumeState(str(value).strip().lower())
    except ValueError:
        raise WorldError("JZ-WLD-010", "非法卷状态：{!r}".format(value)) from None


def _as_seconds(value: Any) -> int:
    if isinstance(value, GameTime):
        return int(value.game_seconds)
    return int(value)


# ---------------------------------------------------------------------------
# 卷
# ---------------------------------------------------------------------------


@dataclass
class Volume:
    """一个「卷」：4–8 游戏年的可玩窗口（C13 / 02.6.1）。"""

    id: str
    name: str
    start_gy: float
    end_gy: float
    state: VolumeState = VolumeState.SCHEDULED
    theme: str = ""

    def __post_init__(self) -> None:
        self.id = str(self.id or "").strip()
        if not self.id:
            raise WorldError("JZ-WLD-011", "卷 id 不能为空")
        self.name = str(self.name or "").strip()
        self.start_gy = float(self.start_gy)
        self.end_gy = float(self.end_gy)
        if self.end_gy < self.start_gy:
            raise WorldError(
                "JZ-WLD-012",
                "卷 {} 的 end_gy({}) 早于 start_gy({})".format(self.id, self.end_gy, self.start_gy),
            )
        self.state = _as_volume_state(self.state)
        self.theme = str(self.theme or "")

    @property
    def volume_id(self) -> str:
        return self.id

    @property
    def label(self) -> str:
        return "{} {}".format(self.id, self.name).strip()

    @property
    def length_years(self) -> float:
        """卷跨度（游戏年）。"""
        return self.end_gy - self.start_gy

    def contains_year(self, game_year: float) -> bool:
        """game_year 是否落在本卷内（**两端闭区间**：V01 = gy 0–7 共 8 年）。"""
        return self.start_gy <= float(game_year) <= self.end_gy

    def copy(self) -> "Volume":
        return replace(self)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "volume_id": self.id,
            "name": self.name,
            "start_game_year": self.start_gy,
            "end_game_year": self.end_gy,
            "state": self.state.value,
            "theme": self.theme,
        }


#: 卷模板（``docs/16`` P0 开局三卷）。状态仅作模板；世界内请用 ``volume_by_id`` 取副本。
VOLUME_V01 = Volume(
    id="V01",
    name="武王克商与周公摄政",
    start_gy=0.0,
    end_gy=7.0,
    state=VolumeState.LIVE,
    theme="克商·三监·东征",
)
VOLUME_V02 = Volume(
    id="V02",
    name="成康之世",
    start_gy=8.0,
    end_gy=15.0,
    state=VolumeState.SCHEDULED,
    theme="营成周·制礼作乐·成康之治",
)
VOLUME_V03 = Volume(
    id="V03",
    name="平王东迁",
    start_gy=275.0,
    end_gy=282.0,
    state=VolumeState.SCHEDULED,
    theme="幽王·犬戎·东迁",
)

VOLUME_TEMPLATES: Dict[str, Volume] = {
    VOLUME_V01.id: VOLUME_V01,
    VOLUME_V02.id: VOLUME_V02,
    VOLUME_V03.id: VOLUME_V03,
}
OPENING_VOLUME_IDS: Tuple[str, ...] = (VOLUME_V01.id, VOLUME_V02.id, VOLUME_V03.id)


def volume_by_id(volume_id: str) -> Volume:
    """按 id 取一份**可安全修改**的卷副本（模板本身不被污染）。"""
    template = VOLUME_TEMPLATES.get(str(volume_id))
    if template is None:
        raise WorldError("JZ-WLD-404", "卷不存在：{}".format(volume_id))
    return template.copy()


def opening_volumes() -> List[Volume]:
    """开局三卷的副本列表。"""
    return [volume_by_id(volume_id) for volume_id in OPENING_VOLUME_IDS]


# ---------------------------------------------------------------------------
# 刚性史实事件（C6）
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ScriptedEvent:
    """刚性史实事件（``chronicle_events`` / 01.7 刚性史实年表）。

    ``visibility`` ∈ {可见, 可参与, 只能承受}；``source`` 为史料依据（写作时供史官核对）。
    """

    event_id: str
    game_year: int
    kind: str
    name: str
    scope: str
    visibility: str
    source: str = ""

    def __post_init__(self) -> None:
        if not str(self.event_id or "").strip():
            raise WorldError("JZ-WLD-013", "事件 event_id 不能为空")
        object.__setattr__(self, "event_id", str(self.event_id).strip())
        object.__setattr__(self, "game_year", int(self.game_year))
        object.__setattr__(self, "kind", str(self.kind or "other"))
        object.__setattr__(self, "name", str(self.name or ""))
        object.__setattr__(self, "scope", str(self.scope or ""))
        object.__setattr__(self, "visibility", str(self.visibility or "可见"))
        object.__setattr__(self, "source", str(self.source or ""))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "game_year": self.game_year,
            "kind": self.kind,
            "name": self.name,
            "scope": self.scope,
            "visibility": self.visibility,
            "source": self.source,
        }


#: P0 开局刚性事件（西周段，来源：``docs/01`` §01.7.2 RE-0001…RE-0052 摘录）。
SCRIPTED_EVENTS: Tuple[ScriptedEvent, ...] = (
    ScriptedEvent("RE-0001", 0, "war", "武王克商、牧野之战", "牧野", "可参与", "利簋；《史记·周本纪》"),
    ScriptedEvent("RE-0002", 0, "policy", "封武庚于殷、设三监", "殷", "可见", "《史记·周本纪》"),
    ScriptedEvent("RE-0003", 0, "policy", "大封功臣宗室（齐、鲁、燕等）", "全国", "可见", "《左传》"),
    ScriptedEvent("RE-0004", 3, "dynasty_change", "武王崩", "镐京", "可见", "《史记·周本纪》"),
    ScriptedEvent("RE-0005", 4, "policy", "周公摄政、成王年幼", "镐京", "可见", "《史记·周本纪》"),
    ScriptedEvent("RE-0006", 4, "rebellion", "三监之乱（管蔡霍 + 武庚）", "殷—东方", "可参与", "《尚书·大诰》"),
    ScriptedEvent("RE-0007", 5, "war", "周公东征（作《大诰》）", "东方", "可参与", "《尚书·大诰》"),
    ScriptedEvent("RE-0008", 6, "war", "诛武庚、管叔，放蔡叔", "殷", "只能承受", "《史记·周本纪》"),
    ScriptedEvent("RE-0009", 7, "war", "伐奄、薄姑、淮夷", "东方", "可参与", "《孟子·滕文公》"),
    ScriptedEvent("RE-0010", 8, "reform", "营成周洛邑", "洛邑", "可参与", "何尊铭文"),
    ScriptedEvent("RE-0011", 9, "reform", "制礼作乐", "镐京", "可见", "《礼记》〔推定〕"),
    ScriptedEvent("RE-0012", 10, "policy", "周公致政、成王亲政", "镐京", "可见", "《史记·周本纪》"),
    ScriptedEvent("RE-0013", 12, "policy", "封唐叔虞于唐（晋）", "唐", "可见", "《史记·晋世家》"),
    ScriptedEvent("RE-0018", 15, "culture", "成康之治（刑错四十余年不用）", "全国", "只能承受", "《史记·周本纪》〔王年推定〕"),
    ScriptedEvent("RE-0050", 275, "war", "幽王死骊山、西周亡", "骊山", "只能承受", "《史记·周本纪》"),
    ScriptedEvent("RE-0051", 276, "dynasty_change", "平王东迁洛邑、东周始", "洛邑", "可参与", "《史记·周本纪》"),
    ScriptedEvent("RE-0052", 276, "policy", "秦襄公救周、始列为诸侯", "秦", "可见", "《史记·秦本纪》"),
)


def scripted_due(
    game_year: int,
    events: Optional[Sequence[ScriptedEvent]] = None,
    *,
    include_past: bool = False,
) -> List[ScriptedEvent]:
    """返回在 ``game_year`` **到点**的刚性事件（按 (game_year, event_id) 排序）。"""
    pool = SCRIPTED_EVENTS if events is None else events
    year = int(game_year)
    picked = [
        event
        for event in pool
        if event.game_year == year or (include_past and event.game_year <= year)
    ]
    return sorted(picked, key=lambda event: (event.game_year, event.event_id))


# ---------------------------------------------------------------------------
# 世界
# ---------------------------------------------------------------------------


@dataclass
class World:
    """世界状态（单时间线 + 当前卷；07.1.1）。"""

    world_id: str
    clock_generation: int = 0
    game_seconds: int = 0
    volume: Optional[Volume] = None
    events: List[ScriptedEvent] = field(default_factory=lambda: list(SCRIPTED_EVENTS))
    public_flags: Dict[str, str] = field(default_factory=dict)
    fired_event_ids: Set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.world_id = str(self.world_id or "").strip()
        if not self.world_id:
            raise WorldError("JZ-WLD-014", "world_id 不能为空")
        self.clock_generation = int(self.clock_generation)
        self.game_seconds = int(self.game_seconds)
        if self.game_seconds < 0:
            raise WorldError("JZ-WLD-015", "game_seconds 不能为负")
        self.volume = self.volume.copy() if self.volume is not None else volume_by_id(VOLUME_V01.id)
        self.events = [event for event in self.events]
        seen: Set[str] = set()
        for event in self.events:
            if event.event_id in seen:
                raise WorldError("JZ-WLD-016", "事件 id 重复：{}".format(event.event_id))
            seen.add(event.event_id)
        self.public_flags = {str(k): str(v) for k, v in dict(self.public_flags or {}).items()}
        self.fired_event_ids = set(self.fired_event_ids or set())
        self.public_flags.setdefault("volume_id", self.volume.id)
        self.public_flags.setdefault("volume_state", self.volume.state.value)

    # -- 基本属性 ---------------------------------------------------------

    @property
    def now(self) -> GameTime:
        return GameTime(self.game_seconds)

    @property
    def game_year(self) -> int:
        return self.now.game_year

    @property
    def game_days(self) -> float:
        return self.game_seconds / GAME_SECONDS_PER_DAY

    @property
    def volume_state(self) -> VolumeState:
        return self.volume.state if self.volume is not None else VolumeState.SCHEDULED

    # -- 事件 -------------------------------------------------------------

    def scripted_due(self, game_year: Optional[int] = None) -> List[ScriptedEvent]:
        """当前年（或指定年）到点的刚性事件。"""
        year = self.game_year if game_year is None else int(game_year)
        return scripted_due(year, self.events)

    def is_event_fired(self, event_id: str) -> bool:
        return str(event_id) in self.fired_event_ids

    def mark_events_fired(self, event_ids: Sequence[str]) -> None:
        self.fired_event_ids.update(str(event_id) for event_id in event_ids)

    # -- 快照 -------------------------------------------------------------

    def to_snapshot(
        self,
        location: LocationSnapshot,
        *,
        year_label: str = "",
    ) -> WorldSnapshot:
        """构造 ``contracts.WorldSnapshot``（year_label 由 calendar.py 提供后传入）。"""
        pending = tuple(
            event.event_id for event in self.scripted_due() if event.event_id not in self.fired_event_ids
        )
        return WorldSnapshot(
            clock_generation=self.clock_generation,
            game_seconds=self.game_seconds,
            year_label=str(year_label or ""),
            volume_id=self.volume.id if self.volume is not None else None,
            volume_state=self.volume_state,
            location=location,
            scripted_events_due=pending,
            public_flags=dict(self.public_flags),
        )


# ---------------------------------------------------------------------------
# 推进 / 换卷
# ---------------------------------------------------------------------------


def _advance_seconds_with_clock(clock: Any, current_seconds: int, real_seconds: float) -> int:
    """用注入的 Clock 推进世界历（clock.py 的 ``advance_world(GameTime, real)``）。"""
    advance = getattr(clock, "advance_world", None)
    if callable(advance):
        result = advance(GameTime(int(current_seconds)), float(real_seconds))
        if isinstance(result, GameTime):
            return int(result.game_seconds)
        result_seconds = getattr(result, "game_seconds", None)
        if result_seconds is not None:
            return int(result_seconds)
        raise WorldError("JZ-WLD-017", "clock.advance_world 未返回 GameTime / game_seconds")
    days_fn = getattr(clock, "world_game_days", None)
    if callable(days_fn):
        delta_gd = float(days_fn(float(real_seconds)))
        return int(current_seconds) + int(round(delta_gd * GAME_SECONDS_PER_DAY))
    raise WorldError("JZ-WLD-018", "注入的 clock 既无 advance_world 也无 world_game_days")


def advance_world(
    world: World,
    real_seconds: float,
    clock: Any = None,
) -> List[ScriptedEvent]:
    """按**世界历**推进世界钟，并返回本次新触发（到点必发、不重复）的刚性事件。

    - 未注入 ``clock`` 时用 ``balance.WORLD_RATE_GD_PER_HOUR`` 直算（≈10.146 游戏日/现实小时）。
    - 跨年推进会补齐区间内所有到点事件；``world.fired_event_ids`` 保证幂等不重复。
    """
    seconds = float(real_seconds)
    if seconds < 0:
        raise WorldError("JZ-WLD-001", "real_seconds 不能为负：{}".format(seconds))
    old_seconds = int(world.game_seconds)
    if seconds == 0.0:
        new_seconds = old_seconds
    elif clock is not None:
        new_seconds = _advance_seconds_with_clock(clock, old_seconds, seconds)
    else:
        delta_gd = seconds / 3600.0 * balance.WORLD_RATE_GD_PER_HOUR
        new_seconds = old_seconds + int(round(delta_gd * GAME_SECONDS_PER_DAY))
    old_year = GameTime(old_seconds).game_year
    new_year = GameTime(new_seconds).game_year
    world.game_seconds = new_seconds
    fired: List[ScriptedEvent] = []
    for event in sorted(world.events, key=lambda e: (e.game_year, e.event_id)):
        if event.game_year < old_year or event.game_year > new_year:
            continue
        if event.event_id in world.fired_event_ids:
            continue
        world.fired_event_ids.add(event.event_id)
        fired.append(event)
    world.public_flags["game_year"] = str(new_year)
    world.public_flags["volume_state"] = world.volume_state.value
    return fired


def enter_volume(
    world: World,
    volume: Volume,
    *,
    game_seconds: Optional[int] = None,
    settle_previous: bool = True,
) -> Volume:
    """进入新卷（简化版状态迁移）：旧卷 SETTLED/ARCHIVED → 新卷 LIVE。

    - ``game_seconds`` 缺省时跳到新卷 ``start_gy`` 的开年。
    - 旧卷对象保留在调用方；``world.volume`` 持有新卷副本。
    """
    if not isinstance(volume, Volume):
        raise WorldError("JZ-WLD-019", "enter_volume 只接受 Volume")
    new_volume = volume.copy()
    previous = world.volume
    if previous is not None:
        if previous.id == new_volume.id:
            raise WorldError("JZ-WLD-020", "已处于卷 {}，不可重复进入".format(new_volume.id))
        previous.state = VolumeState.SETTLED if settle_previous else VolumeState.ARCHIVED
    new_volume.state = VolumeState.LIVE
    world.volume = new_volume
    if game_seconds is not None:
        world.game_seconds = int(game_seconds)
    else:
        world.game_seconds = int(round(new_volume.start_gy * GAME_SECONDS_PER_YEAR))
        world.game_seconds = int(GameTime(world.game_seconds).game_seconds)
    world.public_flags["volume_id"] = new_volume.id
    world.public_flags["volume_state"] = new_volume.state.value
    world.public_flags["game_year"] = str(world.game_year)
    return new_volume


__all__ = [
    "GAME_SECONDS_PER_DAY",
    "GAME_SECONDS_PER_YEAR",
    "OPENING_VOLUME_IDS",
    "SCRIPTED_EVENTS",
    "ScriptedEvent",
    "VOLUMES",
    "VOLUME_TEMPLATES",
    "VOLUME_V01",
    "VOLUME_V02",
    "VOLUME_V03",
    "Volume",
    "World",
    "WorldError",
    "advance_world",
    "enter_volume",
    "opening_volumes",
    "scripted_due",
    "volume_by_id",
]

#: ``VOLUME_TEMPLATES`` 的别名（外部文档常写作 VOLUMES）。
VOLUMES = VOLUME_TEMPLATES
