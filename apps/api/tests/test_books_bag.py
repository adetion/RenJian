"""行囊册：随身物品/家产/地点。"""

from __future__ import annotations

from conftest import auth_headers


async def test_bag_book(client):
    headers = await auth_headers(client, "行囊")
    r = await client.get("/v1/books/bag", headers=headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["book"] == "bag"
    assert data["items"]
    assert data["eraTag"]
    assert data["location"]["name"]
    assert data["household"]["householdId"]
    assert data["household"]["wealthBei"] >= 0
