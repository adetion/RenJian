"""异步社交契约：创立、接收、接受、进入人情账。"""

from __future__ import annotations

from conftest import adult_headers


async def test_contract_create_and_accept(client):
    a = await adult_headers(client, "契约甲")
    b = await adult_headers(client, "契约乙")
    b_id = (await client.get("/v1/life", headers=b)).json()["character"]["characterId"]
    r = await client.post("/v1/contracts", json={"targetId": b_id, "kind": "loan", "terms": "秋后还一斗粟。"}, headers=a)
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    inc = (await client.get("/v1/contracts", headers=b)).json()["incoming"]
    assert any(x["id"] == cid for x in inc)
    acc = await client.post(f"/v1/contracts/{cid}/respond", json={"accept": True}, headers=b)
    assert acc.status_code == 200, acc.text
    assert acc.json()["status"] == "accepted"
    state = (await client.get("/v1/drama", headers=a)).json()
    assert any("一斗粟" in x["note"] for x in state["ledger"])
