"""仓储层测试（不经过 HTTP，直接验证 DB 约束与幂等）。

重点覆盖：
- 一账号一魂；player/soul 关联
- 身份认领：available → active + claims 落库；部分唯一索引防重复
- 四元组（quad_hash）UNIQUE
- 场景/事件/LLM 记账
- 榜文/信匣/关系 upsert 幂等
"""

from __future__ import annotations

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from jiazu_api import models, repositories
from jiazu_api.seed import IDENTITY_SEEDS, full_name_of, quad_hash

pytestmark = pytest.mark.asyncio


async def test_create_player_with_soul(session) -> None:
    repo = repositories.PlayerRepo(session)
    player, soul = await repo.create_player("阿季", device="phone", locale="zh")
    assert player.id.startswith("p_")
    assert player.soul_id == soul.id
    assert soul.player_id == player.id

    fetched = await repo.get(player.id)
    assert fetched is not None and fetched.name == "阿季"
    assert await repo.current_character(player.id) is None


async def test_claim_identity_activates_and_writes_claim(session) -> None:
    player_repo = repositories.PlayerRepo(session)
    ident_repo = repositories.IdentityRepo(session)
    player, _soul = await player_repo.create_player("某甲")

    before = await ident_repo.pool_size()
    identity = await ident_repo.claim_identity(player.id)
    await session.flush()

    assert identity.state == "active"
    claim = await ident_repo.active_claim(identity.id)
    assert claim is not None
    assert claim.state == "active"
    assert claim.player_id == player.id
    after = await ident_repo.pool_size()
    assert after == before - 1


async def test_claim_two_identities_are_distinct(session) -> None:
    player_repo = repositories.PlayerRepo(session)
    ident_repo = repositories.IdentityRepo(session)
    p1, _ = await player_repo.create_player("甲")
    p2, _ = await player_repo.create_player("乙")
    a = await ident_repo.claim_identity(p1.id)
    b = await ident_repo.claim_identity(p2.id)
    assert a.id != b.id
    await session.flush()


async def test_live_claim_partial_unique_index(session) -> None:
    """同一身份不允许两条活认领（uq_claims_identity_live）。"""
    player_repo = repositories.PlayerRepo(session)
    ident_repo = repositories.IdentityRepo(session)
    p1, _ = await player_repo.create_player("甲")
    identity = await ident_repo.claim_identity(p1.id)
    await session.flush()

    dup = models.Claim(
        id=repositories.new_id("cl"),
        identity_id=identity.id,
        player_id=p1.id,
        claim_kind="player",
        state="active",
        fencing=2,
    )
    session.add(dup)
    with pytest.raises(IntegrityError):
        await session.flush()
    await session.rollback()


async def test_quad_hash_is_unique(session) -> None:
    """IDL 四元组唯一：同姓名/籍贯/生年/父名不得重复登记。"""
    seed = IDENTITY_SEEDS[0]
    name = full_name_of(seed)
    qh = quad_hash(name, seed["home_town"], seed["birth_gy"], seed["father_name"])
    dup = models.Identity(
        id="id_dup_test",
        tier="materialized",
        surname=seed["surname"],
        clan_name=seed.get("clan_name", ""),
        given_name=seed["given_name"],
        full_name=name,
        gender=seed["gender"],
        birth_gy=int(seed["birth_gy"]),
        home_town=seed["home_town"],
        father_name=seed["father_name"],
        quad_hash=qh,
        era_tag="pre_qin",
        state="available",
    )
    session.add(dup)
    with pytest.raises(IntegrityError):
        await session.flush()
    await session.rollback()


async def test_seed_pool_is_idempotent(session) -> None:
    """ensure_seed_data 重复执行不产生重复行。"""
    from jiazu_api.seed import ensure_seed_data

    count_before = int((await session.execute(select(func.count(models.Identity.id)))).scalar_one())
    await ensure_seed_data(session)
    await session.flush()
    count_after = int((await session.execute(select(func.count(models.Identity.id)))).scalar_one())
    assert count_after == count_before
    assert count_after >= 30  # 任务要求 ≥30 条西周身份种子


async def test_save_scene_events_and_llm_call(session) -> None:
    player_repo = repositories.PlayerRepo(session)
    ident_repo = repositories.IdentityRepo(session)
    char_repo = repositories.CharacterRepo(session)
    scene_repo = repositories.SceneRepo(session)

    player, soul = await player_repo.create_player("某乙")
    identity = await ident_repo.claim_identity(player.id)
    char = await char_repo.create_character(
        player_id=player.id, soul_id=soul.id, identity=identity
    )
    await session.flush()

    scene = await scene_repo.save_scene(
        character=char,
        player_id=player.id,
        kind="daily",
        locale="zh",
        blocks=[{"scene_id": "scn_x", "body": [{"text": "檐下有雨。"}]}],
        game_seconds=1234,
        command_text="看",
    )
    await scene_repo.append_event(
        event_type="command.executed", payload={"k": "v"}, game_seconds=1234,
        scene_id=scene.id, character_id=char.id,
    )
    await scene_repo.record_llm_call(
        model="mock", prompt_tokens=10, completion_tokens=20, cost_cny=0.0, latency_ms=5,
        scene_id=scene.id, player_id=player.id, character_id=char.id, mock=True,
    )
    await session.flush()

    scenes = await scene_repo.list_scenes(char.id)
    assert len(scenes) == 1 and scenes[0].id == scene.id
    events = await scene_repo.list_events(char.id)
    assert any(e.type == "command.executed" for e in events)

    memories = await char_repo.list_memories(char.id)
    assert memories == []  # 仓储层不自动写记忆（由路由负责）


async def test_board_and_letters(session) -> None:
    social = repositories.SocialRepo(session)
    post = await social.create_post(
        location_id="li_feng", author_character_id=None, author_label="里正",
        text="明日修渠，各家出丁一人。", game_seconds=100,
    )
    listed = await social.list_board("li_feng")
    assert [p.id for p in listed] == [post.id]

    letter = await social.send_letter(
        from_character_id=None, to_character_id="ch_x", sender_label="某",
        body="见字如面。", game_seconds=200,
    )
    inbox = await social.inbox("ch_x")
    assert any(x.id == letter.id for x in inbox)
    await social.mark_letter_read(letter.id)
    await session.flush()
    inbox2 = await social.inbox("ch_x")
    assert inbox2[0].read is True


async def test_relation_upsert_is_idempotent(session) -> None:
    social = repositories.SocialRepo(session)
    r1 = await social.upsert_relation(
        from_character_id="ch_a", to_character_id="ch_b", stage="acquainted",
        strength_delta=0.1, game_seconds=10, note="初次搭话",
    )
    r2 = await social.upsert_relation(
        from_character_id="ch_a", to_character_id="ch_b", strength_delta=0.2,
        game_seconds=20, note="再遇",
    )
    assert r1.id == r2.id  # 同一对只有一行
    assert r2.strength == pytest.approx(0.3, abs=1e-6)
    assert len(r2.history) == 2


async def test_volume_repo(session) -> None:
    repo = repositories.VolumeRepo(session)
    current = await repo.current()
    assert current is not None and current.state == "live"
    all_vols = await repo.list_all()
    assert len(all_vols) >= 2
    assert all_vols[0].seq < all_vols[1].seq
