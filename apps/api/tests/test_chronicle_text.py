"""编年册事件可读文本。"""

from __future__ import annotations

from conftest import adult_headers


async def test_chronicle_entries_have_readable_text(client):
    headers = await adult_headers(client, "编年文")
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    book = (await client.get("/v1/books/chronicle", headers=headers)).json()
    entries = book["entries"]
    assert entries
    for e in entries:
        assert e.get("text") and "〔" not in e["text"], e
    texts = " ".join(e["text"] for e in entries)
    assert "成婚" in texts or "添丁" in texts, texts
