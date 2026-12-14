"""P2.18 行囊物品与赠予。"""

from __future__ import annotations

from conftest import adult_headers, incarnate


async def test_starter_items_in_bag(client):
    headers = await adult_headers(client, "行囊物")
    bag = (await client.get("/v1/books/bag", headers=headers)).json()
    assert bag["items"]
    items = (await client.get("/v1/items", headers=headers)).json()["items"]
    assert len(items) >= 3
    assert any("陶罐" in i["name"] for i in items)


async def test_gift_item_to_spouse(client):
    # 找一对可成婚玩家
    people = []
    pair = None
    for i in range(20):
        d = await incarnate(client, "赠物{}".format(i), age=20)
        h = {"Authorization": "Bearer " + d["token"]}
        ch = (await client.get("/v1/character", headers=h)).json()
        people.append((h, ch))
        for j in range(len(people) - 1):
            a, b = people[j][1], people[-1][1]
            if a["identity"]["surname"] != b["identity"]["surname"] and a["character"]["gender"] != b["character"]["gender"]:
                pair = (people[j], people[-1])
                break
        if pair:
            break
    assert pair is not None
    (ha, ca), (hb, cb) = pair
    r = await client.post("/v1/family/propose", json={"targetCharacterId": cb["character"]["characterId"], "viaMatchmaker": True}, headers=ha)
    assert r.status_code == 200, r.text
    pid = r.json()["proposalId"]
    assert (await client.post("/v1/family/proposals/{}/respond".format(pid), json={"accept": True}, headers=hb)).status_code == 200

    items = (await client.get("/v1/items", headers=ha)).json()["items"]
    assert items
    item_id = items[0]["itemId"]
    r = await client.post(
        "/v1/items/gift",
        json={"itemId": item_id, "targetCharacterId": cb["character"]["characterId"]},
        headers=ha,
    )
    assert r.status_code == 200, r.text
    target_items = (await client.get("/v1/items", headers=hb)).json()["items"]
    assert any(i["itemId"] == item_id for i in target_items)
    assert not any(i["itemId"] == item_id for i in (await client.get("/v1/items", headers=ha)).json()["items"])


async def test_use_money_and_food(client):
    headers = await adult_headers(client, "用物")
    items = (await client.get("/v1/items", headers=headers)).json()["items"]
    money = next(i for i in items if i["kind"] == "money")
    before = (await client.get("/v1/family/estate", headers=headers)).json()["estate"]["household"]["wealthBei"]
    r = await client.post("/v1/items/use", json={"itemId": money["itemId"]}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["consumed"] is True
    after = (await client.get("/v1/family/estate", headers=headers)).json()["estate"]["household"]["wealthBei"]
    assert after == round(before + 5, 2)

    # 买盐（食物）并使用 → 饱腹度提升
    goods = next(g for g in (await client.get("/v1/market", headers=headers)).json()["goods"] if g["kind"] == "food")
    bought = (await client.post("/v1/market/buy", json={"goodsId": goods["goodsId"]}, headers=headers)).json()
    r = await client.post("/v1/items/use", json={"itemId": bought["itemId"]}, headers=headers)
    assert r.status_code == 200 and r.json()["consumed"] is True


async def test_discard_item_removes_it(client):
    headers = await adult_headers(client, "弃物")
    items = (await client.get("/v1/items", headers=headers)).json()["items"]
    item = next(i for i in items if i["kind"] != "money")
    r = await client.post("/v1/items/discard", json={"itemId": item["itemId"]}, headers=headers)
    assert r.status_code == 200, r.text
    after = (await client.get("/v1/items", headers=headers)).json()["items"]
    assert not any(i["itemId"] == item["itemId"] for i in after)


async def test_equipment_and_bag_expansion(client):
    headers = await adult_headers(client, "随身")
    items = (await client.get("/v1/items", headers=headers)).json()["items"]
    tool = next((i for i in items if i["kind"] == "tool"), None)
    assert tool is not None
    r = await client.post("/v1/items/equip", json={"itemId": tool["itemId"], "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["equipment"]["items"].get("hand") == tool["itemId"]
    assert float(r.json()["equipment"]["stats"].get("labor") or 0) > 0
    eq = (await client.get("/v1/items/equipment", headers=headers)).json()
    assert eq["slots"].get("hand") == tool["itemId"]
    r = await client.post("/v1/items/unequip", json={"slot": "hand", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    assert "hand" not in r.json()["equipment"]["items"]
    assert float(r.json()["equipment"]["stats"].get("labor") or 0) == 0

    bag = (await client.get("/v1/books/bag", headers=headers)).json()
    assert bag["capacity"] >= 12


async def test_equipment_reduces_work_fatigue_without_db():
    from jiazu_api import activity, models
    char = models.Character(id="c_test_eq", identity_id="idn_test_eq", name="装备测试", attributes={"equipmentStats": {"labor": 2.0}})
    act = activity.advance(char, {"id": "farm", "group": "work", "timeCost": 7200}, 0)
    assert act["fatigue"] < 24
    char2 = models.Character(id="c_test_eq2", identity_id="idn_test_eq2", name="空手测试", attributes={})
    act2 = activity.advance(char2, {"id": "farm", "group": "work", "timeCost": 7200}, 0)
    assert act2["fatigue"] > act["fatigue"]
