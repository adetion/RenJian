"""人设驱动的三条长期牵挂：有限、透明、不靠点击次数。"""

from __future__ import annotations

from conftest import adult_headers, auth_headers


async def test_three_threads_are_visible_and_primary_from_persona(client):
    headers = await adult_headers(client, "三线")
    data = (await client.get("/v1/threads", headers=headers)).json()
    assert len(data["threads"]) == 3
    keys = {t["key"] for t in data["threads"]}
    assert keys == {"desire", "bond", "renown"}
    assert data["primary"] in keys
    assert all(t["max"] == 5 for t in data["threads"])
    assert data["note"]


async def test_age_prevents_long_term_threads(client):
    headers = await auth_headers(client, "幼线")
    assert (await client.get("/v1/threads", headers=headers)).status_code == 409


async def test_meaningful_action_advances_one_thread(client):
    headers = await adult_headers(client, "田愿")
    before = {t["key"]: t["progress"] for t in (await client.get("/v1/threads", headers=headers)).json()["threads"]}
    r = await client.post("/v1/command", json={"text": "我去田里看庄稼。", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    after = {t["key"]: t["progress"] for t in (await client.get("/v1/threads", headers=headers)).json()["threads"]}
    assert after["desire"] > before["desire"]
