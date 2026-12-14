"""开放世界运行指标/worker 头。"""

from __future__ import annotations

from conftest import incarnate


async def test_worker_header_and_infra(client):
    d = await incarnate(client, "指标人", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    r = await client.get("/healthz")
    assert r.headers.get("X-Worker-Pid")
    data = await client.get("/v1/world/infra", headers=h)
    assert data.status_code == 200, data.text
    obj = data.json()
    assert obj["workerPid"]
    assert "onlinePresence" in obj and "realtime" in obj
    assert "reachable" in obj["realtime"]
