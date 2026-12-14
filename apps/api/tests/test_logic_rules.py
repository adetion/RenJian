"""常理硬检查：0岁不能被支使购物/跑腿；少年不能成婚服役。"""

from __future__ import annotations

from types import SimpleNamespace

from jiazu_api import logic_rules


def _req(age):
    return SimpleNamespace(character=SimpleNamespace(age_gy=age), continuity={})


def test_infant_ordered_shopping_is_flagged():
    assert logic_rules.violation("母亲让你去市集买盐。", _req(0.4)) == "INFANT_ORDERED_TASK"
    assert logic_rules.violation("你独自上街买布。", _req(0.4)) == "INFANT_AS_AGENT"


def test_infant_carried_to_market_is_allowed():
    assert not logic_rules.violation("母亲抱着你去市集看人。", _req(0.4))


def test_child_cannot_run_household_errands():
    assert logic_rules.violation("家里打发你去市集买盐。", _req(5.0))
    assert logic_rules.violation("你自己出门去玩。", _req(5.0))


def test_youth_cannot_marry_or_serve():
    assert logic_rules.violation("你在十五岁前成了亲。", _req(12.0))
    assert logic_rules.violation("你去服役。", _req(12.0))


def test_adult_market_is_not_flagged():
    assert not logic_rules.violation("你去市集买盐。", _req(20.0))


def test_montage_has_no_adult_events_for_infant():
    from jiazu_api.routes.life import _montage
    from jiazu_api import models

    class C:
        soul_id = "s1"
        id = "c1"
        birth_gy = 0
        birth_game_seconds = 0

    lines = _montage(C(), 0.0, 3.0)
    text = " ".join(lines)
    for bad in ("市集", "买", "下田", "议婚", "服役", "抬棺", "代写"):
        assert bad not in text, (bad, lines)


async def test_infant_cannot_use_money_item(client):
    from conftest import incarnate

    data = await incarnate(client, "婴用物")
    h = {"Authorization": "Bearer " + data["token"]}
    bag = (await client.get("/v1/books/bag", headers=h)).json()
    money = next((x for x in bag.get("itemRows", []) if x.get("kind") == "money"), None)
    assert money is not None
    r = await client.post("/v1/items/use", json={"itemId": money["itemId"], "locale": "zh"}, headers=h)
    assert r.status_code == 409, r.text
