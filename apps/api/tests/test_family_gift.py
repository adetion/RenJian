"""P2.10 族产往来：盟族/同族玩家之间赠贝。"""

from __future__ import annotations

from conftest import incarnate


async def _player(client, name):
    d = await incarnate(client, name, age=20)
    h = {"Authorization": "Bearer " + d["token"]}
    est = (await client.get("/v1/family/estate", headers=h)).json()["estate"]
    return h, d["character"], est


async def _allied_pair(client):
    people = []
    for i in range(14):
        people.append(await _player(client, "赠{}".format(i)))
        for j in range(len(people) - 1):
            if people[j][2]["zong"]["id"] != people[-1][2]["zong"]["id"]:
                (ha, ca, ea), (hb, cb, eb) = people[j], people[-1]
                r = await client.post("/v1/scene/sync", json={"title": "赠"}, headers=ha)
                fid = r.json()["frame"]["frameId"]
                await client.post("/v1/scene/sync/{}/join".format(fid), headers=hb)
                r = await client.post("/v1/scene/sync/{}/say".format(fid), json={"text": "盟", "action": "ally"}, headers=ha)
                if r.status_code == 200 and r.json().get("alliances"):
                    return (ha, ca, ea), (hb, cb, eb)
    raise AssertionError("未找到异宗可结盟玩家")


async def test_gift_between_allied_players(client):
    (ha, ca, _), (hb, cb, _) = await _allied_pair(client)
    # 结盟本身会注入互助贝（+2/户），赠予前重新取一次家产
    ea = (await client.get("/v1/family/estate", headers=ha)).json()["estate"]
    eb = (await client.get("/v1/family/estate", headers=hb)).json()["estate"]
    src_before = ea["household"]["wealthBei"]
    dst_before = eb["household"]["wealthBei"]
    r = await client.post(
        "/v1/family/gift",
        json={"targetCharacterId": cb["characterId"], "amountBei": 3},
        headers=ha,
    )
    assert r.status_code == 200, r.text
    assert r.json()["toName"] == cb["name"]
    ea1 = (await client.get("/v1/family/estate", headers=ha)).json()["estate"]
    eb1 = (await client.get("/v1/family/estate", headers=hb)).json()["estate"]
    assert ea1["household"]["wealthBei"] == round(src_before - 3, 2)
    assert eb1["household"]["wealthBei"] == round(dst_before + 3, 2)


async def test_gift_to_stranger_rejected(client):
    ha, ca, _ = await _player(client, "独赠")
    hb, cb, _ = await _player(client, "路人")
    # 未结盟、不同宗 → 拒绝
    if (await client.get("/v1/family/estate", headers=ha)).json()["estate"]["zong"]["id"] != (
        await client.get("/v1/family/estate", headers=hb)
    ).json()["estate"]["zong"]["id"]:
        r = await client.post(
            "/v1/family/gift",
            json={"targetCharacterId": cb["characterId"], "amountBei": 1},
            headers=ha,
        )
        assert r.status_code == 409
