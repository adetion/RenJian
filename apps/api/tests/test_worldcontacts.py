"""故交簿：同地相识、重复拒绝、除名。"""

from __future__ import annotations

from conftest import incarnate


async def test_contacts_add_list_remove(client):
    a = await incarnate(client, "故交甲", age=20.0)
    b = await incarnate(client, "故交乙", age=20.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    target = b["character"]["characterId"]
    added = await client.post("/v1/world/contacts", json={"targetCharacterId": target}, headers=ha)
    assert added.status_code == 200, added.text
    again = await client.post("/v1/world/contacts", json={"targetCharacterId": target}, headers=ha)
    assert again.status_code == 409, again.text
    listed = (await client.get("/v1/world/contacts", headers=ha)).json()["contacts"]
    assert any(x["characterId"] == target for x in listed)
    removed = await client.delete(f"/v1/world/contacts/{target}", headers=ha)
    assert removed.status_code == 200, removed.text
    assert not (await client.get("/v1/world/contacts", headers=ha)).json()["contacts"]
