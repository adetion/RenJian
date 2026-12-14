"""游魂所见：新玩家可体验多步人生选择，只读、不落库。"""

from __future__ import annotations


async def test_spectate_returns_playable_demo(client):
    r = await client.get("/v1/spectate")
    assert r.status_code == 200, r.text
    d = r.json()
    demo = d["demo"]
    assert demo["title"]
    assert len(demo["steps"]) >= 3
    for step in demo["steps"]:
        assert step["scene"]
        assert len(step["choices"]) >= 2
        for c in step["choices"]:
            assert c["label"] and c["result"]
    assert demo["artifact"]["text"]
