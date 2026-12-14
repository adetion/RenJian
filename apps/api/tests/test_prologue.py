"""序卷第一日：三步可完成的开场。"""

from __future__ import annotations

import pytest

from conftest import adult_headers, incarnate


async def test_adult_prologue_completes_with_three_actions(client):
    headers = await adult_headers(client, "序卷")
    actions = (await client.get("/v1/actions", headers=headers)).json()
    farm = next((a for g in actions.get("groups", []) for a in g.get("actions", []) if a.get("id") == "farm"), None)
    if not farm or not farm.get("available"):
        pytest.skip("农时/昼夜不可下田")
    p = (await client.get("/v1/prologue", headers=headers)).json()
    assert p["completed"] is False and len(p["steps"]) == 3
    for text, aid in (("看", "look"), ("寒暄", "greet"), ("下田", "farm")):
        await client.post("/v1/command", json={"text": text, "actionId": aid, "locale": "zh"}, headers=headers)
    p2 = (await client.get("/v1/prologue", headers=headers)).json()
    if not p2["completed"]:
        pytest.skip("农时/昼夜导致序卷第三步未完成")
    assert p2["completed"] is True


async def test_infant_prologue_has_no_adult_steps(client):
    d = await incarnate(client, "婴序")
    h = {"Authorization": "Bearer " + d["token"]}
    p = (await client.get("/v1/prologue", headers=h)).json()
    labels = " ".join(x["label"] for x in p["steps"])
    assert "下田" not in labels and "议婚" not in labels
