"""P2.5+ 盟约生效：互助贝入账、解盟。"""

from __future__ import annotations


async def _player(client, name):
    from conftest import incarnate

    data = await incarnate(client, name, age=20)
    headers = {"Authorization": "Bearer " + data["token"]}
    char = (await client.get("/v1/character", headers=headers)).json()["character"]
    estate = (await client.get("/v1/family/estate", headers=headers)).json()["estate"]
    return headers, char, estate


async def test_alliance_support_and_break(client):
    people = []
    for i in range(12):
        people.append(await _player(client, "盟效{}".format(i)))
        for j in range(len(people) - 1):
            if people[j][2]["zong"]["id"] != people[-1][2]["zong"]["id"]:
                (ha, ca, ea), (hb, cb, eb) = people[j], people[-1]
                break
        else:
            continue
        break
    else:
        raise AssertionError("未找到异宗玩家")

    wealth_a0 = ea["household"]["wealthBei"]
    wealth_b0 = eb["household"]["wealthBei"]

    r = await client.post("/v1/scene/sync", json={"title": "盟效席"}, headers=ha)
    fid = r.json()["frame"]["frameId"]
    assert (await client.post("/v1/scene/sync/{}/join".format(fid), headers=hb)).status_code == 200
    r = await client.post(
        "/v1/scene/sync/{}/say".format(fid), json={"text": "结盟", "action": "ally"}, headers=ha
    )
    assert r.status_code == 200 and r.json()["alliances"]

    ea1 = (await client.get("/v1/family/estate", headers=ha)).json()["estate"]
    eb1 = (await client.get("/v1/family/estate", headers=hb)).json()["estate"]
    assert ea1["household"]["wealthBei"] == round(wealth_a0 + 2.0, 2)
    assert eb1["household"]["wealthBei"] == round(wealth_b0 + 2.0, 2)

    al_id = r.json()["alliances"][0]["allianceId"]
    r = await client.post("/v1/family/alliances/{}/break".format(al_id), headers=ha)
    assert r.status_code == 200 and r.json()["state"] == "broken"
    rows = (await client.get("/v1/family/alliances", headers=ha)).json()["alliances"]
    assert rows == []
    # 再次解盟 → 409
    r = await client.post("/v1/family/alliances/{}/break".format(al_id), headers=ha)
    assert r.status_code == 409


async def test_alliance_break_has_cooldown(client):
    people = []
    pair = None
    for i in range(14):
        people.append(await _player(client, "盟冷{}".format(i)))
        for j in range(len(people) - 1):
            if people[j][2]["zong"]["id"] != people[-1][2]["zong"]["id"]:
                pair = (people[j], people[-1])
                break
        if pair:
            break
    assert pair is not None
    (ha, ca, ea), (hb, cb, eb) = pair
    r = await client.post("/v1/scene/sync", json={"title": "冷"}, headers=ha)
    fid = r.json()["frame"]["frameId"]
    await client.post("/v1/scene/sync/{}/join".format(fid), headers=hb)
    r = await client.post("/v1/scene/sync/{}/say".format(fid), json={"text": "盟", "action": "ally"}, headers=ha)
    al = r.json()["alliances"][0]
    assert (await client.post("/v1/family/alliances/{}/break".format(al["allianceId"]), headers=ha)).status_code == 200

    # 冷却中再结盟：不应产生新盟
    r = await client.post("/v1/scene/sync/{}/say".format(fid), json={"text": "再盟", "action": "ally"}, headers=ha)
    assert r.status_code == 200
    assert not r.json().get("alliances")
    assert (await client.get("/v1/family/alliances", headers=ha)).json()["alliances"] == []
