"""Mock 日常模板库：>=300，且按初始人设/年龄/在家状态选择。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api.narrative import mock_daily


def _req(age=20, premise="", at_home=True, seed_id=""):
    facts = ()
    if premise:
        facts = (SimpleNamespace(label="character.premise", value=premise),)
    return SimpleNamespace(
        character=SimpleNamespace(
            character_id="ch-" + (premise or "plain"),
            age_gy=age,
            persona={"desire_zh": premise},
        ),
        world=SimpleNamespace(
            year_label="孝王六年",
            game_seconds=1000000,
            location=SimpleNamespace(name="宗周·镐京·丰邑·丰里"),
        ),
        command=SimpleNamespace(request_id="rq-1", raw_text="看"),
        continuity={"at_home": at_home, "scene_seed": {"id": seed_id, "situation": ""}},
        fact_pack=SimpleNamespace(facts=facts),
    )


def test_bank_has_at_least_300_unique_templates():
    assert mock_daily.TEMPLATE_COUNT >= 300
    assert len(set(mock_daily._TEMPLATES)) == mock_daily.TEMPLATE_COUNT


def test_healer_premise_uses_healer_style():
    screens = mock_daily.render_daily_zh(_req(premise="我想做乱世里的医女，救一个算一个"))
    assert screens and "草药" in screens[0]


def test_merchant_premise_uses_merchant_style():
    screens = mock_daily.render_daily_zh(_req(premise="我想把家里的布卖到邑外去"))
    assert screens and "贝数" in screens[0]


def test_away_excludes_home_only_scenes():
    # 井台/屋顶/田里等都是 home=True；离乡时不应选中
    screens = mock_daily.render_daily_zh(_req(at_home=False, premise="我想去洛邑"))
    assert screens
    assert "井台边的木桶" not in screens[0]
    assert "昨夜的风掀开了屋顶" not in screens[0]


def test_infant_has_no_adult_market_template():
    screens = mock_daily.render_daily_zh(_req(age=0))
    assert screens is None or "市上的摊子" not in "".join(screens)
