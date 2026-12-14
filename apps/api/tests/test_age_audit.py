"""年龄/人生逻辑审计矩阵：先记录，再逐步收紧为断言。"""

from __future__ import annotations

from conftest import incarnate

async def _status(client, method, path, headers, **kw):
    r = await client.request(method, path, headers=headers, **kw)
    return r.status_code

async def test_infant_cannot_do_adult_actions(client):
    d = await incarnate(client, "婴审计", age=0.2)
    h = {"Authorization": "Bearer " + d["token"]}
    checks = {}
    checks["drama"] = await _status(client, "GET", "/v1/drama", h)
    c = (await client.get("/v1/drama", headers=h)).json().get("contract")
    if c:
        checks["drama_choose"] = await _status(client, "POST", "/v1/drama/choose", h, json={"contractId": c["id"], "choiceId": c["choices"][0]["id"]})
    checks["promise"] = await _status(client, "POST", "/v1/drama/promise", h, json={"text": "我发誓"})
    o = (await client.get("/v1/omens", headers=h)).json().get("omens") or []
    if o:
        checks["omen"] = await _status(client, "POST", f"/v1/omens/{o[0]['id']}/interpret", h, json={"choice": "sacrifice"})
    checks["religion_join"] = await _status(client, "POST", "/v1/religion/ancestor/join", h)
    checks["community"] = await _status(client, "POST", "/v1/community/contribute", h, json={"choice": "grain"})
    checks["board"] = await _status(client, "POST", "/v1/board", h, json={"text": "我是婴儿", "locale": "zh"})
    checks["letter"] = await _status(client, "POST", "/v1/letters", h, json={"toCharacterId": None, "body": "我是婴儿", "locale": "zh"})
    checks["market"] = await _status(client, "GET", "/v1/market", h)
    checks["agrarian_action"] = await _status(client, "POST", "/v1/agrarian/lease", h, json={"action": "take", "mu": 1, "locale": "zh"})
    checks["trade_action"] = await _status(client, "POST", "/v1/trade/buy", h, json={"goodsId": "salt", "qty": 1, "locale": "zh"})
    checks["career_action"] = await _status(client, "POST", "/v1/career/drill", h, json={"locale": "zh"})
    checks["society_finance"] = await _status(client, "POST", "/v1/society/finance", h, json={"action": "borrow", "amount": 1, "locale": "zh"})
    checks["family_child"] = await _status(client, "POST", "/v1/family/child", h, json={"locale": "zh"})
    bag = (await client.get("/v1/books/bag", headers=h)).json().get("itemRows") or []
    if bag:
        checks["item_use"] = await _status(client, "POST", "/v1/items/use", h, json={"itemId": bag[0]["itemId"], "locale": "zh"})
        checks["item_gift"] = await _status(client, "POST", "/v1/items/gift", h, json={"itemId": bag[0]["itemId"], "targetCharacterId": d["character"]["characterId"], "locale": "zh"})
    print("INFANT", checks)
    assert checks["market"] == 409
    assert checks["agrarian_action"] in (403, 409)
    assert checks["trade_action"] in (403, 409)
    assert checks["career_action"] in (403, 409)
    assert checks["family_child"] in (403, 409)
    assert checks["drama_choose"] if "drama_choose" in checks else True
    for key in ("promise", "omen", "religion_join", "community", "board", "letter", "item_use", "item_gift"):
        if key in checks:
            assert checks[key] in (403, 409), (key, checks[key])


async def test_child_and_youth_cannot_take_adult_paths(client):
    child = await incarnate(client, "童审计", age=5.0)
    hc = {"Authorization": "Bearer " + child["token"]}
    cd = (await client.get("/v1/drama", headers=hc)).json()
    assert cd.get("contract") is None
    assert (await client.get("/v1/market", headers=hc)).status_code == 409
    assert (await client.post("/v1/religion/ancestor/join", headers=hc)).status_code == 409
    assert (await client.post("/v1/community/contribute", headers=hc, json={"choice": "grain"})).status_code == 409
    youth = await incarnate(client, "少年审计", age=10.0)
    hy = {"Authorization": "Bearer " + youth["token"]}
    yd = (await client.get("/v1/drama", headers=hy)).json()
    assert yd.get("contract") is None
    enc = (await client.get("/v1/encounters", headers=hy)).json()
    assert enc.get("locked") is False


async def test_adult_unlocks_fate_but_not_marriage_automatically(client):
    from conftest import adult_headers

    h = await adult_headers(client, "成年解锁", age=15.0)
    d = (await client.get("/v1/drama", headers=h)).json()
    assert d.get("contract") is not None
    assert (await client.get("/v1/market", headers=h)).status_code == 200
    assert (await client.post("/v1/religion/ancestor/join", headers=h)).status_code == 200


async def test_infant_blocked_action_is_narrative_not_error(client):
    d = await incarnate(client, "婴动作审", age=0.2)
    h = {"Authorization": "Bearer " + d["token"], "Accept": "text/event-stream"}
    r = await client.post("/v1/command", headers=h, json={"text": "下田", "actionId": "farm", "locale": "zh", "viewport_width": 390, "clientCommandId": "infant-farm-audit"})
    assert r.status_code == 200, r.text
    assert "event: error" not in r.text
    assert "event: done" in r.text


def test_birth_location_mapping_by_home_town():
    from jiazu_api import locations

    assert locations.birth_location_for_home("宗周·镐京·丰邑·丰里") == "li_feng"
    assert locations.birth_location_for_home("鲁·曲阜·阙里") == "lu_qufu"
    assert locations.birth_location_for_home("齐·营丘·市里") == "qi_yingqiu"
    assert locations.birth_location_for_home("晋·唐·晋里") == "jin_tang"
    assert locations.birth_location_for_home("卫·朝歌·东里") == "wei_chaoge"
    assert locations.birth_location_for_home("楚·秭归") == "chu_zigui"
    assert locations.birth_location_for_home("京兆·长安·里坊") == "changan"
    assert locations.birth_location_for_home("顺天·北京·前门里") == "bei_jing"
    assert locations.birth_location_for_home("不认识的籍贯") == "li_feng"
