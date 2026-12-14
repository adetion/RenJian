"""农桑佃租/水利、官阶军功、商队、节庆实际效果。"""

from __future__ import annotations

from conftest import adult_headers


async def test_lease_and_irrigation_change_agrarian_state(client):
    headers = await adult_headers(client, "佃农")
    before = (await client.get("/v1/agrarian", headers=headers)).json()["agriculture"]
    assert before["ownedMu"] > 0
    r = await client.post("/v1/agrarian/lease", json={"action": "take", "mu": 2, "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["agrarian"]["tenantMu"] >= 2
    r2 = await client.post("/v1/agrarian/irrigate", json={"mu": 1, "locale": "zh"}, headers=headers)
    assert r2.status_code == 200, r2.text
    assert r2.json()["agrarian"]["irrigatedMu"] >= 1


async def test_career_drill_and_appointment(client, session):
    from jiazu_api import models

    headers = await adult_headers(client, "军功", gender="male")
    # 成年男性应役
    r = await client.post("/v1/society/military", json={"action": "join", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    d = await client.post("/v1/career/drill", json={"locale": "zh"}, headers=headers)
    assert d.status_code == 200, d.text
    assert d.json()["merit"] >= 1
    me = (await client.get("/v1/life", headers=headers)).json()["character"]["characterId"]
    c = await session.get(models.Character, me)
    soc = dict((c.attributes or {}).get("society") or {})
    soc["merit"] = 5
    soc["reputation"] = {"local": 60, "clan": 60, "fame": 40, "honor": 55}
    attrs = dict(c.attributes or {})
    attrs["society"] = soc
    c.attributes = attrs
    await session.commit()
    a = await client.post("/v1/career/apply", json={"locale": "zh"}, headers=headers)
    assert a.status_code == 200, a.text
    assert a.json()["office"] != "none"


async def test_caravan_buy_travel_sell(client):
    headers = await adult_headers(client, "行商")
    tr = (await client.get("/v1/trade", headers=headers)).json()
    assert tr["capacity"] > 0
    assert tr["goods"]
    gid = tr["goods"][0]["goodsId"]
    r = await client.post("/v1/trade/buy", json={"goodsId": gid, "qty": 1, "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    tr2 = (await client.get("/v1/trade", headers=headers)).json()
    assert tr2["carried"] >= 1
    n = tr2["neighbors"][0]
    t = await client.post("/v1/trade/travel", json={"locationId": n["locationId"], "locale": "zh"}, headers=headers)
    assert t.status_code == 200, t.text
    tr3 = (await client.get("/v1/trade", headers=headers)).json()
    assert tr3["locationId"] == n["locationId"]
    item = tr3["items"][0]
    s = await client.post("/v1/trade/sell", json={"itemId": item["itemId"], "qty": 1, "locale": "zh"}, headers=headers)
    assert s.status_code == 200, s.text


def test_festival_market_and_marriage_rules():
    from jiazu_api import festival_effects, society

    # 秋社：市集开、婚配窗口
    rem = int((7 * 30.44) * 86_400)
    qiushe = festival_effects.current(rem, "zh")
    assert qiushe and qiushe["id"] == "qiushe"
    assert qiushe["marketOpen"] is True
    assert qiushe["marriage"] is True
    # 腊祭：闭市
    laji_rem = int((11 * 30.44 + 7) * 86_400)
    laji = festival_effects.current(laji_rem, "zh")
    assert laji and laji["id"] == "laji"
    assert laji["marketOpen"] is False


async def test_festival_wedding_effect(client, session):
    from jiazu_api import family, models
    from sqlalchemy import select

    headers = await adult_headers(client, "秋社婚")
    me = (await client.get("/v1/life", headers=headers)).json()["character"]["characterId"]
    char = await session.get(models.Character, me)
    # 秋社月（8月1日）对应游戏秒
    gs = int((7 * 30.44) * 86_400) + 1
    result = await family.marry(session, char, gs)
    await session.commit()
    assert result.get("festival") and result["festival"].get("marriage") is True
    ev = (
        await session.execute(
            select(models.Event).where(models.Event.character_id == char.id, models.Event.type == "family.festival_wedding")
        )
    ).scalars().first()
    assert ev is not None
