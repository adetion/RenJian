"""IDL 六态状态机 + 四元组唯一（07.1.4）单元测试。"""

from __future__ import annotations

import pytest

from jiazu_kernel.contracts import ClaimState, IdlState
from jiazu_kernel.identity import (
    IDL_RESERVE_TTL_MAX_SECONDS,
    RIGHTS_CLAIMED_PENDING,
    IdlError,
    Identity,
    IdentityLedger,
    quad_hash,
    quad_key,
    seed_identities,
)


def make_identity(**overrides):
    data = {
        "identity_id": "IDL-0001",
        "tier": "materialized",
        "name": "季",
        "surname": "姬",
        "clan_name": "鲁",
        "gender": "male",
        "birthplace": "鲁·曲阜之邑",
        "birth_game_year": 0,
        "father_name": "伯禽",
        "created_at": 0.0,
    }
    data.update(overrides)
    data.setdefault("quad_hash", "")
    return Identity(**data)


def ledger_with(*identities):
    return IdentityLedger(list(identities))


# ---------------------------------------------------------------------------
# 四元组
# ---------------------------------------------------------------------------


def test_quad_hash_is_stable_and_truncated():
    first = quad_hash("季", "鲁·曲阜之邑", 0, "伯禽")
    second = quad_hash(" 季 ", "鲁·曲阜之邑\t", 0, " 伯禽 ")
    assert first == second
    assert len(first) == 32
    assert int(first, 16) >= 0  # 合法 hex


def test_quad_hash_distinguishes_each_field():
    base = quad_hash("季", "鲁", 0, "伯禽")
    assert base != quad_hash("季", "鲁", 1, "伯禽")
    assert base != quad_hash("季", "鲁", 0, "周公")
    assert base != quad_hash("季", "晋", 0, "伯禽")
    assert base != quad_hash("仲", "鲁", 0, "伯禽")


def test_quad_key_normalises_whitespace():
    assert quad_key(" 季  ", "鲁  曲阜", "0", " 伯禽 ") == ("季", "鲁 曲阜", 0, "伯禽")


def test_identity_normalises_gender_and_state():
    identity = make_identity(gender="M", status="available")
    assert identity.gender == "male"
    assert identity.status is IdlState.AVAILABLE
    assert identity.state is IdlState.AVAILABLE
    assert identity.quad_hash == quad_hash("季", "鲁·曲阜之邑", 0, "伯禽")


def test_identity_rejects_unknown_tier_and_gender():
    with pytest.raises(IdlError):
        make_identity(tier="legendary")
    with pytest.raises(IdlError):
        make_identity(gender="unknown")


def test_display_name_uses_clan_for_male_and_surname_for_female():
    assert make_identity().display_name == "鲁季"
    assert make_identity(gender="female").display_name == "姬氏季"


# ---------------------------------------------------------------------------
# 六态迁移（happy path）
# ---------------------------------------------------------------------------


def test_happy_path_six_states_and_claim_mapping():
    ledger = ledger_with(make_identity())
    claim = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=100.0)
    assert claim.state is ClaimState.RESERVED
    assert ledger.get("IDL-0001").status is IdlState.RESERVED
    assert ledger.get("IDL-0001").claimer_id == "SOUL-1"
    assert claim.reserved_until == 160.0

    ledger.activate(claim.claim_id)
    assert ledger.get("IDL-0001").status is IdlState.ACTIVE
    assert ledger.get("IDL-0001").pending_birth is True
    assert claim.state is ClaimState.ACTIVE

    ledger.birth(claim.claim_id)
    assert ledger.get("IDL-0001").pending_birth is False

    ledger.die("IDL-0001")
    assert ledger.get("IDL-0001").status is IdlState.DECEASED
    assert ledger.claim_for("IDL-0001").state is ClaimState.ACTIVE  # 结算期间不释放

    ledger.seal("IDL-0001")
    assert ledger.get("IDL-0001").status is IdlState.SEALED
    assert ledger.claim_for("IDL-0001") is None
    assert ledger.get_claim(claim.claim_id).state is ClaimState.SEALED
    assert ledger.check_invariants() == []


def test_activate_with_character_skips_pending_birth():
    ledger = ledger_with(make_identity())
    claim = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=0.0)
    ledger.activate(claim.claim_id, character_id="C-1")
    identity = ledger.get("IDL-0001")
    assert identity.pending_birth is False
    assert claim.character_id == "C-1"
    with pytest.raises(IdlError):
        ledger.birth(claim.claim_id)


# ---------------------------------------------------------------------------
# 非法迁移 / 吸收态
# ---------------------------------------------------------------------------


def test_illegal_transitions_raise():
    ledger = ledger_with(make_identity())
    with pytest.raises(IdlError):
        ledger.die("IDL-0001")          # available 不能直接死
    with pytest.raises(IdlError):
        ledger.seal("IDL-0001")         # available 不能封存
    with pytest.raises(IdlError):
        ledger.activate("CLM-999999")   # 不存在

    claim = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=0.0)
    with pytest.raises(IdlError):
        ledger.reserve("IDL-0001", "SOUL-2", now_epoch=1.0)  # reserved 不可重复认领

    ledger.activate(claim.claim_id)
    with pytest.raises(IdlError):
        ledger.seal("IDL-0001")         # active 不能直接封存
    ledger.die("IDL-0001")
    with pytest.raises(IdlError):
        ledger.die("IDL-0001")
    ledger.seal("IDL-0001")
    with pytest.raises(IdlError):
        ledger.seal("IDL-0001")         # sealed 是吸收态
    with pytest.raises(IdlError):
        ledger.veto("IDL-0001")         # sealed 不可再 veto


def test_sealed_and_vetoed_are_absorbing_and_never_reclaimable():
    ledger = ledger_with(
        make_identity(identity_id="IDL-0001"),
        make_identity(identity_id="IDL-0002", name="仲"),
    )
    claim = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=0.0)
    ledger.activate(claim.claim_id, character_id="C-1")
    ledger.die("IDL-0001")
    ledger.seal("IDL-0001")
    with pytest.raises(IdlError):
        ledger.reserve("IDL-0001", "SOUL-2", now_epoch=10.0)

    ledger.veto("IDL-0002", reason="版权投诉")
    assert ledger.get("IDL-0002").status is IdlState.VETOED
    assert ledger.veto_reason_of("IDL-0002") == "版权投诉"
    with pytest.raises(IdlError):
        ledger.reserve("IDL-0002", "SOUL-3", now_epoch=10.0)
    with pytest.raises(IdlError):
        ledger.veto("IDL-0002", reason="again")
    assert ledger.get("IDL-0002") not in ledger.available()


# ---------------------------------------------------------------------------
# 唯一性
# ---------------------------------------------------------------------------


def test_duplicate_identity_id_and_four_tuple_rejected():
    ledger = ledger_with(make_identity())
    with pytest.raises(IdlError) as excinfo:
        ledger.add(make_identity())
    assert excinfo.value.code == "JZ-IDL-002"

    same_tuple = make_identity(identity_id="IDL-0002", name=" 季 ")  # 归一化后四元组相同
    with pytest.raises(IdlError) as excinfo:
        ledger.add(same_tuple)
    assert excinfo.value.code == "JZ-IDL-002"

    different = make_identity(identity_id="IDL-0003", name="仲")
    ledger.add(different)
    assert len(ledger.available()) == 2


def test_one_claimer_can_hold_only_one_identity():
    ledger = ledger_with(
        make_identity(identity_id="IDL-0001"),
        make_identity(identity_id="IDL-0002", name="仲"),
    )
    ledger.reserve("IDL-0001", "SOUL-1", now_epoch=0.0)
    with pytest.raises(IdlError) as excinfo:
        ledger.reserve("IDL-0002", "SOUL-1", now_epoch=0.0)
    assert excinfo.value.code == "JZ-IDL-003"


def test_claimer_freed_after_seal_allows_new_claim():
    ledger = ledger_with(
        make_identity(identity_id="IDL-0001"),
        make_identity(identity_id="IDL-0002", name="仲"),
    )
    first = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=0.0)
    ledger.activate(first.claim_id, character_id="C-1")
    with pytest.raises(IdlError):
        ledger.reserve("IDL-0002", "SOUL-1", now_epoch=1.0)  # 死亡结算前不可换身份
    ledger.die("IDL-0001")
    ledger.seal("IDL-0001")
    second = ledger.reserve("IDL-0002", "SOUL-1", now_epoch=2.0)
    assert second.identity_id == "IDL-0002"


# ---------------------------------------------------------------------------
# TTL 回收（INV-1 唯一回池路径）
# ---------------------------------------------------------------------------


def test_reserved_expires_back_to_available_and_claim_sealed():
    ledger = IdentityLedger([make_identity()], reserve_ttl_seconds=60)
    claim = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=100.0)
    assert ledger.reclaim_expired(159.0) == []
    expired = ledger.reclaim_expired(160.0)
    assert [c.claim_id for c in expired] == [claim.claim_id]
    assert ledger.get("IDL-0001").status is IdlState.AVAILABLE
    assert ledger.get("IDL-0001").claimer_id is None
    assert ledger.get_claim(claim.claim_id).state is ClaimState.SEALED

    # 同一 claimer 可重新认领（TTL 回收释放了占用）。
    again = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=200.0)
    assert again.identity_id == "IDL-0001"


def test_activate_after_ttl_reclaim_fails():
    ledger = ledger_with(make_identity())
    claim = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=0.0)
    ledger.reclaim_expired(61.0)
    with pytest.raises(IdlError):
        ledger.activate(claim.claim_id)


def test_reserve_ttl_validation_and_invariants():
    with pytest.raises(IdlError):
        IdentityLedger([], reserve_ttl_seconds=IDL_RESERVE_TTL_MAX_SECONDS + 1.0)
    with pytest.raises(IdlError):
        IdentityLedger([], reserve_ttl_seconds=0)

    ledger = ledger_with(make_identity())
    claim = ledger.reserve("IDL-0001", "SOUL-1", now_epoch=0.0)
    assert ledger.check_invariants() == []
    ledger.activate(claim.claim_id)
    assert ledger.check_invariants() == []       # pending_birth=true 时不要求角色行
    ledger.birth(claim.claim_id)                 # 没有角色卡却置 pending_birth=false → 违例
    problems = ledger.check_invariants()
    assert len(problems) == 1 and "pending_birth" in problems[0]


# ---------------------------------------------------------------------------
# 可用池 / 版权
# ---------------------------------------------------------------------------


def test_available_filters_rights_tier_gender_and_volume():
    ledger = ledger_with(
        make_identity(identity_id="IDL-0001", tier="crowned", volume_id="V01"),
        make_identity(
            identity_id="IDL-0002",
            name="仲",
            gender="female",
            tier="presumed",
            volume_id="V01",
        ),
        make_identity(
            identity_id="IDL-0003",
            name="叔",
            rights_status=RIGHTS_CLAIMED_PENDING,
            volume_id="V01",
        ),
        make_identity(identity_id="IDL-0004", name="季孙", volume_id="V02"),
    )
    assert [i.identity_id for i in ledger.available()] == ["IDL-0001", "IDL-0002", "IDL-0004"]
    assert [i.identity_id for i in ledger.available(volume_id="V01")] == ["IDL-0001", "IDL-0002"]
    assert [i.identity_id for i in ledger.available(tier="crowned")] == ["IDL-0001"]
    assert [i.identity_id for i in ledger.available(gender="female")] == ["IDL-0002"]
    assert [i.identity_id for i in ledger.available(limit=1)] == ["IDL-0001"]
    # 版权争议身份即使 status=available 也不可抽取
    with pytest.raises(IdlError):
        ledger.reserve("IDL-0003", "SOUL-9", now_epoch=0.0)


def test_state_counts_and_seed_factory():
    identities = seed_identities(
        [
            {"name": "季", "birthplace": "鲁", "birth_game_year": 0},
            {"name": "仲", "birthplace": "鲁", "birth_game_year": 1},
        ]
    )
    assert [i.identity_id for i in identities] == ["IDL-00001", "IDL-00002"]
    assert all(i.tier == "presumed" and i.source_kind == "seed" for i in identities)
    ledger = IdentityLedger(identities)
    counts = ledger.state_counts()
    assert counts["available"] == 2
