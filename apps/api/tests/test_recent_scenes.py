"""刷新后「前情」：最近场景不能随页面 DOM 消失。"""

from __future__ import annotations

from conftest import adult_headers


async def test_recent_scenes_survive_refresh(client):
    headers = await adult_headers(client, "前情")
    r = await client.post("/v1/command", json={"text": "看", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    data = (await client.get("/v1/scene/recent?limit=3", headers=headers)).json()
    assert data["count"] >= 1
    assert data["scenes"][-1]["command"]
    assert data["scenes"][-1]["excerpt"]
    assert data["lastScene"]["blocks"]
    assert "前情" in data["note"] or "近" in data["note"]
