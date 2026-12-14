"""生子/季节回卷不能把玩家自己重算成婴儿。"""

from __future__ import annotations

from sqlalchemy import select

from jiazu_api import family as family_mod, models


async def test_household_age_refresh_never_resets_player(client, session):
    """世界钟回卷（赛季重置/穿越）时，refresh_household_ages 只更新 NPC。"""
    from conftest import auth_headers

    h = await auth_headers(client, "不回生")
    me = (await client.get("/v1/life", headers=h)).json()
    char = await session.get(models.Character, me["character"]["characterId"])
    before = float(char.age_gy or 0.0)
    if char.household_id:
        # 模拟赛季重置后世界历回到 0：旧角色 birth_game_seconds 远在未来。
        await family_mod.refresh_household_ages(session, char.household_id, 0, char.id)
        await session.refresh(char)
        assert float(char.age_gy or 0.0) == before, (before, char.age_gy)


async def test_newborn_child_age_is_baby_not_adult(client):
    from conftest import incarnate

    d = await incarnate(client, "新生儿年龄", age=20.0, gender="male")
    h = {"Authorization": "Bearer " + d["token"]}
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=h)
    await client.post("/v1/family/try_child", json={"locale": "zh"}, headers=h)
    birth = await client.post("/v1/family/birth", json={"locale": "zh"}, headers=h)
    assert birth.status_code == 200, birth.text
    child_id = birth.json()["child"]["characterId"]
    fam = (await client.get("/v1/books/family", headers=h)).json()
    row = next(m for m in fam["lineage"]["members"] if m["characterId"] == child_id)
    assert 0 <= float(row["ageGy"]) < 5, row
    me = (await client.get("/v1/life", headers=h)).json()["character"]
    assert "expecting" not in (me.get("statusFlags") or [])
