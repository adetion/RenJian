"""宿忆全录导出：历世场景/事件/记忆可下载。"""

from __future__ import annotations

from conftest import auth_headers


async def test_memory_export_markdown(client):
    headers = await auth_headers(client, "宿忆导出")
    await client.post("/v1/command", json={"text": "看", "locale": "zh"}, headers=headers)
    r = await client.get("/v1/memory/export?format=md", headers=headers)
    assert r.status_code == 200, r.text
    assert "attachment" in r.headers.get("content-disposition", "")
    text = r.text
    assert "宿忆全录" in text
    assert "场景" in text and "宿忆" in text
    assert "人间" in text
    assert "看" in text  # 行止记录


async def test_memory_export_english(client):
    headers = await auth_headers(client, "memory")
    r = await client.get("/v1/memory/export?format=md", headers={**headers, "Accept-Language": "en"})
    assert r.status_code == 200
    assert "Memory Archive" in r.text
    assert "Scenes" in r.text
