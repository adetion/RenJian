"""史实人物资料不全时自动补全（LLM 不可用时使用保守模板）。"""
from __future__ import annotations


async def test_historical_profile_enriches_incomplete_person(session):
    from jiazu_api import models
    from jiazu_api.historical_profile import enrich_identity

    session.add(models.PersonRecord(
        person_id="P-TEST-HIST", name="测试史人", gender="male",
        birth_year=-500, active_period="活动年约 546", native_place="",
        social_status="", biography_text="只有一行残记。", source_level="B",
        source_refs=[{"sourceId": "S-CBDB"}], confidence_score=0.5,
        stage_primary="X-0", version=1, revision_history=[{"version": 1}],
    ))
    session.add(models.Identity(
        id="id_test_hist", tier="materialized", surname="测", clan_name="", given_name="试史人",
        full_name="测试史人", gender="male", birth_gy=546, home_town="测试乡",
        father_name="", quad_hash="q_test_hist", era_tag="pre_qin", state="available",
    ))
    await session.commit()
    ident = await session.get(models.Identity, "id_test_hist")
    profile = await enrich_identity(session, ident, "zh")
    assert profile is not None
    assert profile["personId"] == "P-TEST-HIST"
    assert profile["summary"]
    assert "generated" in profile
    rec = await session.get(models.PersonRecord, "P-TEST-HIST")
    assert (rec.meta or {}).get("ai_profile")


def test_apply_profile_updates_person_columns():
    from jiazu_api import models
    from jiazu_api.historical_profile import _apply_profile

    rec = models.PersonRecord(
        person_id="P-TEST-FILL", name="补全测试", active_period="待考",
        social_status="士民", biography_text="残记", source_level="B",
        occupation=[], kinship={}, stage_primary="X-0", version=1,
        revision_history=[{"version": 1}],
    )
    filled = _apply_profile(rec, {
        "summary": "据残记补全：此人以经学教授乡里，行事谨慎。",
        "socialRole": "乡里经师",
        "knownRelations": {"子": ["某"]},
        "generated": True,
    })
    assert "biography_text" in filled
    assert "乡里经师" in rec.social_status
    assert rec.occupation == ["乡里经师"]
    assert rec.kinship.get("子")
