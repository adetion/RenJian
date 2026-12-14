"""因果账本：动作留痕、延迟后果兑现、AI 上下文。"""

from __future__ import annotations

import json
import re

from jiazu_api import models


async def test_action_creates_life_mark(client):
    from conftest import adult_headers

    headers = await adult_headers(client, "因果动作")
    r = await client.post("/v1/command", json={"text": "看", "actionId": "look", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
    m = re.findall(r"event: done\ndata: (.+)", r.text)
    assert m
    meta = json.loads(m[-1])
    assert meta.get("sceneId")
    # 通过账本 API 读到这一动作留下的因果
    from conftest import incarnate  # noqa: F401  (保持夹具导入一致)

    life = (await client.get("/v1/life", headers=headers)).json()
    causal = life.get("causality") or {}
    marks = causal.get("marks") or []
    assert any("看" in (x.get("title", "") + x.get("text", "")) or "action.look" in x.get("title", "") for x in marks), marks


async def test_due_consequence_is_applied(session, client):
    from conftest import incarnate
    from jiazu_api import causality
    from jiazu_api.routes import game_seconds_now

    data = await incarnate(client, "因果兑现")
    char = await session.get(models.Character, data["character"]["characterId"])
    assert char is not None
    gs = game_seconds_now()
    rec = await causality.record(
        session, char,
        source_kind="test", source_id="due-test", code="test.due", domain="inner",
        summary_zh="测试后果将在今天兑现。", summary_en="A test consequence is due today.",
        severity=0.3, due_game_seconds=gs - 1,
        effects={"memory": "旧事兑现了。"}, game_seconds=gs,
    )
    await session.commit()
    resolved = await causality.apply_due(session, char, gs)
    assert any(x["consequenceId"] == rec["consequenceId"] for x in resolved), resolved
    await session.commit()
    row = await session.get(models.LifeConsequence, rec["consequenceId"])
    assert row is not None and row.status == "resolved"
    marks = (await client.get("/v1/life", headers={"Authorization": f"Bearer dev-{char.player_id}"})).json().get("causality", {}).get("marks", [])
    assert any(x.get("title") == "test.due" for x in marks), marks


def test_scene_must_carry_a_causal_echo():
    from jiazu_api import causality

    blocks = [{"body": [{"text": "院里的水汽还没散。"}], "dialogue": []}]
    ctx = {"marks": [{"title": "family.marry", "text": "你曾与一人成婚。"}], "pending": [{"code": "family.marry", "domain": "family", "summary": "你曾与一人成婚。", "severity": 0.5}]}
    out = causality.ensure_scene_presence(blocks, ctx, "zh")
    text = "".join(p.get("text", "") for b in out for p in b.get("body") or [])
    assert "你曾与一人成婚" in text, out


def test_scene_with_causal_echo_is_not_duplicated():
    from jiazu_api import causality

    blocks = [{"body": [{"text": "你仍记得：你曾仔细看过院墙。"}], "dialogue": []}]
    ctx = {"marks": [{"title": "action.look", "text": "你曾仔细看过院墙。"}], "pending": []}
    out = causality.ensure_scene_presence(blocks, ctx, "zh")
    text = "".join(p.get("text", "") for b in out for p in b.get("body") or [])
    assert text.count("你曾仔细看过院墙") == 1, out


def test_world_event_does_not_force_same_scene_prefix():
    from jiazu_api import causality

    blocks = [{"body": [{"text": "院里的水汽还没散。"}], "dialogue": []}]
    ctx = {"marks": [], "pending": [{"code": "world.simulation", "domain": "world", "summary": "天下事「秋·收」落到你身上。", "severity": 0.9}]}
    out = causality.ensure_scene_presence(blocks, ctx, "zh")
    text = "".join(p.get("text", "") for b in out for p in b.get("body") or [])
    assert "天下事「秋·收」" not in text, out


def test_prompt_does_not_repeat_world_pending():
    from jiazu_api import causality

    ctx = {
        "marks": [{"title": "action.look", "text": "你看过院墙。"}],
        "pending": [
            {"code": "world.simulation", "domain": "world", "summary": "天下事「秋·收」落到你身上。", "severity": 0.9, "daysLeft": 1},
            {"code": "family.marry", "domain": "family", "summary": "你与一人成婚。", "severity": 0.5, "daysLeft": 2},
        ],
        "skills": {},
    }
    prompt = causality.prompt_block(ctx, "zh")
    assert "天下事" not in prompt
    assert "你与一人成婚" in prompt
    assert "不要为了账本生硬重复" in prompt


def test_strip_mechanical_echo_from_old_scene():
    from jiazu_api import causality

    text = "有一件未了的事仍压在心头：天下事「秋·收」落到你身上。院里的水汽还没散。"
    out = causality.strip_mechanical_echo(text)
    assert "天下事「秋·收」" not in out
    assert "院里的水汽还没散" in out


def test_scene_presence_rotates_unresolved_matter():
    from jiazu_api import causality

    ctx = {
        "marks": [],
        "pending": [
            {"code": "family.marry", "domain": "family", "summary": "你欠鲁叔一斗粟。", "severity": 0.5, "daysLeft": 3},
            {"code": "drama.choice", "domain": "drama", "summary": "你答应了母亲冬前回家。", "severity": 0.5, "daysLeft": 4},
        ],
    }

    def echo(turn):
        blocks = [{"body": [{"text": "清晨，院门未开。"}], "dialogue": []}]
        out = causality.ensure_scene_presence(blocks, ctx, "zh", turn=turn)
        return "".join(p.get("text", "") for b in out for p in b.get("body") or [])

    t0, t1 = echo(0), echo(1)
    assert t0 != t1
    assert "你欠鲁叔一斗粟" in (t0 + t1)
    assert "你答应了母亲冬前回家" in (t0 + t1)
