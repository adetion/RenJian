"""玩家与家族成员显示名不得重复。"""

from __future__ import annotations

from conftest import incarnate


async def test_player_and_family_names_are_unique(client):
    names = []
    last = None
    for i in range(12):
        d = await incarnate(client, "同名审计{}".format(i))
        h = {"Authorization": "Bearer " + d["token"]}
        names.append(d["character"]["name"])
        last = (d, h)
    assert len(names) == len(set(names)), names
    # 同一户的父母也不重名
    d, h = last
    fam = await client.get("/v1/books/family", headers=h)
    assert fam.status_code == 200
    members = []
    for key in ("father", "mother", "spouse", "children"):
        val = (fam.json() or {}).get(key)
        if isinstance(val, dict):
            members.append(val.get("name"))
        elif isinstance(val, list):
            members.extend(x.get("name") for x in val if isinstance(x, dict))
    members = [x for x in members if x]
    assert len(members) == len(set(members)), members


async def test_player_account_names_are_unique(client):
    a = await incarnate(client, "同名账号")
    b = await incarnate(client, "同名账号")
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    na = (await client.get("/v1/bootstrap", headers=ha)).json()["player"]["name"]
    nb = (await client.get("/v1/bootstrap", headers=hb)).json()["player"]["name"]
    assert na != nb
