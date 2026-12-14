"""叙事上下文融合：关系/遗物/家产/契约/异兆/书信/榜文/宿缘/前世记忆进入事实包。"""

from __future__ import annotations

from conftest import incarnate


async def test_fusion_facts_cover_all_domains(client, session):
    from jiazu_api import models, repositories
    from jiazu_api.routes import command

    data = await incarnate(client, name="融合甲", age=20)
    char_id = data["character"]["characterId"]
    data2 = await incarnate(client, name="融合乙", age=20)
    other_id = data2["character"]["characterId"]

    char = await session.get(models.Character, char_id)
    other = await session.get(models.Character, other_id)
    assert char is not None and other is not None

    # 同灵魂：让前世记忆可被检索
    other.soul_id = char.soul_id

    session.add(models.Omen(id=repositories.new_id("om"), character_id=char.id, text="井水忽浑", status="unread"))
    session.add(
        models.Letter(
            id=repositories.new_id("lt"),
            to_character_id=char.id,
            sender_label="故人",
            body="久未通问，可安好",
            read=False,
        )
    )
    session.add(
        models.BoardPost(
            id=repositories.new_id("bp"), location_id=char.location_id, text="招佃三亩", game_seconds=0
        )
    )
    session.add(
        models.SocialContract(
            id=repositories.new_id("ct"),
            proposer_character_id=char.id,
            counterparty_character_id=other.id,
            kind="loan",
            terms="借粟一斗",
            status="pending",
        )
    )
    session.add(
        models.Relation(
            id=repositories.new_id("rl"),
            from_character_id=char.id,
            to_character_id=other.id,
            stage="acquaintance",
            trust=0.6,
        )
    )
    session.add(
        models.Memory(
            id=repositories.new_id("mm"),
            character_id=other.id,
            soul_id=char.soul_id,
            kind="past_life",
            summary="前世曾在井边等人",
            game_seconds=0,
        )
    )
    if char.soul_id:
        session.add(
            models.Heirloom(
                id=repositories.new_id("hl"),
                soul_id=char.soul_id,
                from_name="祖母",
                item_name="旧玉",
                status="waiting",
            )
        )
        session.add(
            models.KarmaThread(
                id=repositories.new_id("kt"),
                soul_id=char.soul_id,
                from_character_id=char.id,
                summary="未还的恩",
                state="open",
            )
        )
    await session.commit()

    facts = await command._fusion_facts(session, char, 0, "zh")
    keys = {k for k, _v, _kind in facts}

    for required in (
        "omen.unread",
        "letter.unread",
        "board.post",
        "contract.pending",
        "relation",
        "memory.past",
    ):
        assert required in keys, (required, sorted(keys))

    if char.soul_id:
        assert "heirloom" in keys
        assert "karma.open" in keys
