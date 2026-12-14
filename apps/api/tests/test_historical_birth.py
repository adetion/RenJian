"""人物库历史出生：按时代区间挑人，写入身份与认领。"""
from __future__ import annotations

from jiazu_api import models
from jiazu_api.historical_birth import claim_person


async def test_claim_person_creates_identity_in_requested_era(session):
    player = models.Player(id="p_hist_test", name="历史出生测试", device="web", locale="zh")
    session.add(player)
    session.add(models.PersonRecord(
        person_id="P-TEST-HIST-1", name="测试古人", alias=[], gender="male",
        birth_year=100, death_year=160, active_period="测试", native_place="测试乡",
        social_status="士", occupation=[], kinship={}, biography_text="测试人物小传。",
        source_level="A", source_refs=[], reconstruction_basis={}, confidence_score=1.0,
        stage_primary="BS-0", stage_related=[], version=1,
    ))
    await session.commit()
    identity = await claim_person(session, player.id, start_gy=0, end_gy=275, gender="male")
    assert identity is not None
    assert identity.full_name == "测试古人"
    assert int(identity.birth_gy) == 100
    assert identity.source_kind == "person_record"
    assert identity.era_tag == "pre_qin"
    claim = (await session.execute(
        __import__("sqlalchemy").select(models.Claim).where(models.Claim.identity_id == identity.id)
    )).scalar_one()
    assert claim.player_id == player.id


async def test_claim_person_respects_era_range(session):
    player = models.Player(id="p_hist_test2", name="历史区间测试", device="web", locale="zh")
    session.add(player)
    session.add(models.PersonRecord(
        person_id="P-TEST-HIST-2", name="宋代测试人", alias=[], gender="male",
        birth_year=2100, death_year=2160, active_period="测试", native_place="测试乡",
        social_status="士", occupation=[], kinship={}, biography_text="测试人物小传。",
        source_level="A", source_refs=[], reconstruction_basis={}, confidence_score=1.0,
        stage_primary="M-1", stage_related=[], version=1,
    ))
    await session.commit()
    identity = await claim_person(session, player.id, start_gy=0, end_gy=275, gender="male")
    assert identity is None
