"""P2.4 同席动作：敬酒/争执/结盟 → 旁白 + 关系变化。"""

from __future__ import annotations

from conftest import incarnate


async def _player(client, name):
    data = await incarnate(client, name, age=20)
    headers = {"Authorization": "Bearer " + data["token"]}
    char = (await client.get("/v1/character", headers=headers)).json()["character"]
    return headers, char


async def _frame(client, ha, hb):
    r = await client.post("/v1/scene/sync", json={"title": "动作席"}, headers=ha)
    fid = r.json()["frame"]["frameId"]
    r = await client.post("/v1/scene/sync/{}/join".format(fid), headers=hb)
    assert r.status_code == 200
    return fid


async def test_toast_and_ally_change_relations(client):
    ha, ca = await _player(client, "敬酒者")
    hb, cb = await _player(client, "受酒者")
    fid = await _frame(client, ha, hb)

    r = await client.post(
        "/v1/scene/sync/{}/say".format(fid),
        json={"text": "敬一杯", "action": "toast"},
        headers=ha,
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["action"] == "toast"
    assert data["narration"]
    assert data.get("sceneText"), "动作后应由 Narrator 生成场景更新"
    eff = data["effects"][0]
    assert eff["trust"] > 0
    assert eff["characterId"] == cb["characterId"]

    r = await client.post(
        "/v1/scene/sync/{}/say".format(fid),
        json={"text": "击掌", "action": "ally"},
        headers=ha,
    )
    assert r.status_code == 200, r.text
    assert r.json()["effects"][0]["stage"] == "friend"

    # 席上消息含动作旁白
    r = await client.get("/v1/scene/sync/{}/messages".format(fid), headers=hb)
    msgs = r.json()["messages"]
    assert any(m.get("action") == "ally" and m["text"] == data["narration"] for m in msgs) or any(
        m.get("action") == "ally" for m in msgs
    )


async def test_quarrel_raises_enmity(client):
    ha, _ = await _player(client, "拍案者")
    hb, _ = await _player(client, "被斥者")
    fid = await _frame(client, ha, hb)
    r = await client.post(
        "/v1/scene/sync/{}/say".format(fid),
        json={"text": "拍案", "action": "quarrel"},
        headers=ha,
    )
    assert r.status_code == 200, r.text
    eff = r.json()["effects"][0]
    assert eff["enmity"] > 0
    assert eff["trust"] < 0.1


async def test_invalid_action_rejected(client):
    ha, _ = await _player(client, "乱动者")
    hb, _ = await _player(client, "旁观者")
    fid = await _frame(client, ha, hb)
    r = await client.post(
        "/v1/scene/sync/{}/say".format(fid),
        json={"text": "?", "action": "dance"},
        headers=ha,
    )
    assert r.status_code == 409
