"""P2.5 家族盟约：同席「结盟」→ 两宗盟约，幂等。"""

from __future__ import annotations

from conftest import incarnate


async def _player(client, name):
    data = await incarnate(client, name, age=20)
    headers = {"Authorization": "Bearer " + data["token"]}
    char = (await client.get("/v1/character", headers=headers)).json()["character"]
    estate = (await client.get("/v1/family/estate", headers=headers)).json()["estate"]
    return headers, char, estate["zong"]["id"]


async def _pair_different_zong(client):
    people = []
    for i in range(12):
        people.append(await _player(client, "盟{}".format(i)))
        for j in range(len(people) - 1):
            if people[j][2] != people[-1][2]:
                return people[j], people[-1]
    raise AssertionError("未找到两个不同宗的玩家")


async def test_sync_ally_forms_clan_alliance(client):
    (ha, ca, za), (hb, cb, zb) = await _pair_different_zong(client)
    r = await client.post("/v1/scene/sync", json={"title": "结盟席"}, headers=ha)
    fid = r.json()["frame"]["frameId"]
    assert (await client.post("/v1/scene/sync/{}/join".format(fid), headers=hb)).status_code == 200

    r = await client.post(
        "/v1/scene/sync/{}/say".format(fid), json={"text": "结盟", "action": "ally"}, headers=ha
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["alliances"], data
    assert "结盟" in data["narration"]

    for headers in (ha, hb):
        rows = (await client.get("/v1/family/alliances", headers=headers)).json()["alliances"]
        assert len(rows) == 1, rows
        assert rows[0]["state"] == "active"
        assert rows[0]["withZongName"]

    # 幂等：再结一次不新增
    r = await client.post(
        "/v1/scene/sync/{}/say".format(fid), json={"text": "再盟", "action": "ally"}, headers=ha
    )
    assert r.status_code == 200
    rows = (await client.get("/v1/family/alliances", headers=ha)).json()["alliances"]
    assert len(rows) == 1


async def test_alliance_without_zong_is_noop(client):
    ha, ca, _ = await _player(client, "独宗者")
    rows = (await client.get("/v1/family/alliances", headers=ha)).json()["alliances"]
    assert rows == []
