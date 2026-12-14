"""P2.19 市集买卖。"""

from __future__ import annotations

from conftest import adult_headers


async def test_buy_and_sell(client):
    headers = await adult_headers(client, "赶集")
    market = (await client.get("/v1/market", headers=headers)).json()
    assert market["goods"]
    assert market["priceFactor"] > 0
    assert market["marketState"] in ("灾年", "丰年", "平年")
    goods = market["goods"][0]
    before = market["wealthBei"]
    r = await client.post("/v1/market/buy", json={"goodsId": goods["goodsId"]}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["wealthBei"] == round(before - goods["price"], 2)
    assert r.json()["price"] == goods["price"]
    item_id = r.json()["itemId"]

    items = (await client.get("/v1/items", headers=headers)).json()["items"]
    assert any(i["itemId"] == item_id for i in items)

    r = await client.post("/v1/market/sell", json={"itemId": item_id}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["payout"] > 0
    assert not any(i["itemId"] == item_id for i in (await client.get("/v1/items", headers=headers)).json()["items"])


async def test_buy_without_money(client, session):
    headers = await adult_headers(client, "无钱")
    from jiazu_api import models

    me = (await client.get("/v1/life", headers=headers)).json()
    char = await session.get(models.Character, me["character"]["characterId"])
    household = await session.get(models.Household, char.household_id)
    household.wealth_bei = 0.0
    await session.commit()
    goods = (await client.get("/v1/market", headers=headers)).json()["goods"][0]
    r = await client.post("/v1/market/buy", json={"goodsId": goods["goodsId"]}, headers=headers)
    assert r.status_code == 409


async def test_world_ripple_affects_market_price(client, session):
    from conftest import adult_headers
    from jiazu_api import models
    from jiazu_api.repositories import new_id

    h = await adult_headers(client, "回声价")
    me = (await client.get("/v1/life", headers=h)).json()
    loc = me["character"].get("locationId") or "li_feng"
    session.add(models.WorldRipple(id=new_id("wr"), place_id=loc, action="藏水", effects={"price": 0.2}))
    await session.commit()
    data = (await client.get("/v1/market", headers=h)).json()
    assert data["ripplePrice"] == 0.2
    assert data["priceFactor"] > 0
