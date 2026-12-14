"""当前人设与自省：可见、可演化、随年龄显隐。"""

from __future__ import annotations

from conftest import adult_headers, auth_headers


async def test_current_persona_is_visible_for_adult(client):
    headers = await adult_headers(client, "人设")
    data = (await client.get("/v1/persona", headers=headers)).json()
    assert data["stage"] == "adult"
    assert data["traits"]
    assert data["speech"]
    assert data["value"]
    assert data["desire"]
    assert data["canReflect"] is True
    assert data["fingerprint"]


async def test_self_reflection_changes_persona_and_persists(client):
    headers = await adult_headers(client, "省身")
    before = (await client.get("/v1/persona", headers=headers)).json()
    r = await client.post(
        "/v1/persona/reflect",
        json={"text": "我想护住家人，哪怕自己受些委屈。", "locale": "zh"},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["insight"]
    assert body["persona"]["growth"]
    after = (await client.get("/v1/persona", headers=headers)).json()
    assert after["growth"][-1]["text"].startswith("我想护住家人")
    assert before["traits"]  # baseline exists
    assert after["traits"] != before["traits"] or after["growth"]


async def test_infant_persona_is_masked_and_cannot_reflect(client):
    headers = await auth_headers(client, "婴性")
    data = (await client.get("/v1/persona", headers=headers)).json()
    assert data["stage"] == "infant"
    assert data["masked"] is True
    assert data["canReflect"] is False
    assert data["speech"] is None
    r = await client.post("/v1/persona/reflect", json={"text": "我是谁", "locale": "zh"}, headers=headers)
    assert r.status_code == 409


async def test_reflection_can_be_drawn_from_recent_experience(client):
    headers = await adult_headers(client, "经历省身")
    await client.post("/v1/command", json={"text": "看", "locale": "zh"}, headers=headers)
    r = await client.post("/v1/persona/reflect", json={"text": "", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    insight = r.json()["insight"]
    assert insight
    assert "看" in insight or "此间" in insight or "坐了很久" in insight
