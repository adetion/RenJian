"""地方委托：领受、完成、地方状态改变。"""

from __future__ import annotations

from sqlalchemy import select


from jiazu_api import models
from conftest import incarnate


async def test_local_task_accept_complete_and_state(client, session):
    d = await incarnate(client, "受委人", age=22.0)
    h = {"Authorization": "Bearer " + d["token"]}
    data = (await client.get("/v1/world/tasks", headers=h)).json()
    assert data["tasks"], data
    local = next(t for t in data["tasks"] if not t.get("targetRegionId"))
    region = local["regionId"]
    before = (await session.execute(select(models.WorldRegionState).where(models.WorldRegionState.region_id == region))).scalars().first()
    accepted = await client.post(f"/v1/world/tasks/{local['taskId']}/accept", headers=h)
    assert accepted.status_code == 200, accepted.text
    done = await client.post(f"/v1/world/tasks/{local['taskId']}/complete", headers=h)
    assert done.status_code == 200, done.text
    after = done.json()["task"]
    assert after["status"] == "completed"
    row = await session.get(models.WorldTask, local["taskId"])
    assert row.status == "completed"
    state = (await session.execute(select(models.WorldRegionState).where(models.WorldRegionState.region_id == region))).scalars().first()
    assert state is not None
    if before is not None:
        assert float(state.prosperity) >= float(before.prosperity)


async def test_tasks_are_era_scoped_and_not_fantasy(client):
    d = await incarnate(client, "委托甲", age=22.0)
    h = {"Authorization": "Bearer " + d["token"]}
    data = (await client.get("/v1/world/tasks", headers=h)).json()
    assert 1 <= len(data["tasks"]) <= 6
    for t in data["tasks"]:
        assert t["kind"] in {"corvee", "post", "relief", "escort", "water", "rite"}
        assert t["title"] and t["body"]


async def test_local_task_has_followup_chain(client):
    d = await incarnate(client, "后续人", age=22.0)
    h = {"Authorization": "Bearer " + d["token"]}
    data = (await client.get("/v1/world/tasks", headers=h)).json()
    local = next(t for t in data["tasks"] if not t.get("targetRegionId"))
    await client.post(f"/v1/world/tasks/{local['taskId']}/accept", headers=h)
    done = await client.post(f"/v1/world/tasks/{local['taskId']}/complete", headers=h)
    assert done.status_code == 200, done.text
    nxt = done.json().get("nextTask")
    assert nxt and nxt["chainStep"] == 2 and nxt["status"] == "claimed", done.text
    second = await client.post(f"/v1/world/tasks/{nxt['taskId']}/complete", headers=h)
    assert second.status_code == 200, second.text
    assert second.json().get("nextTask") is None


def test_era_tasks_cover_all_modules_and_use_period_institutions():
    from jiazu_api import era_tasks, stages
    assert len(era_tasks.ERA_TASK_TEMPLATES) == 20
    assert era_tasks.validate() == []
    for module in stages.MODULES:
        mid = module[0]
        rows = era_tasks.templates_for(mid)
        assert len(rows) >= 3
        assert all(kind in era_tasks.VALID_KINDS for kind, *_ in rows)
        assert all(title and body for _, title, body, *_ in rows)
