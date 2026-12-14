"""第一世两种世界：公域当前世界 / 私域自选朝代，互不相通。"""
from __future__ import annotations


async def _birth(client, dynasty: str | None = None, name: str = "世界测试"):
    body = {"player_name": name, "device": "phone", "locale": "zh", "gender": "male"}
    if dynasty:
        body["firstDynasty"] = dynasty
    return await client.post("/v1/incarnate", json=body)


async def test_private_dynasty_is_isolated(client):
    r = await _birth(client, "tang", "唐私域")
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["privateTimeline"]["mode"] == "dynasty"
    assert d["privateTimeline"]["dynasty"] == "唐"
    assert d["privateTimeline"]["demo"] is False
    assert int(d["character"]["birthGy"]) == 1664
    h = {"Authorization": "Bearer " + d["token"]}
    # 测试夹具直接把年龄调到成年，避免随机寿命导致用例不稳定。
    from jiazu_api import db, models
    factory = db.get_session_factory()
    async with factory() as session:
        char = await session.get(models.Character, d["character"]["characterId"])
        char.age_gy = 20.0
        char.life_anchor_age_gy = 20.0
        char.life_anchor_real_ts = models.utcnow()
        await session.commit()
    enc = (await client.get("/v1/encounters", headers=h)).json()
    assert enc["locked"] is False
    assert all(e.get("kind") == "player" for e in enc.get("encounters", []))
    assert (await client.get("/v1/contracts", headers=h)).json()["incoming"] == []


async def test_public_default_stays_shared(client):
    r = await _birth(client, None, "公域默认")
    d = r.json()
    assert not d.get("privateTimeline")
    assert int(d["worldClock"]["gameYear"]) == int(d["character"]["birthGy"])


async def test_invalid_dynasty_falls_back_to_public(client):
    r = await _birth(client, "modern", "无效朝代")
    assert r.status_code == 201
    assert not r.json().get("privateTimeline")


async def test_private_republic_allowed(client):
    r = await _birth(client, "republic", "民国私域")
    assert r.json()["privateTimeline"]["dynasty"] == "民国"


def test_clock_labels_are_not_hardcoded_to_western_zhou():
    from jiazu_api.routes import clock_labels

    y = 31_556_952
    assert "西周" not in clock_labels(340 * y)["display"]
    assert "春秋" in clock_labels(340 * y)["display"]
    assert "唐" in clock_labels(1664 * y)["display"]
    assert "民国" in clock_labels(2958 * y)["display"]


async def test_private_world_continues_after_death(client):
    r = await _birth(client, "tang", "独世轮回")
    assert r.status_code == 201, r.text
    d = r.json(); h = {"Authorization": "Bearer " + d["token"]}
    life = await client.post("/v1/life/skip", json={"years": 90, "locale": "zh"}, headers=h)
    assert life.status_code == 200, life.text
    if life.json().get("alive"):
        life = await client.post("/v1/life/skip", json={"years": 90, "locale": "zh"}, headers=h)
        assert life.status_code == 200, life.text
    reb = await client.post("/v1/life/rebirth", json={"locale": "zh", "gender": "female"}, headers=h)
    assert reb.status_code == 200, reb.text
    data = reb.json()
    assert data["privateTimeline"]["mode"] == "dynasty"
    assert int(data["privateTimeline"]["worldGy"]) >= 1664
    assert int(data["character"]["birthGy"]) >= 1664


async def test_private_world_end_requires_dynasty(client):
    from jiazu_api import models

    r = await _birth(client, "tang", "独世终点")
    d = r.json(); h = {"Authorization": "Bearer " + d["token"]}
    # 将该世推到民国末年，模拟独世时间线走完
    await client.post("/v1/life/skip", json={"years": 90, "locale": "zh"}, headers=h)
    char = (await client.get("/v1/life", headers=h)).json()["character"]
    # 通过数据库改世界终点（测试专用）
    from sqlalchemy import select
    from jiazu_api.db import get_session_factory
    async with get_session_factory()() as sess:
        row = (await sess.execute(select(models.Character).where(models.Character.id == char["characterId"]))).scalar_one()
        attrs = dict(row.attributes or {})
        pt = dict(attrs.get("privateTimeline") or {})
        pt["worldGy"] = 2995
        attrs["privateTimeline"] = pt
        row.attributes = attrs
        row.life_state = "dead"
        await sess.commit()
    bad = await client.post("/v1/life/rebirth", json={"locale": "zh"}, headers=h)
    assert bad.status_code == 409, bad.text
    good = await client.post("/v1/life/rebirth", json={"locale": "zh", "dynasty": "ming"}, headers=h)
    assert good.status_code == 200, good.text
    assert good.json()["privateTimeline"]["currentDynasty"] == "明"
