"""历史节拍：改朝换代幂等入《纪元志》(scope=era_beat)。"""

from __future__ import annotations

from jiazu_api import history_beats, models


GS_YEAR = 31_556_952


async def test_dynasty_transition_beat_is_idempotent(session):
    # 西周（year 100）
    d1 = await history_beats.tick(session, 100 * GS_YEAR)
    assert d1 == "西周", d1
    # 同朝重复触发不重复
    again = await history_beats.tick(session, 150 * GS_YEAR)
    assert again is None
    # 跨到春秋（year 300）
    d2 = await history_beats.tick(session, 300 * GS_YEAR)
    assert d2 == "春秋", d2
    rows = await history_beats.beats(session)
    assert [r["dynasty"] for r in rows] == ["西周", "春秋"], rows
    assert "西周已矣" in rows[-1]["body"], rows[-1]
    # 幂等：再触发春秋不重复
    assert await history_beats.tick(session, 350 * GS_YEAR) is None
    # 无多余行
    assert len(await history_beats.beats(session)) == 2


async def test_world_event_beat_is_idempotent(session):
    from sqlalchemy import select

    from jiazu_api.repositories import new_id

    ev_id = new_id("se")
    session.add(
        models.ScriptedEvent(
            id=ev_id,
            identity_id=None,
            era_tag="pre_qin",
            game_year=120,
            kind="world_event",
            title_zh="测试之变",
            source_ref="测试",
        )
    )
    await session.commit()

    written = await history_beats.tick_world_events(session, 120 * GS_YEAR)
    assert "测试之变" in written, written
    # 幂等：同一年再触发不重复
    assert await history_beats.tick_world_events(session, 121 * GS_YEAR) == []
    rows = list(
        (
            await session.execute(
                select(models.ChronicleEntry).where(
                    models.ChronicleEntry.scope == "world_event",
                    models.ChronicleEntry.place_id == ev_id,
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(rows) == 1, rows
    assert "测试之变" in rows[0].body, rows[0]
