"""P0.4 卷推进（岁月如流）测试。"""

from __future__ import annotations

from conftest import auth_headers

GS_YEAR = 31_556_952


async def test_volumes_list(client):
    headers = await auth_headers(client, "看卷")
    resp = await client.get("/v1/volumes", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["current"]["volumeId"]
    assert data["volumes"]


async def test_advance_requires_admin(client):
    headers = await auth_headers(client, "越权")
    resp = await client.post("/v1/volumes/advance", headers=headers)
    assert resp.status_code == 403


async def test_advance_volume(client, session):
    from jiazu_api import models

    headers = await auth_headers(client, "翻页")
    # 固定角色为「已百岁」：第一次翻页必然触发 >95 岁的岁月结算（避免身份生年随机导致 flake）
    me = (await client.get("/v1/life", headers=headers)).json()
    char = await session.get(models.Character, me["character"]["characterId"])
    char.birth_gy = -200
    char.birth_game_seconds = -200 * GS_YEAR
    await session.commit()
    resp = await client.get("/v1/volumes", headers=headers)
    before = resp.json()["current"]
    resp = await client.post(
        "/v1/volumes/advance", headers={**headers, "X-Admin-Token": "dev-admin"}
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["previous"]["volumeId"] == before["volumeId"]
    assert data["current"]["startGameYear"] > before["startGameYear"]
    assert data["summary"]
    # 世界钟可能已因角色出生年推进到更晚；翻页不会倒退，故取 >= 开卷年代
    assert data["worldClock"]["baseGameSeconds"] >= data["current"]["startGameYear"] * GS_YEAR
    # 翻页后 current 已变化
    resp = await client.get("/v1/volumes", headers=headers)
    assert resp.json()["current"]["volumeId"] == data["current"]["volumeId"]

    # 再翻一页（跨越数百年）：活着的角色被岁月蒙太奇结算
    resp = await client.post(
        "/v1/volumes/advance", headers={**headers, "X-Admin-Token": "dev-admin"}
    )
    assert resp.status_code == 200, resp.text
    data2 = resp.json()
    assert data2["settlements"], data2
    first = data2["settlements"][0]
    assert first["deathAgeGy"] > 95
    assert first["biography"].startswith("《人间纪·")

    # 角色已死；前世记忆可被 /v1/life 与 /v1/books/memory 读到
    resp = await client.get("/v1/life", headers=headers)
    assert resp.status_code == 200 and resp.json()["alive"] is False
    resp = await client.get("/v1/books/memory", headers=headers)
    assert resp.status_code == 200


async def test_modern_volumes_exist(client):
    headers = await auth_headers(client, "看现代卷")
    data = (await client.get("/v1/volumes", headers=headers)).json()
    titles = {v.get("titleZh") or v.get("title_zh") for v in data["volumes"]}
    assert "当代" in titles
    last = max(data["volumes"], key=lambda v: v.get("seq", 0))
    assert last.get("startGameYear", last.get("start_game_year", 0)) >= 2958
    assert last.get("eraLabel") or last.get("era_label")


async def test_world_historical_events_surface(client):
    headers = await auth_headers(client, "天下事")
    # 翻到第三卷（平王东迁，gy 275）
    for _ in range(2):
        r = await client.post("/v1/volumes/advance", headers={**headers, "X-Admin-Token": "dev-admin"})
        assert r.status_code == 200, r.text
    data = r.json()
    titles = [e["title"] for e in data.get("chronicleEvents") or []]
    assert "平王东迁" in titles, data.get("chronicleEvents")

    book = (await client.get("/v1/books/chronicle", headers=headers)).json()
    world_titles = [e["title"] for e in book.get("worldEvents") or []]
    assert "平王东迁" in world_titles, book.get("worldEvents")
