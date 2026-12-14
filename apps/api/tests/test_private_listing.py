"""定向市帖：只有指定同地玩家能看到/买下。"""

from __future__ import annotations

from conftest import incarnate


async def test_private_listing_only_target_can_buy(client, session):
    a = await incarnate(client, "定向甲", age=20.0)
    b = await incarnate(client, "定向乙", age=20.0)
    c = await incarnate(client, "定向丙", age=20.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    hc = {"Authorization": "Bearer " + c["token"]}
    items = (await client.get("/v1/items", headers=ha)).json()["items"]
    item = next(x for x in items if x.get("kind") != "money")
    # 乙、丙要有钱
    for d in (b, c):
        from jiazu_api import models
        ch = await session.get(models.Character, d["character"]["characterId"])
        hh = await session.get(models.Household, ch.household_id)
        hh.wealth_bei = 50.0
    await session.commit()
    made = await client.post("/v1/world/market/listings", json={"itemId": item["itemId"], "price": 2, "targetCharacterId": b["character"]["characterId"]}, headers=ha)
    assert made.status_code == 200, made.text
    lid = made.json()["listing"]["listingId"]
    assert not any(x["listingId"] == lid for x in (await client.get("/v1/world/market/listings", headers=hc)).json()["listings"])
    assert any(x["listingId"] == lid for x in (await client.get("/v1/world/market/listings", headers=hb)).json()["listings"])
    assert (await client.post(f"/v1/world/market/listings/{lid}/buy", headers=hc)).status_code == 409
    assert (await client.post(f"/v1/world/market/listings/{lid}/buy", headers=hb)).status_code == 200
