"""极小概率的史实名人第一世：私域回望，遵循生年。"""

from __future__ import annotations


async def test_famous_first_life_uses_private_historical_timeline(client, monkeypatch):
    from jiazu_api.config import settings

    monkeypatch.setattr(settings, "historical_birth_rate", 1.0, raising=False)
    r = await client.post(
        "/v1/incarnate",
        json={"player_name": "史实甲", "device": "phone", "locale": "zh", "gender": "male"},
    )
    assert r.status_code == 201, r.text
    d = r.json()
    assert d.get("privateTimeline"), d
    assert d["privateTimeline"]["mode"] == "historical"
    identity = d["identity"]
    assert identity["tier"] in ("crowned", "materialized", "presumed")
    assert int(d["character"]["birthGy"]) == int(identity["birthGy"])
    assert int(d["worldClock"]["gameYear"]) == int(identity["birthGy"])
    h = {"Authorization": "Bearer " + d["token"]}
    enc = (await client.get("/v1/encounters", headers=h)).json()
    assert enc["locked"] is True
    assert "史实回望" in enc["reason"]


async def test_player_cannot_request_a_famous_identity(client, monkeypatch):
    from jiazu_api.config import settings

    monkeypatch.setattr(settings, "historical_birth_rate", 1.0, raising=False)
    r = await client.post(
        "/v1/incarnate",
        json={"player_name": "点名者", "device": "phone", "locale": "zh", "gender": "male", "premise": "我要投胎成孔子"},
    )
    assert r.status_code == 201, r.text
    d = r.json()
    assert d.get("privateTimeline") in (None, {})
    assert d["identity"]["tier"] == "cohort"
    assert d.get("identityNotice")
    assert "史书" in d["identityNotice"]


async def test_default_historical_rate_is_one_percent():
    from jiazu_api.config import Settings

    assert Settings().historical_birth_rate == 0.01


async def test_historical_person_dies_at_recorded_death_age(client, session, monkeypatch):
    from jiazu_api import models, lifecycle
    from jiazu_api.config import settings

    monkeypatch.setattr(settings, "historical_birth_rate", 1.0, raising=False)
    r = await client.post("/v1/incarnate", json={"player_name": "卒年测试", "device": "phone", "locale": "zh", "gender": "male"})
    assert r.status_code == 201, r.text
    d = r.json(); h = {"Authorization": "Bearer " + d["token"]}
    c = await session.get(models.Character, d["character"]["characterId"])
    ident = await session.get(models.Identity, c.identity_id)
    ev = await lifecycle.historical_death(session, c.identity_id)
    assert ev is not None
    age = lifecycle.historical_death_age(ev, ident.birth_gy)
    c.age_gy = float(age)
    c.life_anchor_age_gy = float(age)
    await session.commit()
    life = await client.get("/v1/life", headers=h)
    assert life.status_code == 200, life.text
    assert life.json()["alive"] is False
