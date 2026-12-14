"""世界况味：年景/天气/卷。"""

from __future__ import annotations


async def test_world_overview(client):
    r = await client.get("/v1/world")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["yearLabel"]
    assert data["dynastyLabel"]
    assert data["eraTag"]
    assert data["season"] in ("春", "夏", "秋", "冬")
    assert data["weather"] in ("晴", "雨")
    assert data["marketState"] in ("灾年", "丰年", "平年")
    assert data["priceFactor"] > 0
    assert data["volume"]["volumeId"]
