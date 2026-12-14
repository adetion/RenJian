"""P1 家族最小：宗/族/家 + 父/母 NPC + 谱系边 + 家谱册。"""

from __future__ import annotations

from conftest import adult_headers, auth_headers


async def test_family_book_has_parents_and_lineage(client):
    headers = await auth_headers(client, "家谱")
    resp = await client.get("/v1/books/family", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    lin = data["lineage"]
    assert lin["zongId"] and lin["familyId"] and lin["householdId"]
    assert lin["zongName"] and lin["familyName"]
    members = lin["members"]
    assert len(members) >= 3, members
    relations = {m["relation"] for m in members}
    assert "父" in relations and "母" in relations and "我" in relations
    # 父母为 NPC，我 不是
    me = next(m for m in members if m["relation"] == "我")
    assert me["isNpc"] is False
    assert any(m["isNpc"] for m in members if m["relation"] in ("父", "母"))
    assert len(lin["edges"]) >= 2
    assert len({e["role"] for e in lin["edges"]}) == 2


async def test_family_tables_persisted(client, session):
    from sqlalchemy import func, select

    from jiazu_api import models

    headers = await auth_headers(client, "族人")
    resp = await client.get("/v1/books/family", headers=headers)
    assert resp.status_code == 200

    for model in (models.Zong, models.Family, models.Household, models.LineageEdge):
        count = (await session.execute(select(func.count()).select_from(model))).scalar_one()
        assert count >= 1, model.__tablename__


async def test_parents_not_in_encounters(session, client):
    from sqlalchemy import select

    from jiazu_api import models

    headers = await adult_headers(client, "遇人")
    resp = await client.get("/v1/encounters", headers=headers)
    assert resp.status_code == 200
    encounters = resp.json().get("encounters", [])
    # 真实玩家匹配必须排除 NPC 父母
    assert all(e.get("kind") != "player" for e in encounters), encounters
    parent_ids = {
        c.id
        for c in (
            await session.execute(select(models.Character).where(models.Character.is_npc.is_(True)))
        ).scalars()
    }
    assert parent_ids, "应已生成父母 NPC"
    assert not (parent_ids & {e.get("strangerId") for e in encounters})


async def test_family_after_rebirth(client):
    headers = await auth_headers(client, "转世家")
    resp = await client.post("/v1/life/skip", json={"years": 60, "locale": "zh"}, headers=headers)
    assert resp.status_code == 200 and resp.json()["alive"] is False
    resp = await client.post("/v1/life/rebirth", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    resp = await client.get("/v1/books/family", headers=headers)
    assert resp.status_code == 200, resp.text
    members = resp.json()["lineage"]["members"]
    assert len(members) >= 3
    assert any(m["relation"] == "我" for m in members)


async def test_family_timeline_available(client):
    from conftest import adult_headers

    h = await adult_headers(client, "家史线")
    r = await client.get("/v1/family/timeline", headers=h)
    assert r.status_code == 200, r.text
    assert "entries" in r.json()
