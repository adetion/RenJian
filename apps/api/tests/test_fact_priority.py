"""FactPack 分级：must 事实永不丢弃，超预算先丢 prefer。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api.narrative import facts as facts_mod


def _f(key: str, value: str) -> SimpleNamespace:
    return SimpleNamespace(key=key, value=value)


def test_tier_classification():
    assert facts_mod.tier_of("character.name") == 0
    assert facts_mod.tier_of("action.id") == 0
    assert facts_mod.tier_of("causal.mark") == 0
    assert facts_mod.tier_of("season.label") == 0
    assert facts_mod.tier_of("present.name") == 1
    assert facts_mod.tier_of("relation.trust") == 1
    assert facts_mod.tier_of("whatever.else") == 2


def test_must_never_dropped_under_budget_pressure():
    facts = [
        _f("character.name", "甲"),
        _f("action.label", "看"),
        _f("causal.mark", "看过井"),
        _f("present.name", "乙"),
        _f("relation.trust", "0.8"),
    ]
    joined = "\n".join(facts_mod.render(facts, max_chars=10, max_facts=100))
    for must in ("character.name", "action.label", "causal.mark"):
        assert must in joined
    assert "present.name" not in joined


def test_ordering_must_first():
    facts = [_f("present.name", "乙"), _f("character.name", "甲")]
    lines = facts_mod.render(facts, max_chars=1000, max_facts=100)
    assert lines[0] == "character.name=甲"
    assert lines[-1] == "present.name=乙"


def test_personal_facts_render_before_shared_within_prefer():
    facts = [_f("history.recent", "战事传来"), _f("relation.trust", "0.8"), _f("character.persona", "重义")]
    lines = facts_mod.render(facts, max_chars=1000, max_facts=100)
    idx = {ln.split("=", 1)[0]: i for i, ln in enumerate(lines)}
    assert idx["character.persona"] < idx["history.recent"]
    assert idx["relation.trust"] < idx["history.recent"]


def test_honor_facts_are_prefer_tier():
    assert facts_mod.tier_of("honor.recent") == 1
    assert facts_mod.tier_of("honor.count") == 1
    lines = facts_mod.render([_f("honor.recent", "义民（为族仓借粮三石）")], max_chars=1000, max_facts=100)
    assert lines == ["honor.recent=义民（为族仓借粮三石）"]


async def test_command_survives_with_inscribed_honor(client, session):
    from conftest import incarnate

    from jiazu_api import honor, models

    data = await incarnate(client, "功业", age=20.0)
    headers = {"Authorization": "Bearer " + data["token"]}
    char = await session.get(models.Character, data["character"]["characterId"])
    rec = await honor.inscribe(
        session, char, code="test.merit", title="义民", text="为族仓借粮三石",
        source_kind="test", source_id="t1", game_seconds=1,
    )
    await session.commit()
    assert rec is not None
    r = await client.post("/v1/command", json={"text": "看", "locale": "zh"}, headers=headers)
    assert r.status_code == 200, r.text
