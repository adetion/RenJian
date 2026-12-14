"""一命一史：赛季注册、死亡入史、单季不可重生。"""

from __future__ import annotations

from conftest import incarnate
from jiazu_api.config import settings


async def test_season_and_one_life(client, monkeypatch):
    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    monkeypatch.setattr(settings, "season_one_life", True, raising=False)
    data = await incarnate(client, "一命测试")
    assert data.get("season") and data["season"].get("seasonId")
    headers = {"Authorization": "Bearer " + data["token"]}
    # 90 年足够死亡；死亡应生成列传
    r = await client.post("/v1/life/skip", json={"years": 90.0}, headers=headers)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out.get("alive") is False, out
    archive = (out.get("settlement") or {}).get("archive")
    assert archive and archive.get("archiveId")
    # 一命制：本纪元内不能同季重生
    rb = await client.post("/v1/life/rebirth", json={"locale": "zh"}, headers=headers)
    assert rb.status_code == 409, rb.text
    # 公开列传可读
    lives = (await client.get("/v1/lives")).json()
    assert any(x["archiveId"] == archive["archiveId"] for x in lives.get("lives", [])), lives


async def test_death_archive_without_season_mode(client, monkeypatch):
    monkeypatch.setattr(settings, "season_mode", False, raising=False)
    data = await incarnate(client, "旧制入史")
    headers = {"Authorization": "Bearer " + data["token"]}
    r = await client.post("/v1/life/skip", json={"years": 90.0}, headers=headers)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out.get("alive") is False
    archive = (out.get("settlement") or {}).get("archive")
    assert archive and archive.get("title")
    assert archive.get("biography")


async def test_one_life_lineage_continuation(client, monkeypatch, session):
    monkeypatch.setattr(settings, "season_mode", True, raising=False)
    monkeypatch.setattr(settings, "season_one_life", True, raising=False)
    data = await incarnate(client, "后代接力", age=20.0, gender="male")
    headers = {"Authorization": "Bearer " + data["token"]}
    m = await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    assert m.status_code == 200, m.text
    c = await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    assert c.status_code == 200, c.text
    r = await client.post("/v1/life/skip", json={"years": 90.0}, headers=headers)
    assert r.status_code == 200 and r.json().get("alive") is False, r.text
    from jiazu_api import models
    child = await session.get(models.Character, c.json()["child"]["characterId"])
    death_s = int((r.json().get("settlement") or {}).get("deathGameSeconds") or 0)
    child.birth_game_seconds = min(int(child.birth_game_seconds or 0), death_s - 20 * 31_556_952)
    child.birth_gy = int(child.birth_game_seconds // 31_556_952)
    await session.commit()
    rb = await client.post("/v1/life/rebirth", json={"locale": "zh", "gender": "female", "continueLineage": True}, headers=headers)
    assert rb.status_code == 200, rb.text
    out = rb.json()
    assert out.get("mode") == "lineage", out
    assert out.get("character", {}).get("name")
