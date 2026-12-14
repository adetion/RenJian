"""人物库：A/B 可查，C 严格隔离，阶段统计明确未达标。"""

from __future__ import annotations


async def _seed(session):
    from jiazu_api import models

    session.add(models.SourceCatalog(source_id="S-1", title="测试史料", source_type="text"))
    session.add(models.PersonRecord(
        person_id="P-WZ-0001", name="测试甲", gender="male", active_period="成康",
        social_status="士", biography_text="测试 A 级人物。", source_level="A",
        source_refs=[{"sourceId": "S-1"}], confidence_score=1.0, stage_primary="WZ-02",
        version=1, revision_history=[{"version": 1}],
    ))
    session.add(models.PersonRecord(
        person_id="P-WZ-0002", name="某氏", gender="female", active_period="成康",
        social_status="庶人", biography_text="测试 B 级重构人物。", source_level="B",
        source_refs=[{"sourceId": "S-1"}], reconstruction_basis={"basis": "同阶段 A 样本"},
        confidence_score=0.62, stage_primary="WZ-02", version=1, revision_history=[{"version": 1}],
    ))
    session.add(models.BackgroundPerson(person_id="PC-WZ-0001", stage_code="WZ-02", label="某里某姓", social_status="庶人"))
    await session.commit()


async def test_person_library_queries_and_c_isolation(client, session):
    await _seed(session)
    r = await client.get("/api/person/stage/WZ-02")
    assert r.status_code == 200, r.text
    assert r.json()["count"] == 2
    assert {p["personId"] for p in r.json()["persons"]} == {"P-WZ-0001", "P-WZ-0002"}
    full = await client.get("/api/person/P-WZ-0002")
    assert full.status_code == 200
    assert full.json()["sourceLevel"] == "B"
    assert full.json()["reconstructionBasis"]
    assert (await client.get("/api/person/PC-WZ-0001")).status_code == 404
    stats = (await client.get("/api/stage/WZ-02/stats")).json()
    assert stats["aCount"] == 1 and stats["bCount"] == 1 and stats["cCount"] == 1
    assert stats["qualified"] is False
