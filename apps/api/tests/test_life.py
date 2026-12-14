"""P0.2 生命闭环测试：推演一生 → 死亡结算 → 带记忆转世。"""

from __future__ import annotations

import pytest

from conftest import auth_headers


async def test_life_state_alive(client):
    headers = await auth_headers(client, "生者")
    resp = await client.get("/v1/life", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["alive"] is True
    assert data["character"]["name"]
    assert data["soul"]["incarnationCount"] >= 1
    assert "worldClock" in data


async def test_skip_to_death_and_rebirth(client):
    headers = await auth_headers(client, "一生")
    # 推演一生（默认 60 年，必死）
    resp = await client.post("/v1/life/skip", json={"years": 60, "locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["alive"] is False, data
    settlement = data["settlement"]
    assert settlement["biography"].startswith("《人间纪·")
    assert settlement["deathAgeGy"] >= 12  # 首世之护不早夭
    assert settlement["keptMemories"], "死亡后必须整理出宿世之忆"
    assert data["yearsPassed"] > 0
    # 世界钟必须被「岁月如流」推进到死亡年代（持久化基座）
    assert data["worldClock"]["currentGameSeconds"] >= data["settlement"]["deathGameSeconds"] - 5

    # 再推演应 409（此生已结束）
    resp2 = await client.post("/v1/life/skip", json={"years": 5}, headers=headers)
    assert resp2.status_code == 409

    # 转世
    resp = await client.post("/v1/life/rebirth", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    reb = resp.json()
    assert reb["incarnation"] >= 2
    assert reb["character"]["isFirstLife"] is False
    assert reb["character"]["characterId"] != data["character"]["characterId"]
    assert reb["inheritedMemories"], "转世必须带宿世之忆"

    # 新角色存活，且 past_life 记忆可见
    resp = await client.get("/v1/life", headers=headers)
    assert resp.status_code == 200
    life = resp.json()
    assert life["alive"] is True
    assert life["memories"]["pastLife"]


async def test_skip_small_years_stays_alive(client):
    headers = await auth_headers(client, "短推")
    resp = await client.post("/v1/life/skip", json={"years": 2}, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    # 2 年推演：首世之护 + 低死亡概率，极大概率仍活着；即便死亡也必须有结算字段
    if data["alive"]:
        assert data["montage"]
        assert data["yearsPassed"] == 2
    else:
        assert data["settlement"]["biography"]


async def test_rebirth_when_alive_conflicts(client):
    headers = await auth_headers(client, "未死")
    resp = await client.post("/v1/life/rebirth", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 409


async def test_world_clock_persists_across_db_reinit(client, app_db):
    """skip 推进世界钟并写入 world_state；重新 init_db（模拟重启）后不归零。"""
    from jiazu_api import db, worldclock

    headers = await auth_headers(client, "钟表")
    resp = await client.post("/v1/life/skip", json={"years": 20, "locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    advanced = int(resp.json()["worldClock"]["baseGameSeconds"])
    await db.init_db()  # 模拟进程重启：从 world_state 装载
    assert worldclock.now() >= advanced
    assert worldclock.snapshot()["baseGameSeconds"] == advanced
