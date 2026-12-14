"""世界钟 / 卷 / 刚性史实事件（16 §2、02.6、01.7）单元测试。"""

from __future__ import annotations

import pytest

from jiazu_kernel import balance
from jiazu_kernel.contracts import GameTime, LocationSnapshot, VolumeState
from jiazu_kernel.identity import IdentityLedger, seed_identities
from jiazu_kernel.person import Character, first_life_grace_active
from jiazu_kernel.world import (
    SCRIPTED_EVENTS,
    VOLUME_TEMPLATES,
    VOLUME_V01,
    ScriptedEvent,
    Volume,
    World,
    WorldError,
    advance_world,
    enter_volume,
    opening_volumes,
    scripted_due,
    volume_by_id,
)

GAME_SECONDS_PER_YEAR = 365.2425 * 86_400.0
#: 一个世界历游戏年 = 129,600 现实秒（= 36 现实小时）。
REAL_SECONDS_PER_GAME_YEAR = 129_600.0


class FakeClock:
    """按固定速率推进世界历（1 现实秒 = N 游戏日）。"""

    def __init__(self, game_days_per_real_second=1.0):
        self.rate = float(game_days_per_real_second)

    def advance_world(self, now, real_seconds):
        delta_seconds = int(round(float(real_seconds) * self.rate * 86_400.0))
        return GameTime(int(now.game_seconds) + delta_seconds)


class BrokenClock:
    pass


# ---------------------------------------------------------------------------
# 卷
# ---------------------------------------------------------------------------


def test_volume_model_and_inclusive_years():
    volume = Volume("V99", "试验卷", 0, 7, state="live", theme="试")
    assert volume.state is VolumeState.LIVE
    assert volume.contains_year(0) is True
    assert volume.contains_year(7) is True
    assert volume.contains_year(8) is False
    assert volume.length_years == 7.0
    assert volume.label == "V99 试验卷"
    assert volume.copy() is not volume
    with pytest.raises(WorldError):
        Volume("V99", "坏卷", 5, 4)
    with pytest.raises(WorldError):
        Volume("V99", "坏卷", 0, 1, state="running")


def test_opening_volume_templates_are_isolated():
    world = World("W-1")
    assert world.volume.id == "V01"
    assert world.volume.state is VolumeState.LIVE
    world.volume.state = VolumeState.SETTLED
    assert VOLUME_V01.state is VolumeState.LIVE  # 模板不被污染
    assert VOLUME_TEMPLATES["V02"].contains_year(8) is True
    assert VOLUME_TEMPLATES["V03"].contains_year(275) is True
    assert VOLUME_TEMPLATES["V03"].contains_year(276) is True
    first, second, third = opening_volumes()
    assert (first.id, second.id, third.id) == ("V01", "V02", "V03")
    assert first is not VOLUME_TEMPLATES["V01"]
    with pytest.raises(WorldError):
        volume_by_id("V-不存在")


# ---------------------------------------------------------------------------
# 刚性事件
# ---------------------------------------------------------------------------


def test_scripted_due_is_sorted_and_filtered():
    year_zero = scripted_due(0)
    assert [event.event_id for event in year_zero] == ["RE-0001", "RE-0002", "RE-0003"]
    assert [event.event_id for event in scripted_due(4)] == ["RE-0005", "RE-0006"]
    assert [event.event_id for event in scripted_due(276)] == ["RE-0051", "RE-0052"]
    assert scripted_due(1) == []
    past = scripted_due(4, include_past=True)
    assert [event.event_id for event in past] == [
        "RE-0001",
        "RE-0002",
        "RE-0003",
        "RE-0004",
        "RE-0005",
        "RE-0006",
    ]


def test_scripted_event_validation_and_serialisation():
    with pytest.raises(WorldError):
        ScriptedEvent("", 0, "war", "无名", "全国", "可见")
    event = ScriptedEvent("RE-X", "4", "war", "三监之乱", "殷—东方", "可参与", "《尚书》")
    assert event.game_year == 4
    payload = event.to_dict()
    assert payload["event_id"] == "RE-X" and payload["visibility"] == "可参与"


def test_world_rejects_duplicate_event_ids_and_bad_volume():
    event = SCRIPTED_EVENTS[0]
    with pytest.raises(WorldError):
        World("W-1", events=[event, event])
    with pytest.raises(WorldError):
        World("W-1", events=[], volume=volume_by_id("V01"), game_seconds=-1)
    with pytest.raises(WorldError):
        World("")


# ---------------------------------------------------------------------------
# 世界钟推进（世界历，双速率的 world 侧）
# ---------------------------------------------------------------------------


def test_advance_one_real_hour_uses_world_rate():
    world = World("W-1")
    fired = advance_world(world, 3600.0)
    assert world.game_days == pytest.approx(balance.WORLD_RATE_GD_PER_HOUR, abs=1e-4)
    assert world.game_year == 0
    assert [event.event_id for event in fired] == ["RE-0001", "RE-0002", "RE-0003"]
    # 同一段年份再推进不会重复触发
    assert advance_world(world, 3600.0) == []
    assert world.is_event_fired("RE-0001") is True


def test_advance_across_years_fires_all_due_events_once():
    world = World("W-1")
    fired = advance_world(world, 5.2 * REAL_SECONDS_PER_GAME_YEAR)
    assert world.game_year == 5
    ids = [event.event_id for event in fired]
    assert ids == ["RE-0001", "RE-0002", "RE-0003", "RE-0004", "RE-0005", "RE-0006", "RE-0007"]
    assert len(ids) == len(set(ids))
    # 再推进 0.5 年只补新年份的事件
    again = advance_world(world, 0.5 * REAL_SECONDS_PER_GAME_YEAR)
    assert [event.event_id for event in again] == []


def test_advance_with_injected_clock():
    world = World("W-1")
    clock = FakeClock(game_days_per_real_second=1.0)
    advance_world(world, 10.0, clock)
    assert world.game_days == pytest.approx(10.0, abs=1e-6)
    assert world.game_year == 0
    assert world.scripted_due()  # 当年事件仍可查询（已触发）
    with pytest.raises(WorldError):
        advance_world(World("W-2"), 10.0, BrokenClock())
    with pytest.raises(WorldError):
        advance_world(World("W-3"), -1.0)


def test_zero_advance_fires_startup_year_events_once():
    world = World("W-1")
    fired = advance_world(world, 0.0)
    assert [event.event_id for event in fired] == ["RE-0001", "RE-0002", "RE-0003"]
    assert advance_world(world, 0.0) == []


# ---------------------------------------------------------------------------
# 卷迁移
# ---------------------------------------------------------------------------


def test_enter_volume_transitions_and_jumps_to_start_year():
    world = World("W-1")
    previous = world.volume
    new_volume = enter_volume(world, volume_by_id("V02"))
    assert previous.state is VolumeState.SETTLED
    assert new_volume.state is VolumeState.LIVE
    assert world.volume is new_volume
    assert world.volume.id == "V02"
    assert world.game_year == 8
    assert world.public_flags["volume_id"] == "V02"
    assert world.public_flags["volume_state"] == "live"
    with pytest.raises(WorldError):
        enter_volume(world, volume_by_id("V02"))


def test_enter_volume_with_explicit_game_seconds_and_archive_mode():
    world = World("W-1", game_seconds=int(2.0 * GAME_SECONDS_PER_YEAR))
    enter_volume(world, volume_by_id("V03"), game_seconds=0, settle_previous=False)
    assert world.volume.id == "V03"
    assert world.volume_state is VolumeState.LIVE
    assert world.game_seconds == 0

    world2 = World("W-2")
    enter_volume(world2, volume_by_id("V02"), settle_previous=False)
    assert VOLUME_TEMPLATES["V02"].state is VolumeState.SCHEDULED


# ---------------------------------------------------------------------------
# 快照
# ---------------------------------------------------------------------------


def test_world_snapshot_reports_due_events_and_volume():
    location = LocationSnapshot(location_id="R1-luoyi-shimen", name="洛邑里门", kind="里门")
    world = World("W-1", clock_generation=7)
    snapshot = world.to_snapshot(location, year_label="成王元年")
    assert snapshot.game_seconds == 0
    assert snapshot.year_label == "成王元年"
    assert snapshot.volume_id == "V01"
    assert snapshot.volume_state is VolumeState.LIVE
    assert snapshot.clock_generation == 7
    assert snapshot.location.location_id == "R1-luoyi-shimen"
    assert set(snapshot.scripted_events_due) == {"RE-0001", "RE-0002", "RE-0003"}

    advance_world(world, 3600.0)
    snapshot = world.to_snapshot(location)
    assert snapshot.scripted_events_due == ()
    assert snapshot.public_flags["game_year"] == "0"


# ---------------------------------------------------------------------------
# P0 内核闭环（跨领域冒烟）：IDL 认领 → 世界推进 → 角色降生 → 首世之护
# ---------------------------------------------------------------------------


def test_p0_kernel_opening_loop_across_domains():
    ledger = IdentityLedger(
        seed_identities(
            [
                {
                    "name": "季",
                    "surname": "姬",
                    "clan_name": "鲁",
                    "gender": "male",
                    "birthplace": "鲁·曲阜之邑",
                    "birth_game_year": 0,
                    "father_name": "伯禽",
                }
            ]
        )
    )
    world = World("W-P0")
    fired = advance_world(world, 3600.0)  # 开局第一小时：克商/三监等史实到点
    assert [event.event_id for event in fired][:1] == ["RE-0001"]

    identity = ledger.available()[0]
    claim = ledger.reserve(identity.identity_id, "SOUL-1", now_epoch=0.0)
    ledger.activate(claim.claim_id)
    ledger.birth(claim.claim_id)

    character = Character(
        "C-1",
        identity.identity_id,
        soul_id="SOUL-1",
        name=identity.display_name,
        gender=identity.gender,
        birth_game_seconds=world.game_seconds,
        household_id="HH-1",
    )
    assert ledger.get(identity.identity_id).status.value == "active"
    assert first_life_grace_active(character, now_seconds=world.game_seconds) is True
    snapshot = character.snapshot(world.game_seconds)
    assert snapshot.first_life_grace_active is True
    assert world.game_year == 0
