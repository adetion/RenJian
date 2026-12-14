"""P1.11 刚性史实：史实人物卒年不可改。"""

from __future__ import annotations

from conftest import auth_headers


async def test_seeded_historical_deaths(session):
    from sqlalchemy import select

    from jiazu_api import models

    ident = (
        await session.execute(select(models.Identity).where(models.Identity.full_name == "刘彻"))
    ).scalar_one()
    ev = (
        await session.execute(
            select(models.ScriptedEvent).where(
                models.ScriptedEvent.identity_id == ident.id,
                models.ScriptedEvent.kind == "death",
            )
        )
    ).scalar_one()
    assert ev.game_year == 959
    assert ev.source_ref


async def test_scripted_death_forced_at_historical_year(client, session):
    headers = await auth_headers(client, "史实")
    me = (await client.get("/v1/life", headers=headers)).json()
    char_id = me["character"]["characterId"]
    ident_id = me["character"]["identityId"]

    from jiazu_api import models
    from jiazu_api.repositories import new_id

    ident = await session.get(models.Identity, ident_id)
    event = models.ScriptedEvent(
        id=new_id("se"),
        identity_id=ident_id,
        era_tag=ident.era_tag,
        game_year=int(ident.birth_gy) + 10,
        kind="death",
        title_zh="史载其卒",
        source_ref="测试",
    )
    session.add(event)
    await session.commit()

    life = (await client.get("/v1/life", headers=headers)).json()
    assert life["historicalDeath"]["ageGy"] == 10.0

    r = await client.post("/v1/life/skip", json={"years": 60, "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["alive"] is False
    assert abs(float(data["settlement"]["deathAgeGy"]) - 10.0) < 0.01
    char = (await client.get("/v1/character", headers=headers)).json()["character"]
    assert char["deathCause"] == "史载其卒"


async def test_batch2_historical_deaths(session):
    from sqlalchemy import select

    from jiazu_api import models

    expect = {
        "班昭": 1165,
        "华佗": 1253,
        "孙思邈": 1727,
        "武曌": 1750,
        "黄道婆": 2375,
        "秋瑾": 2952,
    }
    for name, gy in expect.items():
        ident = (
            await session.execute(select(models.Identity).where(models.Identity.full_name == name))
        ).scalar_one()
        ev = (
            await session.execute(
                select(models.ScriptedEvent).where(
                    models.ScriptedEvent.identity_id == ident.id,
                    models.ScriptedEvent.kind == "death",
                )
            )
        ).scalar_one()
        assert ev.game_year == gy, (name, ev.game_year)


async def test_batch3_historical_deaths(session):
    from sqlalchemy import select

    from jiazu_api import models

    expect = {"屈平": 768, "张骞": 932, "蔡伦": 1166, "祖冲之": 1545, "陈祎": 1709, "白居易": 1891, "沈括": 2140, "徐弘祖": 2686}
    for name, gy in expect.items():
        ident = (
            await session.execute(select(models.Identity).where(models.Identity.full_name == name))
        ).scalar_one()
        ev = (
            await session.execute(
                select(models.ScriptedEvent).where(
                    models.ScriptedEvent.identity_id == ident.id,
                    models.ScriptedEvent.kind == "death",
                )
            )
        ).scalar_one()
        assert ev.game_year == gy, (name, ev.game_year)


async def test_batch4_modern_figures(session):
    from sqlalchemy import select

    from jiazu_api import models

    expected = {
        "詹天佑": (2906, 2964),
        "蔡元培": (2913, 2985),
        "胡适": (2936, 3007),
        "钱学森": (2956, 3054),
        "邓稼先": (2969, 3031),
        "袁隆平": (2975, 3066),
    }
    for name, (birth, death) in expected.items():
        ident = (
            await session.execute(select(models.Identity).where(models.Identity.full_name == name))
        ).scalar_one()
        assert ident.birth_gy == birth, (name, ident.birth_gy)
        ev = (
            await session.execute(
                select(models.ScriptedEvent).where(
                    models.ScriptedEvent.identity_id == ident.id,
                    models.ScriptedEvent.kind == "death",
                )
            )
        ).scalar_one()
        assert ev.game_year == death, (name, ev.game_year)
