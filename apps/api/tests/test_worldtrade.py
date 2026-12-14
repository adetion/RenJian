"""玩家市帖：挂物、同地成交、贝货两清、撤帖。"""

from __future__ import annotations

from jiazu_api import models
from conftest import incarnate


async def test_player_listing_and_buy(client, session):
    a = await incarnate(client, "卖物甲", age=20.0)
    b = await incarnate(client, "买物乙", age=20.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    items_a = (await client.get("/v1/items", headers=ha)).json()["items"]
    item = next(x for x in items_a if x["kind"] != "money")
    listed = await client.post("/v1/world/market/listings", json={"itemId": item["itemId"], "price": 2.5}, headers=ha)
    assert listed.status_code == 200, listed.text
    lid = listed.json()["listing"]["listingId"]

    bchar = await session.get(models.Character, b["character"]["characterId"])
    bhouse = await session.get(models.Household, bchar.household_id)
    bhouse.wealth_bei = 10.0
    await session.commit()
    visible = (await client.get("/v1/world/market/listings", headers=hb)).json()
    assert any(x["listingId"] == lid for x in visible["listings"]), visible

    bought = await client.post(f"/v1/world/market/listings/{lid}/buy", headers=hb)
    assert bought.status_code == 200, bought.text
    assert bought.json()["priceBei"] == 2.5
    b_items = (await client.get("/v1/items", headers=hb)).json()["items"]
    assert any(x["itemId"] == item["itemId"] for x in b_items), b_items
    await session.refresh(bhouse)
    assert float(bhouse.wealth_bei) == 7.5


async def test_cannot_buy_own_or_cancel_other(client):
    a = await incarnate(client, "自卖甲", age=20.0)
    b = await incarnate(client, "旁人乙", age=20.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    items = (await client.get("/v1/items", headers=ha)).json()["items"]
    item = next(x for x in items if x["kind"] != "money")
    listed = await client.post("/v1/world/market/listings", json={"itemId": item["itemId"], "price": 1.0}, headers=ha)
    lid = listed.json()["listing"]["listingId"]
    own = await client.post(f"/v1/world/market/listings/{lid}/buy", headers=ha)
    assert own.status_code == 409, own.text
    other_cancel = await client.post(f"/v1/world/market/listings/{lid}/cancel", headers=hb)
    assert other_cancel.status_code == 409, other_cancel.text
    cancel = await client.post(f"/v1/world/market/listings/{lid}/cancel", headers=ha)
    assert cancel.status_code == 200, cancel.text
