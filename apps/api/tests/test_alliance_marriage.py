"""P2.6 盟约影响婚配：盟族候选出现且可成婚。"""

from __future__ import annotations

from conftest import incarnate


async def _player(client, name):
    data = await incarnate(client, name, age=20)
    h = {"Authorization": "Bearer " + data["token"]}
    char = (await client.get("/v1/character", headers=h)).json()["character"]
    ident = (await client.get("/v1/character", headers=h)).json()["identity"]
    est = (await client.get("/v1/family/estate", headers=h)).json()["estate"]
    return h, char, {"zong": est["zong"]["id"], "surname": ident["surname"]}


async def test_allied_zong_candidate_appears_and_marries(client):
    # 找两个异宗玩家结盟
    people = []
    pair = None
    for i in range(12):
        people.append(await _player(client, "盟婚{}".format(i)))
        for j in range(len(people) - 1):
            if (
                people[j][2]["zong"] != people[-1][2]["zong"]
                and people[j][2]["surname"] != people[-1][2]["surname"]
            ):
                pair = (people[j], people[-1])
                break
        if pair:
            break
    assert pair is not None
    (ha, ca, za), (hb, cb, zb) = pair
    r = await client.post("/v1/scene/sync", json={"title": "盟婚席"}, headers=ha)
    fid = r.json()["frame"]["frameId"]
    assert (await client.post("/v1/scene/sync/{}/join".format(fid), headers=hb)).status_code == 200
    r = await client.post("/v1/scene/sync/{}/say".format(fid), json={"text": "结盟", "action": "ally"}, headers=ha)
    assert r.status_code == 200 and r.json()["alliances"], r.text

    r = await client.get("/v1/family/marriage_candidates", headers=ha)
    cands = r.json()["candidates"]
    allied = [c for c in cands if c.get("allied")]
    assert allied, cands
    chosen = allied[0]
    assert chosen["alliedZongName"]
    r = await client.post("/v1/family/marry", json={"locale": "zh", "candidate_id": chosen["candidateId"]}, headers=ha)
    assert r.status_code == 200, r.text
    assert r.json()["spouse"]["name"] == chosen["name"]
