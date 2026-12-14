"""P2.1 世界同步帧：多人在同地同席、说话、散席。"""

from __future__ import annotations

from conftest import incarnate


async def _player(client, name):
    data = await incarnate(client, name, age=20)
    headers = {"Authorization": "Bearer " + data["token"]}
    char = (await client.get("/v1/character", headers=headers)).json()["character"]
    return headers, char


async def test_sync_frame_flow(client):
    ha, ca = await _player(client, "设席者")
    hb, cb = await _player(client, "来客")
    hc, cc = await _player(client, "路人")

    resp = await client.post("/v1/scene/sync", json={"title": "同席夜话", "kind": "meet"}, headers=ha)
    assert resp.status_code == 200, resp.text
    frame_id = resp.json()["frame"]["frameId"]
    participants = resp.json()["frame"]["participants"]
    assert len(participants) == 1  # 设席者本人立即在席
    assert participants[0]["characterId"] == ca["characterId"]
    assert resp.json()["frame"]["sceneText"], "同席开场必须由 Narrator 生成"

    resp = await client.get("/v1/scene/sync", headers=hb)
    assert resp.status_code == 200
    frames = resp.json()["frames"]
    assert any(f["frameId"] == frame_id for f in frames), frames

    resp = await client.post("/v1/scene/sync/{}/join".format(frame_id), headers=hb)
    assert resp.status_code == 200, resp.text

    resp = await client.post("/v1/scene/sync/{}/say".format(frame_id), json={"text": "夜里风大。"}, headers=ha)
    assert resp.status_code == 200, resp.text
    resp = await client.post("/v1/scene/sync/{}/say".format(frame_id), json={"text": "把门关上。"}, headers=hb)
    assert resp.status_code == 200, resp.text

    resp = await client.get("/v1/scene/sync/{}/messages".format(frame_id), headers=hb)
    assert resp.status_code == 200, resp.text
    texts = [m["text"] for m in resp.json()["messages"]]
    assert any("夜里风大" in t for t in texts)
    assert any("把门关上" in t for t in texts)
    names = {m["name"] for m in resp.json()["messages"] if m["name"]}
    assert len(names) >= 2

    # 未入席者不能说话/查看
    resp = await client.post("/v1/scene/sync/{}/say".format(frame_id), json={"text": "我也在。"}, headers=hc)
    assert resp.status_code == 403
    resp = await client.get("/v1/scene/sync/{}/messages".format(frame_id), headers=hc)
    assert resp.status_code == 403

    # 只有设席者能散席
    resp = await client.post("/v1/scene/sync/{}/close".format(frame_id), headers=hb)
    assert resp.status_code == 403
    resp = await client.post("/v1/scene/sync/{}/close".format(frame_id), headers=ha)
    assert resp.status_code == 200
    assert resp.json()["state"] == "closed"

    resp = await client.post("/v1/scene/sync/{}/say".format(frame_id), json={"text": "人走了。"}, headers=ha)
    assert resp.status_code == 409


async def test_join_twice_conflict(client):
    ha, _ = await _player(client, "再说者")
    resp = await client.post("/v1/scene/sync", json={"title": "小席"}, headers=ha)
    frame_id = resp.json()["frame"]["frameId"]
    resp = await client.post("/v1/scene/sync/{}/join".format(frame_id), headers=ha)
    assert resp.status_code == 409


async def test_table_close_leaves_favor_ledger(client):
    from conftest import adult_headers

    host = await adult_headers(client, "席主")
    guest = await adult_headers(client, "席客")
    frame = (await client.post("/v1/scene/sync", json={"title": "同席验收", "kind": "meet", "locale": "zh"}, headers=host)).json()["frame"]["frameId"]
    await client.post(f"/v1/scene/sync/{frame}/join", headers=guest)
    r = await client.post(f"/v1/scene/sync/{frame}/close", headers=host)
    assert r.status_code == 200, r.text
    ledger = (await client.get("/v1/drama", headers=guest)).json()["ledger"]
    assert any("同席之谊" in x.get("note", "") for x in ledger)
