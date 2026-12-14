"""90 天赛季世界事件：窗口事件、众人参与、结果写入地方状态。"""

from __future__ import annotations

from jiazu_api import models
from conftest import incarnate


async def _adult(client, session, name):
    d = await incarnate(client, name, age=22.0)
    char = await session.get(models.Character, d["character"]["characterId"])
    if char.household_id:
        h = await session.get(models.Household, char.household_id)
        h.wealth_bei = 20.0
    await session.commit()
    return d


async def test_season_event_exists_and_one_contribution(client, session, monkeypatch):
    from jiazu_api.config import settings
    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    await client.get("/v1/season")
    d = await _adult(client, session, "时令甲")
    h = {"Authorization": "Bearer " + d["token"]}
    data = (await client.get("/v1/world/season-event", headers=h)).json()
    assert data["event"], data
    ev = data["event"]
    assert ev["status"] == "open"
    assert ev["choices"]
    choice = ev["choices"][0]["id"]
    r = await client.post(f"/v1/world/season-event/{ev['eventId']}/contribute", json={"choice": choice}, headers=h)
    assert r.status_code == 200, r.text
    again = await client.post(f"/v1/world/season-event/{ev['eventId']}/contribute", json={"choice": choice}, headers=h)
    assert again.status_code == 409, again.text


async def test_three_contributions_resolve_event(client, session, monkeypatch):
    from jiazu_api.config import settings
    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    await client.get("/v1/season")
    chars = [await _adult(client, session, "时令{}".format(i)) for i in range(3)]
    ev = (await client.get("/v1/world/season-event", headers={"Authorization": "Bearer " + chars[0]["token"]})).json()["event"]
    assert ev and ev["status"] == "open"
    choice = ev["choices"][0]["id"]
    for c in chars:
        r = await client.post(f"/v1/world/season-event/{ev['eventId']}/contribute", json={"choice": choice}, headers={"Authorization": "Bearer " + c["token"]})
        assert r.status_code == 200, r.text
    row = await session.get(models.SeasonWorldEvent, ev["eventId"])
    assert row.status == "resolved"
    assert row.result


def test_era_season_events_cover_all_dynasties():
    from jiazu_api import era_events, stages
    assert len(era_events.ERA_EVENTS) == 20
    assert era_events.validate() == []
    for module in stages.MODULES:
        rows = era_events.templates_for(module[0])
        assert len(rows) >= 3
        assert all(title and body and choices for _kind, title, body, choices in rows)
