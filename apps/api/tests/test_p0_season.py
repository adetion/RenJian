"""P0：第一赛季 20 窗口、同季连续转世、玩家不推共享世界钟。"""

from __future__ import annotations

from sqlalchemy import select

from conftest import auth_headers, incarnate


async def test_p0_season_has_20_windows_and_one_life_off(client, monkeypatch):
    from jiazu_api.config import settings

    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    monkeypatch.setattr(settings, "season_one_life", False, raising=False)
    monkeypatch.setattr(settings, "season_window_count", 20, raising=False)
    monkeypatch.setattr(settings, "season_game_years", 3000, raising=False)
    season = (await client.get("/v1/season")).json()
    assert season["oneLife"] is False
    assert season["windowCount"] == 20
    assert len(season["windows"]) == 20
    assert season["currentWindow"] is not None
    assert season["startGameYear"] == 0
    # 赛季结束年被钳制到世界末日 2995（season_game_years=3000 也不会越界）。
    assert season["endGameYear"] == 2995


async def test_p0_multiple_rebirths_in_same_season(client, monkeypatch, session):
    from jiazu_api import models
    from jiazu_api.config import settings
    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    monkeypatch.setattr(settings, "season_one_life", False, raising=False)

    d = await incarnate(client, "P0轮回", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    char_id = d["character"]["characterId"]
    season = (await client.get("/v1/season")).json()
    assert season["oneLife"] is False
    char = await session.get(models.Character, char_id)
    assert char.season_id == season["seasonId"]

    # 玩家 skip 至死亡；第一赛季下不得推进共享世界钟。
    before = (await client.get("/v1/life", headers=h)).json()["worldClock"]["baseGameSeconds"]
    dead = await client.post("/v1/life/skip", json={"years": 90}, headers=h)
    assert dead.status_code == 200, dead.text
    assert dead.json()["alive"] is False
    after = (await client.get("/v1/life", headers=h)).json()["worldClock"]["baseGameSeconds"]
    assert after <= int(before) + 30, (before, after)
    # 旧身不能复活，但同赛季可以新一世。
    reb = await client.post("/v1/life/rebirth", json={"locale": "zh"}, headers=h)
    assert reb.status_code == 200, reb.text
    assert reb.json()["character"]["characterId"] != char_id
    new_row = await session.get(models.Character, reb.json()["character"]["characterId"])
    assert new_row.season_id == season["seasonId"]


async def test_p0_window_manual_advance_and_rollback(client, monkeypatch):
    from jiazu_api.config import settings

    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    monkeypatch.setattr(settings, "season_one_life", False, raising=False)
    await client.get("/v1/season")
    headers = {"X-Admin-Token": "dev-admin"}
    first = (await client.get("/v1/season")).json()
    start_idx = (first.get("currentWindow") or {}).get("windowIndex")
    r = await client.post("/v1/season/windows/advance", headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["window"]["windowIndex"] == (start_idx or 0) + 1
    r2 = await client.post("/v1/season/windows/rollback", headers=headers)
    assert r2.status_code == 200, r2.text
    assert r2.json()["window"]["windowIndex"] == start_idx


async def test_p0_zero_fee_feature(client, monkeypatch):
    from jiazu_api.config import settings
    monkeypatch.setattr(settings, "first_season_free", True, raising=False)
    headers = await auth_headers(client, "P0零收费")
    r = await client.get("/v1/bootstrap", headers=headers)
    data = r.json()
    assert data["features"]["firstSeasonFree"] is True
    assert data["features"]["shop"] is False
    assert data["features"]["payment"] is False


async def test_p0_season_phase_and_identity_pool(client, monkeypatch):
    from jiazu_api.config import settings
    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    season = (await client.get("/v1/season")).json()
    assert "phase" in season and season["phase"] in ("playing", "finale", "archive", "reset")
    pool = (await client.get("/v1/season/identity-pool")).json()
    assert "total" in pool and "unused" in pool and "byEra" in pool


async def test_p0_admin_restart_requires_backup_and_works(client, monkeypatch):
    from jiazu_api.config import settings
    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    await client.get("/v1/season")
    headers = {"X-Admin-Token": "dev-admin"}
    no_backup = await client.post("/v1/season/restart", json={"backupConfirmed": False}, headers=headers)
    assert no_backup.status_code == 400, no_backup.text
    ok = await client.post("/v1/season/restart", json={"backupConfirmed": True}, headers=headers)
    assert ok.status_code == 200, ok.text
    assert ok.json()["newSeasonId"]
