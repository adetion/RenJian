"""地方结社：朝代语义、立社/入社/公账/贴文/退社。"""

from __future__ import annotations

from jiazu_api import associations, models
from conftest import incarnate


def test_association_kinds_follow_dynasty():
    assert associations.kind_for_module("western_zhou") == "she"
    assert associations.kind_for_module("tang") == "yishe"
    assert associations.kind_for_module("northern_song") == "xiangyue"
    assert associations.kind_for_module("southern_song") == "xiangyue"
    assert associations.kind_for_module("ming") == "hanghui"
    assert associations.kind_for_module("qing") == "hanghui"
    assert associations.kind_for_module("republic") == "tongxianghui"
    assert len(associations.KIND_BY_MODULE) == 20


async def test_association_create_join_contribute_post_leave(client, session):
    a = await incarnate(client, "社甲", age=22.0)
    b = await incarnate(client, "社乙", age=22.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    made = await client.post("/v1/world/associations", json={"name": "丰里社", "purpose": "共修井渠"}, headers=ha)
    assert made.status_code == 200, made.text
    data = made.json()["association"]
    assert data["kind"] == "she"
    aid = data["associationId"]
    assert data["members"][0]["role"] == "leader"

    joined = await client.post(f"/v1/world/associations/{aid}/join", headers=hb)
    assert joined.status_code == 200, joined.text
    assert {m["characterId"] for m in joined.json()["association"]["members"]} == {
        a["character"]["characterId"], b["character"]["characterId"]
    }

    posted = await client.post(f"/v1/world/associations/{aid}/posts", json={"text": "明日修渠。"}, headers=hb)
    assert posted.status_code == 200, posted.text
    listed = await client.get(f"/v1/world/associations/{aid}/posts", headers=ha)
    assert any(p["text"] == "明日修渠。" for p in listed.json()["posts"])

    ca = await session.get(models.Character, a["character"]["characterId"])
    household = await session.get(models.Household, ca.household_id)
    household.wealth_bei = 20.0
    await session.commit()
    contrib = await client.post(f"/v1/world/associations/{aid}/contribute", json={"amount": 1.5}, headers=ha)
    assert contrib.status_code == 200, contrib.text
    assert contrib.json()["treasuryBei"] >= 1.5

    left = await client.post(f"/v1/world/associations/{aid}/leave", headers=hb)
    assert left.status_code == 200, left.text
    mine = await client.get("/v1/world/associations/mine", headers=hb)
    assert mine.json()["association"] is None


async def test_association_public_work_contributions(client, session):
    a = await incarnate(client, "社公甲", age=22.0)
    b = await incarnate(client, "社公乙", age=22.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    made = await client.post("/v1/world/associations", json={"name": "共修社", "purpose": "修桥补路"}, headers=ha)
    aid = made.json()["association"]["associationId"]
    assert (await client.post(f"/v1/world/associations/{aid}/join", headers=hb)).status_code == 200
    for d in (a, b):
        row = await session.get(models.Character, d["character"]["characterId"])
        hh = await session.get(models.Household, row.household_id)
        hh.wealth_bei = 20.0
    await session.commit()
    not_leader = await client.post(f"/v1/world/associations/{aid}/projects", json={"kind": "bridge", "targetBei": 2}, headers=hb)
    assert not_leader.status_code == 409, not_leader.text
    made_p = await client.post(f"/v1/world/associations/{aid}/projects", json={"kind": "bridge", "targetBei": 2}, headers=ha)
    assert made_p.status_code == 200, made_p.text
    pid = made_p.json()["project"]["projectId"]
    first = await client.post(f"/v1/world/associations/{aid}/projects/{pid}/contribute", json={"amount": 1.0}, headers=ha)
    assert first.status_code == 200, first.text
    second = await client.post(f"/v1/world/associations/{aid}/projects/{pid}/contribute", json={"amount": 1.0}, headers=hb)
    assert second.status_code == 200, second.text
    assert second.json()["completed"] is True
    listed = await client.get(f"/v1/world/associations/{aid}/projects", headers=ha)
    assert listed.json()["projects"][0]["status"] == "completed"


async def test_leader_appoints_elder_and_elder_can_start_project(client, session):
    a = await incarnate(client, "社主任", age=22.0)
    b = await incarnate(client, "社老乙", age=22.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    made = await client.post("/v1/world/associations", json={"name": "任免社"}, headers=ha)
    aid = made.json()["association"]["associationId"]
    assert (await client.post(f"/v1/world/associations/{aid}/join", headers=hb)).status_code == 200
    b_id = b["character"]["characterId"]
    promoted = await client.post(f"/v1/world/associations/{aid}/members/{b_id}/role", json={"role": "elder"}, headers=ha)
    assert promoted.status_code == 200, promoted.text
    assert promoted.json()["role"] == "elder"
    # 社老可发起社中公事
    project = await client.post(f"/v1/world/associations/{aid}/projects", json={"kind": "bridge", "targetBei": 2}, headers=hb)
    assert project.status_code == 200, project.text
    # 普通成员不能任免
    c = await incarnate(client, "社众丙", age=22.0)
    hc = {"Authorization": "Bearer " + c["token"]}
    await client.post(f"/v1/world/associations/{aid}/join", headers=hc)
    bad = await client.post(f"/v1/world/associations/{aid}/members/{a['character']['characterId']}/role", json={"role": "elder"}, headers=hc)
    assert bad.status_code == 409, bad.text


def test_project_kinds_follow_era():
    from jiazu_api import associations
    assert associations.PROJECTS_BY_MODULE["western_zhou"] == ["road", "bridge", "well", "dyke", "rite"]
    assert "school" not in associations.PROJECTS_BY_MODULE["western_zhou"]
    assert "school" in associations.PROJECTS_BY_MODULE["northern_song"]
    assert set(associations.PROJECTS_BY_MODULE) == set(associations.KIND_BY_MODULE)
