"""P1.8 /v1/era 时代档位卡。"""

from __future__ import annotations


async def test_era_endpoint_reports_current_era(client):
    r = await client.get("/v1/era")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["eraTag"] == "pre_qin"
    assert data["eraName"] == "先秦"
    assert data["dynastyLabel"]
    assert data["yearLabel"]
    assert data["terms"]
    assert "科举" in data["taboo"]  # 先秦尚无科举
    assert data["gameSeconds"] > 0


async def test_era_card_details_exposed(client):
    data = (await client.get("/v1/era")).json()
    assert data["dress"] and data["address"] and data["money"] and data["measures"]
    assert "贝" in data["money"]
