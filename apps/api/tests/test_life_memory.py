"""人生编年：已发生的抉择与功业会被压进跨场景记忆。"""

from __future__ import annotations


async def test_life_chronicle_includes_choices_and_honors(client, session):
    from conftest import adult_headers

    from jiazu_api import models
    from jiazu_api.narrative import life_memory

    h = await adult_headers(client, "编年")
    cid = (await client.get("/v1/life", headers=h)).json()["character"]["characterId"]
    char = await session.get(models.Character, cid)
    session.add(
        models.ChoiceRecord(
            id="cr_chr1", character_id=cid, contract_id="sc_x",
            choice_id="c1", choice_label="替邻人作保", domain="friendship", effects={},
        )
    )
    session.add(
        models.HonorRecord(
            id="hr_chr1", character_id=cid, identity_id=char.identity_id,
            scope="personal", code="test.chr", title="义民", text="为族仓借粮三石",
            game_seconds=1, era_tag="pre_qin",
        )
    )
    await session.commit()
    text = await life_memory.chronicle(session, char)
    assert "替邻人作保" in text
    assert "义民" in text
