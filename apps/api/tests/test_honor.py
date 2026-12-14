"""功业刻辞 / 乡贤记述 / 身世聚合。"""

from __future__ import annotations

from sqlalchemy import select

from conftest import incarnate


async def test_inscribe_idempotent(client, session):
    from jiazu_api import honor, models

    data = await incarnate(client, "功业甲", age=20)
    char = await session.get(models.Character, data["character"]["characterId"])
    await honor.inscribe(
        session, char, code="career.office", title="入仕·下士", text="你被除为下士。",
        source_kind="career", source_id="9", witness="里中长者", game_seconds=100,
    )
    await honor.inscribe(
        session, char, code="career.office", title="入仕·下士", text="again",
        source_kind="career", source_id="9", witness="里中长者", game_seconds=100,
    )
    await session.commit()
    rows = (
        await session.execute(
            select(models.HonorRecord).where(
                models.HonorRecord.character_id == char.id, models.HonorRecord.code == "career.office"
            )
        )
    ).scalars().all()
    assert len(rows) == 1


async def test_honor_and_locality_api(client, session):
    from jiazu_api import honor, models

    data = await incarnate(client, "功业乙", age=20)
    char = await session.get(models.Character, data["character"]["characterId"])
    await honor.inscribe(
        session, char, code="community.contribute", title="里中公事·修渠", text="你出力。",
        scope="locality", place_id=char.location_id, source_kind="community", source_id="ev1", game_seconds=200,
    )
    await session.commit()
    h = {"Authorization": "Bearer " + data["token"]}
    r = await client.get("/v1/honor", headers=h)
    assert r.status_code == 200, r.text
    assert any(x["title"] == "里中公事·修渠" for x in r.json()["honors"])
    r2 = await client.get("/v1/locality/{}".format(char.location_id) + "/worthies")
    assert r2.status_code == 200, r2.text
    assert any(x["title"] == "里中公事·修渠" for x in r2.json()["worthies"])


async def test_legacy_endpoint(client):
    data = await incarnate(client, "身世丙", age=20)
    h = {"Authorization": "Bearer " + data["token"]}
    r = await client.get("/v1/legacy", headers=h)
    assert r.status_code == 200, r.text
    d = r.json()
    for key in ("titles", "skills", "honorCount", "pending", "marks"):
        assert key in d


async def test_community_contribute_creates_locality_honor(client, session):
    from jiazu_api import models

    data = await incarnate(client, "义民丁", age=20)
    h = {"Authorization": "Bearer " + data["token"]}
    await client.get("/v1/community", headers=h)
    r = await client.post("/v1/community/contribute", json={"choice": "labor"}, headers=h)
    assert r.status_code == 200, r.text
    char_id = data["character"]["characterId"]
    rows = (
        await session.execute(
            select(models.HonorRecord).where(
                models.HonorRecord.character_id == char_id,
                models.HonorRecord.code == "community.contribute",
            )
        )
    ).scalars().all()
    assert rows


async def test_standing_in_legacy(client):
    data = await incarnate(client, "门楣戊", age=20)
    h = {"Authorization": "Bearer " + data["token"]}
    r = await client.get("/v1/legacy", headers=h)
    assert r.status_code == 200, r.text
    assert "standing" in r.json()


async def test_era_page(client, session):
    from jiazu_api import models

    await incarnate(client, "纪元己", age=20)
    await client.get("/v1/season")
    season = (await session.execute(select(models.Season).limit(1))).scalar_one_or_none()
    if season is not None:
        r = await client.get("/v1/era/" + season.id)
        assert r.status_code == 200, r.text
        body = r.json()
        assert "lives" in body and "worthies" in body
    r2 = await client.get("/v1/era/nope")
    assert r2.status_code == 404


async def test_share_pages(client, session):
    from jiazu_api import models

    data = await incarnate(client, "分享庚", age=20)
    char_id = data["character"]["characterId"]
    session.add(
        models.LifeArchive(
            id="la_share_t1", character_id=char_id, name_zh="分享庚", title_zh="列传·分享庚",
            epitaph_zh="谥曰义。某某。", biography_zh="一生。", key_events=[], family={},
            legacy={"posthumous": "义"}, visibility="public",
        )
    )
    await session.commit()
    r = await client.get("/share/archive/la_share_t1")
    assert r.status_code == 200 and "og:title" in r.text
    r2 = await client.get("/share/archive/nope")
    assert r2.status_code == 404


async def test_family_motto_roundtrip(client, session):
    from jiazu_api import models

    data = await incarnate(client, "家训辛", age=20)
    h = {"Authorization": "Bearer " + data["token"]}
    r = await client.get("/v1/family/motto", headers=h)
    assert r.status_code == 200
    r2 = await client.post("/v1/family/motto", json={"text": "耕读传家"}, headers=h)
    assert r2.status_code == 200, r2.text
    assert r2.json()["motto"] == "耕读传家"
    r3 = await client.get("/v1/family/motto", headers=h)
    assert r3.json()["motto"] == "耕读传家"
    char_id = data["character"]["characterId"]
    rows = (
        await session.execute(
            select(models.ChronicleEntry).where(
                models.ChronicleEntry.character_id == char_id,
                models.ChronicleEntry.title.like("家训%"),
            )
        )
    ).scalars().all()
    assert rows
