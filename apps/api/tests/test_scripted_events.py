"""P1.12 史实生命周期事件：即位/流放等（不只卒年）。"""

from __future__ import annotations

from conftest import auth_headers


async def test_seeded_historical_events(session):
    from sqlalchemy import select

    from jiazu_api import models

    rows = (
        await session.execute(
            select(models.ScriptedEvent).where(models.ScriptedEvent.kind.in_(["ascend", "exile", "event"]))
        )
    ).scalars().all()
    kinds = {r.kind for r in rows}
    assert {"ascend", "exile", "event"} <= kinds, kinds
    titles = {r.title_zh for r in rows}
    assert "即皇帝位" in titles and "乌台诗案" in titles and "龙场悟道" in titles


async def test_skip_reports_scripted_events(client, session):
    headers = await auth_headers(client, "史事")
    me = (await client.get("/v1/life", headers=headers)).json()
    ident_id = me["character"]["identityId"]

    from jiazu_api import models
    from jiazu_api.repositories import new_id

    ident = await session.get(models.Identity, ident_id)
    now_gy = int(me["worldClock"]["currentGameSeconds"] // 31_556_952)
    session.add(
        models.ScriptedEvent(
            id=new_id("se"),
            identity_id=ident_id,
            era_tag=ident.era_tag,
            game_year=now_gy + 5,
            kind="event",
            title_zh="测试之事",
            source_ref="测试",
        )
    )
    await session.commit()

    upcoming = (await client.get("/v1/life", headers=headers)).json()["scriptedEvents"]
    assert any(e["title"] == "测试之事" for e in upcoming), upcoming

    r = await client.post("/v1/life/skip", json={"years": 8, "locale": "zh"}, headers=headers)
    data = r.json()
    assert r.status_code == 200, r.text
    events = data.get("scriptedEvents") or data.get("settlement", {}).get("scriptedEvents")
    assert events and any(e["title"] == "测试之事" for e in events), data
    montage = data.get("montage") or data.get("settlement", {}).get("montage")
    assert any("测试之事" in line for line in montage), montage


async def test_chronicle_and_biography_include_scripted_events(client, session):
    headers = await auth_headers(client, "史册")
    me = (await client.get("/v1/life", headers=headers)).json()
    ident_id = me["character"]["identityId"]

    from jiazu_api import models
    from jiazu_api.repositories import new_id

    ident = await session.get(models.Identity, ident_id)
    now_gy = int(me["worldClock"]["currentGameSeconds"] // 31_556_952)
    session.add(
        models.ScriptedEvent(
            id=new_id("se"),
            identity_id=ident_id,
            era_tag=ident.era_tag,
            game_year=now_gy + 3,
            kind="event",
            title_zh="册中之记",
            source_ref="测试",
        )
    )
    await session.commit()

    book = (await client.get("/v1/books/chronicle", headers=headers)).json()
    assert any(e["title"] == "册中之记" for e in book["scriptedEvents"]), book

    # 死亡列传里也应有史载条目
    r = await client.post("/v1/life/skip", json={"years": 60, "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    if r.json().get("alive") is False:
        char = (await client.get("/v1/character", headers=headers)).json()["character"]
        assert "史载" in (char.get("biography") or "")


def test_user_prompt_includes_rigid_history():
    from jiazu_api.narrative import prompts
    from test_llm import _scene_request

    from dataclasses import replace

    class E:
        title_zh = "即皇帝位"
        title_en = "Ascends the throne"
        game_year = 905

    req = replace(_scene_request(), scripted_events=(E(),))
    zh = prompts.user_prompt(req, None, "zh")
    assert "刚性史实" in zh and "即皇帝位" in zh and "不得阻止或改写" in zh
    en = prompts.user_prompt(req, None, "en")
    assert "Rigid History" in en and "Ascends the throne" in en


async def test_command_injects_world_events(client, session):
    """天下大事（identity_id=NULL）在事件年注入场景请求并出现在 done meta。"""
    headers = await auth_headers(client, "天下事")
    me = (await client.get("/v1/life", headers=headers)).json()
    now_gy = int(me["worldClock"]["currentGameSeconds"] // 31_556_952)
    session.add(
        models_scripted := __import__("jiazu_api.models", fromlist=["ScriptedEvent"]).ScriptedEvent(
            id=__import__("jiazu_api.repositories", fromlist=["new_id"]).new_id("se"),
            identity_id=None,
            era_tag="pre_qin",
            game_year=now_gy,
            kind="world_event",
            title_zh="测试天下事",
            source_ref="测试",
        )
    )
    await session.commit()
    r = await client.post(
        "/v1/command",
        headers={**headers, "Accept": "text/event-stream"},
        json={"text": "看", "locale": "zh", "viewport_width": 390},
    )
    assert r.status_code == 200, r.text
    frames = [ln for ln in r.text.splitlines() if ln.startswith("data: {")]
    import json as _json

    done = _json.loads(frames[-1][len("data: "):])
    assert "测试天下事" in (done.get("scriptedEvents") or []), done
