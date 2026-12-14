"""今日三事与命途抉择：每天有清晰目标、有可承担后果的选择。"""

from __future__ import annotations

from conftest import adult_headers, incarnate


async def test_daily_tasks_and_action_progress(client):
    headers = await adult_headers(client, "今日")
    daily = (await client.get("/v1/daily", headers=headers)).json()
    assert len(daily["tasks"]) == 3
    r = await client.post("/v1/command", json={"text": "看", "actionId": "look", "locale": "zh"}, headers=headers)
    assert r.status_code == 200
    daily2 = (await client.get("/v1/daily", headers=headers)).json()
    assert daily2["tasks"] != daily["tasks"] or daily2["completed"] is True


async def test_fate_choice_commits_and_clears(client):
    headers = await adult_headers(client, "命途")
    data = (await client.get("/v1/fate", headers=headers)).json()
    assert data["pending"] is not None
    option = data["pending"]["options"][0]["id"]
    r = await client.post("/v1/fate/choose", json={"optionId": option}, headers=headers)
    assert r.status_code == 200, r.text
    after = (await client.get("/v1/fate", headers=headers)).json()
    assert after["pending"] is None


async def test_infant_has_no_fate_choice(client):
    data = await incarnate(client, "婴命")
    h = {"Authorization": "Bearer " + data["token"]}
    fate = (await client.get("/v1/fate", headers=h)).json()
    assert fate["pending"] is None


async def test_daily_letter_weekly_council_monthly_review(client):
    headers = await adult_headers(client, "家书")
    r = (await client.get("/v1/retention", headers=headers)).json()
    assert r["letter"] and r["letter"]["body"]
    assert r["weekly"]["pending"]
    assert r["monthly"]["reviewed"] is True
    option = r["weekly"]["pending"]["options"][0]["id"]
    c = await client.post("/v1/retention/weekly/choose", json={"optionId": option}, headers=headers)
    assert c.status_code == 200, c.text
    after = (await client.get("/v1/retention", headers=headers)).json()
    assert after["weekly"]["pending"] is None
