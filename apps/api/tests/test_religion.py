"""地方信仰：入社、供奉。"""

from __future__ import annotations

from conftest import adult_headers


async def test_join_and_offer_cult(client):
    h = await adult_headers(client, "香火")
    state = (await client.get("/v1/religion", headers=h)).json()
    assert state["cults"]
    cid = state["cults"][0]["id"]
    r = await client.post(f"/v1/religion/{cid}/join", headers=h)
    assert r.status_code == 200, r.text
    offer = await client.post(f"/v1/religion/{cid}/offer", json={"amount": 1}, headers=h)
    assert offer.status_code == 200, offer.text
    state2 = (await client.get("/v1/religion", headers=h)).json()
    assert any(x["id"] == cid and x["joined"] for x in state2["cults"])


async def test_three_offers_become_devotee(client):
    h = await adult_headers(client, "信众")
    state = (await client.get("/v1/religion", headers=h)).json()
    cid = state["cults"][0]["id"]
    await client.post(f"/v1/religion/{cid}/join", headers=h)
    for _ in range(3):
        r = await client.post(f"/v1/religion/{cid}/offer", json={"amount": 0.5}, headers=h)
        assert r.status_code == 200, r.text
    assert r.json()["rank"] == "devotee"


async def test_taboo_changes_favor(client):
    h = await adult_headers(client, "守戒")
    state = (await client.get("/v1/religion", headers=h)).json()
    cid = state["cults"][0]["id"]
    await client.post(f"/v1/religion/{cid}/join", headers=h)
    r = await client.post(f"/v1/religion/{cid}/taboo", json={"observe": True}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["favor"] >= 2


async def test_breaking_taboo_three_times_expels(client):
    h = await adult_headers(client, "逐出")
    state = (await client.get("/v1/religion", headers=h)).json()
    cid = state["cults"][0]["id"]
    await client.post(f"/v1/religion/{cid}/join", headers=h)
    for _ in range(3):
        r = await client.post(f"/v1/religion/{cid}/taboo", json={"observe": False}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "expelled"


async def test_river_cult_not_available_away_from_river(client):
    from conftest import incarnate

    d = await incarnate(client, "齐地信众", age=20.0, location_id="qi_yingqiu")
    h = {"Authorization": "Bearer " + d["token"]}
    state = (await client.get("/v1/religion", headers=h)).json()
    assert all(c["id"] != "river" for c in state["cults"])
    r = await client.post("/v1/religion/river/join", headers=h)
    assert r.status_code == 404
