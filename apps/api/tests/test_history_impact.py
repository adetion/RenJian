"""天下大事按世界年影响个人/家族；不同处境后果不同。"""

from __future__ import annotations

from conftest import adult_headers


async def test_world_event_impacts_player_and_chronicle(client, session):
    from jiazu_api import models
    from jiazu_api.routes import game_seconds_now

    headers = await adult_headers(client, "逢灾")
    me = (await client.get("/v1/life", headers=headers)).json()["character"]["characterId"]
    char = await session.get(models.Character, me)
    hh = await session.get(models.Household, char.household_id)
    year = int(game_seconds_now() // 31_556_952)
    session.add(
        models.WorldEvent(
            id="we_test_drought",
            game_year=year,
            end_game_year=year,
            kind="drought",
            scope="zhouyuan",
            title_zh="测试大旱",
            title_en="Test Drought",
            summary_zh="测试用旱灾",
            summary_en="test drought",
            severity=0.5,
            effects={"wealth": -0.2, "health": -5},
            source_ref="test",
        )
    )
    await session.commit()
    before_wealth = float(hh.wealth_bei or 0.0)
    # 任意受保护读接口会触发历史影响
    (await client.get("/v1/character", headers=headers)).json()
    await session.refresh(hh)
    await session.refresh(char)
    impacts = [e for e in (await client.get("/v1/books/chronicle", headers=headers)).json()["entries"] if e.get("type") == "history.impact"]
    assert impacts
    assert "测试大旱" in impacts[-1]["text"]
    assert float(hh.wealth_bei or 0.0) <= before_wealth
    assert any(e["eventId"] == "we_test_drought" for e in (await client.get("/v1/books/chronicle", headers=headers)).json()["worldEvents"])
