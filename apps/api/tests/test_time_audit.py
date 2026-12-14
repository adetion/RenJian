"""事件时间审计：不得把真实/私域事件写成第 0 年。"""

from __future__ import annotations

from sqlalchemy import select

from conftest import adult_headers


async def test_community_events_and_chronicle_have_real_time(client, session):
    from jiazu_api import models

    heads = [await adult_headers(client, "时间审计{}".format(i)) for i in range(3)]
    event = (await client.get("/v1/community", headers=heads[0])).json()["event"]
    assert event is not None
    choice = event["choices"][0]["id"]
    for h in heads:
        r = await client.post("/v1/community/contribute", json={"choice": choice}, headers=h)
        assert r.status_code == 200, r.text
    ev = (
        await session.execute(
            select(models.Event).where(models.Event.type == "community.contribute").limit(1)
        )
    ).scalar_one()
    assert int(ev.game_seconds or 0) > 0
    ce = (
        await session.execute(
            select(models.ChronicleEntry).where(models.ChronicleEntry.title.like("里中公事%")).limit(1)
        )
    ).scalar_one_or_none()
    if ce is not None:
        assert int(ce.game_year or 0) > 0
