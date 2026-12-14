"""史实人物可以出现在任意一世；该世仍走私人历史时间线。"""

from __future__ import annotations

from conftest import adult_headers, incarnate


async def test_historical_person_can_be_reborn(client, monkeypatch):
    from jiazu_api.config import settings

    d = await incarnate(client, "前世凡人", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    dead = await client.post("/v1/life/skip", json={"years": 90, "locale": "zh"}, headers=h)
    assert dead.status_code == 200, dead.text
    if dead.json().get("alive"):
        return
    monkeypatch.setattr(settings, "historical_birth_rate", 1.0, raising=False)
    r = await client.post("/v1/life/rebirth", json={"locale": "zh", "gender": "male"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "historical"
    assert body["privateTimeline"]["mode"] == "historical"
    assert body["identity"]["fullName"]
