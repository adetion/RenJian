"""同地公共事件。"""

from __future__ import annotations

from conftest import adult_headers


async def test_community_event_and_contribution(client):
    h = await adult_headers(client, "公事")
    data = (await client.get("/v1/community", headers=h)).json()
    ev = data["event"]
    assert ev["title"] and ev["choices"]
    r = await client.post("/v1/community/contribute", json={"choice": ev["choices"][0]["id"]}, headers=h)
    assert r.status_code == 200, r.text
    cid = (await client.get("/v1/life", headers=h)).json()["character"]["characterId"]
    assert cid in (await client.get("/v1/community", headers=h)).json()["event"]["contributions"]
