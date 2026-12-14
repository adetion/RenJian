"""P2.16 行路：地点图、邻地移动、跨地点隔离。"""

from __future__ import annotations

from conftest import adult_headers, auth_headers, incarnate


async def test_locations_and_neighbor_move(client):
    headers = await adult_headers(client, "行路")
    data = (await client.get("/v1/locations", headers=headers)).json()
    assert data["locationId"] == "li_feng"
    assert len(data["all"]) >= 3
    assert any(n["locationId"] == "hao_jing" for n in data["neighbors"])

    r = await client.post("/v1/move", json={"locationId": "hao_jing"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["location"]["locationId"] == "hao_jing"
    assert (await client.get("/v1/locations", headers=headers)).json()["locationId"] == "hao_jing"

    # 镐京 → 洛邑 相邻
    r = await client.post("/v1/move", json={"locationId": "luo_yi"}, headers=headers)
    assert r.status_code == 200, r.text


async def test_move_to_non_neighbor_rejected(client):
    headers = await adult_headers(client, "跳地")
    r = await client.post("/v1/move", json={"locationId": "luo_yi"}, headers=headers)
    assert r.status_code == 409


async def test_encounters_respect_location(client):
    ha = await adult_headers(client, "甲地")
    b = await incarnate(client, "乙地", age=20)
    hb = {"Authorization": "Bearer " + b["token"]}
    b_char = (await client.get("/v1/character", headers=hb)).json()["character"]
    # 甲移到镐京，乙仍在丰里：乙不应该在可遇之人里看到甲（真实玩家）
    assert (await client.post("/v1/move", json={"locationId": "hao_jing"}, headers=ha)).status_code == 200
    enc = (await client.get("/v1/encounters", headers=hb)).json()["encounters"]
    assert all(e.get("strangerId") != b_char["characterId"] for e in enc)
    assert all(e.get("kind") != "player" for e in enc), enc


async def test_travel_to_state_and_travel_event(client):
    headers = await adult_headers(client, "远行")
    # 丰里→镐京→洛邑→齐
    for target in ("hao_jing", "luo_yi", "qi_yingqiu"):
        r = await client.post("/v1/move", json={"locationId": target}, headers=headers)
        assert r.status_code == 200, r.text
    assert r.json()["location"]["name"].startswith("齐")
    ev = r.json().get("travelEvent")
    if ev is not None:
        assert ev.get("kind") and ev.get("text")
    # 事件写入编年
    book = (await client.get("/v1/books/chronicle", headers=headers)).json()
    assert any(e.get("type") == "character.moved" for e in book["entries"])
