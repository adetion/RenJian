"""P1.3 缘法轮回：有后代时优先投生回自己家；无后代则随机。"""

from __future__ import annotations

from conftest import adult_headers


async def _die(client, headers):
    resp = await client.post("/v1/life/skip", json={"years": 60, "locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


async def test_rebirth_into_lineage(client, session):
    headers = await adult_headers(client, "香火")
    assert (await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)).status_code == 200
    resp = await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    assert resp.status_code == 200, resp.text
    child_id = resp.json()["child"]["characterId"]

    # 记录孩子所在户
    fam = (await client.get("/v1/books/family", headers=headers)).json()["lineage"]
    household = fam["householdId"]

    data = await _die(client, headers)
    assert data["alive"] is False
    # 让 NPC 子女在死亡时已成年且在世；跳过 60 年可能让 NPC 子女随机寿终或迁户，
    # 因此以死亡后的实际户为准，避免「缘法轮回」测试偶发失败。
    from jiazu_api import models
    child = await session.get(models.Character, child_id)
    if child.life_state != "alive":
        child.life_state = "alive"
        child.death_game_seconds = None
    death_s = int(data["settlement"]["deathGameSeconds"])
    child.birth_game_seconds = min(int(child.birth_game_seconds or 0), death_s - 20 * 31_556_952)
    child.birth_gy = int(child.birth_game_seconds // 31_556_952)
    household = child.household_id or household
    await session.commit()
    resp = await client.post("/v1/life/rebirth", json={"locale": "zh", "continueLineage": True}, headers=headers)
    assert resp.status_code == 200, resp.text
    reb = resp.json()
    assert reb["mode"] == "lineage", reb
    assert reb["lineage"]["descendantOf"]
    assert reb["lineage"]["parents"]["father"] and reb["lineage"]["parents"]["mother"]
    assert reb["character"]["isFirstLife"] is False

    # 新角色应在自己后代的户里；家谱中父/母为后代与其配偶
    resp = await client.get("/v1/books/family", headers=headers)
    lin = resp.json()["lineage"]
    assert lin["householdId"] == household
    rels = {m["relation"] for m in lin["members"]}
    assert "我" in rels and "父" in rels and "母" in rels
    # 旧角色（祖辈）不会作为同户成员出现在新家谱里
    names = [m["name"] for m in lin["members"]]
    assert reb["character"]["name"] in names


async def test_rebirth_random_without_children(client):
    headers = await adult_headers(client, "无后")
    await _die(client, headers)
    resp = await client.post("/v1/life/rebirth", json={"locale": "zh", "continueLineage": True}, headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["mode"] == "random"
    assert resp.json()["lineage"] is None


async def test_default_rebirth_creates_fresh_household_and_consistent_parent_ages(client, session):
    """默认转世必须新建一户，不得复用上一世父母/亲属/住地；父母年龄必须大于子女。"""
    from sqlalchemy import select
    from jiazu_api import models

    headers = await adult_headers(client, "新户转世")
    life = (await client.get("/v1/life", headers=headers)).json()
    old_id = life["character"]["characterId"]
    old = await session.get(models.Character, old_id)
    old_hh = old.household_id
    data = await _die(client, headers)
    assert data["alive"] is False

    reb = await client.post("/v1/life/rebirth", json={"locale": "zh"}, headers=headers)
    assert reb.status_code == 200, reb.text
    out = reb.json()
    assert out.get("mode") == "random", out
    new_id = out["character"]["characterId"]
    new = await session.get(models.Character, new_id)
    assert new.household_id and new.household_id != old_hh
    assert new_id != old_id
    old_identity = await session.get(models.Identity, old.identity_id)
    new_identity = await session.get(models.Identity, new.identity_id)
    assert old_identity is not None and new_identity is not None
    assert new_identity.home_town != old_identity.home_town

    # 新户里不应再有上一世角色
    members = list((await session.execute(select(models.Character).where(models.Character.household_id == new.household_id))).scalars().all())
    assert all(m.id != old_id for m in members)

    # 新身份的父母必须比新角色年长至少 16 岁；父母当前年龄应落在可生育区间
    edges = list((await session.execute(select(models.LineageEdge).where(models.LineageEdge.child_identity_id == new.identity_id))).scalars().all())
    assert edges
    for edge in edges:
        pi = await session.get(models.Identity, edge.parent_identity_id)
        assert pi is not None and pi.birth_gy <= int(new.birth_gy) - 16
        parent = (await session.execute(select(models.Character).where(models.Character.identity_id == pi.id))).scalars().first()
        assert parent is not None
        assert 16.0 <= float(parent.age_gy or 0.0) <= 45.0


async def test_death_does_not_auto_rebirth(client, session):
    """死亡后必须由玩家显式调用 /v1/life/rebirth；任何 GET 不能自动生成新角色。"""
    from sqlalchemy import select
    from jiazu_api import models
    headers = await adult_headers(client, "不自动")
    life = (await client.get("/v1/life", headers=headers)).json()
    player_id = (await session.get(models.Character, life["character"]["characterId"])).player_id
    await _die(client, headers)
    before = list((await session.execute(select(models.Character).where(models.Character.player_id == player_id))).scalars().all())
    # 反复读接口，不应自动重生
    for _ in range(3):
        await client.get("/v1/life", headers=headers)
        await client.get("/v1/family/lifecycle", headers=headers)
    after = list((await session.execute(select(models.Character).where(models.Character.player_id == player_id))).scalars().all())
    assert len(after) == len(before)
    assert not any(c.life_state == "alive" for c in after)
