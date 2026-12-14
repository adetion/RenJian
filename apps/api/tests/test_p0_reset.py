"""P0 重置：旧数据归档到 archive season，新赛季 gy0，可回滚。"""

from __future__ import annotations

from sqlalchemy import select

from jiazu_api import models, season as season_mod, season_reset


async def test_reset_apply_and_rollback(session):
    old = models.Season(
        id="sn_old_test", index=9, code="era_old_test", title_zh="旧纪元", title_en="Old",
        era_tag="pre_qin", start_game_year=54, end_game_year=57,
        start_real_ts=models.utcnow(), end_real_ts=models.utcnow(), state="active", config={"one_life": True},
    )
    session.add(old)
    await session.flush()
    char = (await session.execute(select(models.Character).limit(1))).scalars().first()
    if char is None:
        return
    old_sid = char.season_id
    char.season_id = old.id
    await session.flush()
    result = await season_reset.apply_reset(session)
    assert result["resetLogId"]
    new = await session.get(models.Season, result["newSeasonId"])
    assert new is not None and new.start_game_year == 0 and new.end_game_year == 3000
    assert new.state == "active"
    await session.refresh(char)
    assert char.season_id == season_reset.ARCHIVE_SEASON_ID
    rolled = await season_reset.rollback(session, result["resetLogId"])
    assert rolled["status"] == "rolled_back"
    await session.refresh(char)
    assert char.season_id == old.id
    old_row = await session.get(models.Season, old.id)
    assert old_row.state == "active"
