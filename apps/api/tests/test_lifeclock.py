"""人生时钟：童年 10 分钟/年、少年 1 小时/年、此后原速率。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from jiazu_api.lifeclock import CHILDHOOD_END, YOUTH_END, accelerated_age


def test_accelerated_age_boundaries():
    anchor = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert abs(accelerated_age(0.0, anchor, anchor + timedelta(minutes=10)) - 1.0) < 0.01
    assert abs(accelerated_age(0.0, anchor, anchor + timedelta(hours=1)) - 6.0) < 0.01
    assert abs(accelerated_age(0.0, anchor, anchor + timedelta(hours=2)) - 7.0) < 0.01
    assert abs(accelerated_age(0.0, anchor, anchor + timedelta(hours=9)) - YOUTH_END) < 0.01
    # 14–15 岁为原世界速率的 10 倍；15 岁以后恢复原速率
    at14 = accelerated_age(14.0, anchor, anchor + timedelta(hours=1))
    assert abs(at14 - 14.2778) < 0.01
    at15 = accelerated_age(14.0, anchor, anchor + timedelta(hours=4))
    assert at15 >= 15.0
    after = accelerated_age(15.0, anchor, anchor + timedelta(hours=1))
    assert abs(after - (15.0 + (60.0 / 90.0) / 24.0)) < 0.01


async def test_age_follows_world_time_not_personal_acceleration(session):
    from jiazu_api import models
    from jiazu_api.lifeclock import ensure_current_age
    from jiazu_api.repositories import CharacterRepo, IdentityRepo, PlayerRepo
    from jiazu_api.routes import game_seconds_now

    player, soul = await PlayerRepo(session).create_player("同步人生")
    ident = await IdentityRepo(session).claim_identity(player.id)
    char = await CharacterRepo(session).create_character(
        player_id=player.id, soul_id=soul.id, identity=ident, game_seconds=10**9
    )
    # 出生在世界当前年；年龄应接近 0，而不是按现实分钟加速
    char.birth_game_seconds = game_seconds_now()
    char.birth_gy = int(char.birth_game_seconds // 31_556_952)
    char.age_gy = 0.0
    age = await ensure_current_age(session, char)
    assert 0 <= age < 0.1


async def test_family_book_uses_life_age_not_world_age(session, client):
    """回归：顶栏 14 岁、家谱 91 岁。玩家成员必须以 age_gy 为唯一口径。"""
    from conftest import incarnate

    data = await incarnate(client, "岁月", age=14.0)
    headers = {"Authorization": "Bearer " + data["token"]}
    from jiazu_api import models

    char = await session.get(models.Character, data["character"]["characterId"])
    # 以世界历为准：出生在 14 个游戏年前
    from jiazu_api.routes import game_seconds_now
    char.birth_game_seconds = game_seconds_now() - 14 * 31_556_952
    char.birth_gy = int(char.birth_game_seconds // 31_556_952)
    char.age_gy = 14.0
    await session.commit()
    book = (await client.get("/v1/books/family", headers=headers)).json()
    me = next(m for m in book["lineage"]["members"] if m["relation"] == "我")
    assert abs(float(me["ageGy"]) - 14.0) < 0.2, me
    life = (await client.get("/v1/life", headers=headers)).json()
    assert abs(float(life["character"]["ageGy"]) - 14.0) < 0.2


async def test_family_book_never_shows_impossible_npc_age(session, client):
    """旧数据中 100+ 的 NPC 不能在活人家谱里被当成真实年龄展示。"""
    from conftest import incarnate
    from jiazu_api import models

    data = await incarnate(client, "百岁", age=20.0)
    headers = {"Authorization": "Bearer " + data["token"]}
    book = (await client.get("/v1/books/family", headers=headers)).json()
    parent_row = next(m for m in book["lineage"]["members"] if m["relation"] == "父")
    parent = await session.get(models.Character, parent_row["characterId"])
    assert parent is not None
    parent.age_gy = 150.0
    parent.birth_gy = 0
    parent.birth_game_seconds = 0
    await session.commit()
    book2 = (await client.get("/v1/books/family", headers=headers)).json()
    ages = [m.get("ageGy") for m in book2["lineage"]["members"] if m.get("ageGy") is not None]
    assert all(float(a) <= 95 for a in ages), ages
    parent_row2 = next(m for m in book2["lineage"]["members"] if m["characterId"] == parent.id)
    assert parent_row2["ageUnknown"] is True


async def test_offline_time_passes_through_accelerated_clock(session):
    from datetime import datetime, timedelta, timezone

    from jiazu_api import models
    from jiazu_api.lifeclock import ensure_current_age
    from jiazu_api.repositories import CharacterRepo, IdentityRepo, PlayerRepo

    player, soul = await PlayerRepo(session).create_player("离线年华")
    ident = await IdentityRepo(session).claim_identity(player.id)
    char = await CharacterRepo(session).create_character(
        player_id=player.id, soul_id=soul.id, identity=ident, game_seconds=10**9
    )
    start = datetime.now(timezone.utc) - timedelta(minutes=10)
    char.life_anchor_age_gy = 0.0
    char.life_anchor_real_ts = start
    age1 = await ensure_current_age(session, char)
    assert 0.9 <= age1 <= 1.1, age1
    # 模拟离线两小时：不登录也按现实时间推进
    char.life_anchor_real_ts = datetime.now(timezone.utc) - timedelta(hours=2)
    age2 = await ensure_current_age(session, char)
    assert 6.9 <= age2 <= 7.1, age2
