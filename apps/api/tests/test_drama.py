"""千人千面：DNA、命途、戏剧合同、选择后果。"""

from __future__ import annotations

from conftest import adult_headers, incarnate


async def test_incarnation_creates_dna_threads_volume(client):
    d = await incarnate(client, "命途")
    h = {"Authorization": "Bearer " + d["token"]}
    state = (await client.get("/v1/drama", headers=h)).json()
    assert state["dna"] and state["dna"]["origin"]
    assert len(state["threads"]) >= 3
    assert state["volume"] and state["volume"]["index"] == 1
    # 新生儿不独立承担成人命途抉择；十五岁后才出现戏剧合同。
    assert state["contract"] is None


async def test_choose_applies_effects_and_resolves_contract(client):
    h = await adult_headers(client, "抉择")
    state = (await client.get("/v1/drama", headers=h)).json()
    contract = state["contract"]
    assert contract
    choice = contract["choices"][0]
    r = await client.post("/v1/drama/choose", json={"contractId": contract["id"], "choiceId": choice["id"]}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["message"]
    # 合同已关闭；下一次读取会生成下一份
    state2 = (await client.get("/v1/drama", headers=h)).json()
    assert state2["contract"]["id"] != contract["id"]


async def test_promise_is_persisted(client):
    h = await adult_headers(client, "命簿")
    r = await client.post("/v1/drama/promise", json={"text": "我答应母亲，今年冬天前回家。"}, headers=h)
    assert r.status_code == 200
    state = (await client.get("/v1/drama", headers=h)).json()
    assert any("今年冬天" in p["text"] for p in state["promises"])


def test_all_fourteen_domains_have_cards():
    from jiazu_api import drama, drama_content

    assert len(drama.DOMAINS) == 14
    for domain in drama.DOMAINS:
        assert len(drama_content.for_domain(domain)) >= 100


async def test_motif_report_available(client):
    h = await adult_headers(client, "去重")
    r = await client.get("/v1/drama/motifs", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "myRecentDomains" in body and "peers" in body


async def test_volume_ceremony_closes_and_opens_next(client, session):
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from jiazu_api import models

    h = await adult_headers(client, "卷末")
    me = (await client.get("/v1/life", headers=h)).json()
    cid = me["character"]["characterId"]
    vol = (await session.execute(select(models.LifeVolume).where(models.LifeVolume.character_id == cid).order_by(models.LifeVolume.volume_index.desc()))).scalar_one()
    vol.started_at = datetime.now(timezone.utc) - timedelta(days=8)
    await session.commit()
    data = (await client.get("/v1/drama", headers=h)).json()
    assert data["volume"]["ceremonyDue"] is True
    r = await client.post("/v1/drama/volume/ceremony", json={"choice": "self"}, headers=h)
    assert r.status_code == 200, r.text
    d2 = (await client.get("/v1/drama", headers=h)).json()
    assert d2["volume"]["index"] == 2
    assert d2["volume"]["ceremonyDue"] is False


async def test_omen_interpret(client):
    h = await adult_headers(client, "异兆")
    data = (await client.get("/v1/omens", headers=h)).json()
    assert data["omens"]
    o = data["omens"][0]
    r = await client.post(f"/v1/omens/{o['id']}/interpret", json={"choice": "investigate"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["omen"]["status"] == "interpreted"


async def test_settle_ledger(client, session):
    from jiazu_api import models
    from jiazu_api.repositories import new_id

    h = await adult_headers(client, "还账")
    cid = (await client.get("/v1/life", headers=h)).json()["character"]["characterId"]
    row = models.RelationshipLedger(id=new_id("rl"), character_id=cid, counterparty_name="鲁叔", direction="owed", kind="loan", amount=0.5, note="一斗粟")
    session.add(row)
    await session.commit()
    r = await client.post(f"/v1/drama/ledger/{row.id}/settle", json={"action": "repay"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "settled"


def test_sanitize_card_accepts_valid_and_rejects_invalid():
    from jiazu_api.drama import _sanitize_card

    good = {
        "question": "是否去渡口送别？",
        "hook": "船快开了。",
        "choices": [
            {"id": "a", "label": "去送", "hint": "可能失去：时间", "effects": {"insight": 1, "thread_step": 1}, "result": "你去了。"},
            {"id": "b", "label": "不去", "hint": "可能失去：人情", "effects": {"family_trust": -1}, "result": "你没去。"},
        ],
    }
    card = _sanitize_card(good)
    assert card["question"] == "是否去渡口送别？"
    assert len(card["choices"]) == 2
    assert card["choices"][0]["effects"]["insight"] == 1.0
    # 未知/越界 effect 键被丢弃、数值被夹紧
    risky = _sanitize_card({
        "question": "x", "hook": "y",
        "choices": [
            {"label": "a", "effects": {"evil": 99, "health": 999}},
            {"label": "b", "effects": {"thread_step": 99}},
        ],
    })
    assert risky is not None
    assert "evil" not in risky["choices"][0]["effects"]
    assert risky["choices"][0]["effects"]["health"] == 5.0
    assert risky["choices"][1]["effects"]["thread_step"] == 3.0
    # 非法：缺 hook / 选项不足 2 个
    assert _sanitize_card({"question": "x", "choices": []}) is None
    assert _sanitize_card({"question": "x", "hook": "y", "choices": [{"label": "z"}]}) is None


def test_parse_json_object_handles_fences():
    from jiazu_api.drama import _parse_json_object

    assert _parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert _parse_json_object('前缀 {"a": {"b": 2}} 后缀') == {"a": {"b": 2}}
    assert _parse_json_object("no json here") is None


async def test_generate_dilemma_card_returns_none_in_mock_mode(session):
    from jiazu_api import drama, models

    char = models.Character(id="c-x", name="某人")
    thread = models.DramaThread(domain="family", title="t", stakes="s")
    assert await drama._generate_dilemma_card(session, char, thread, {}, 120 * 31_556_952) is None


async def test_generate_dilemma_card_llm_produces_unique_questions(monkeypatch, session):
    import json

    import httpx

    from jiazu_api import drama, models
    from jiazu_api.llm.client import DeepSeekClient

    def handler(request):
        payload = json.loads(request.content.decode())
        prompt = payload["messages"][-1]["content"]
        name = "无名氏"
        for line in prompt.splitlines():
            if line.startswith("角色："):
                name = line.split("角色：", 1)[1].strip()
        body = {
            "question": "是否随%s去渡口？" % name,
            "hook": "船快开了。",
            "choices": [
                {"id": "a", "label": "去", "effects": {"insight": 1, "thread_step": 1}, "result": "你去了。"},
                {"id": "b", "label": "不去", "effects": {"family_trust": -1, "thread_step": 1}, "result": "你没去。"},
            ],
        }
        return httpx.Response(200, json={
            "id": "x", "object": "chat.completion",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(body, ensure_ascii=False)}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 10},
        })

    # 关闭 mock 开关 + 用 MockTransport 客户端替换 make_llm_client
    monkeypatch.setattr(drama, "settings", type("S", (), {"use_mock_llm": False})())
    fake = DeepSeekClient(api_key="sk-test", transport=httpx.MockTransport(handler), retry_backoff_seconds=0.0, mock=False)
    monkeypatch.setattr(drama, "make_llm_client", lambda *a, **k: fake)

    thread = models.DramaThread(domain="family", title="家中变故", stakes="关系会变")
    card1 = await drama._generate_dilemma_card(session, models.Character(id="c-1", name="李四"), thread, {}, 120 * 31_556_952)
    card2 = await drama._generate_dilemma_card(session, models.Character(id="c-2", name="王五"), thread, {}, 120 * 31_556_952)
    assert card1 and card2
    assert card1["question"] != card2["question"]
    assert "李四" in card1["question"] and "王五" in card2["question"]


def test_persona_card_signature_varies():
    from jiazu_api.drama import _card_sig

    assert _card_sig({}) == "||"
    assert _card_sig({"value_zh": "重义"}) != _card_sig({"value_zh": "惜财"})


def test_persona_modulates_choice_effects():
    from jiazu_api.drama import _modulate_effects

    base = {"wealth": 10.0, "honor": 2.0, "local": 1.0, "family_trust": 4.0}
    assert _modulate_effects(base, {"value_zh": "重义"})["local"] == 2.0
    assert _modulate_effects(base, {"value_zh": "好名"})["honor"] == 3.0
    assert _modulate_effects(base, {"value_zh": "惜财"})["wealth"] == 15.0
    assert _modulate_effects(base, {"value_zh": "恋家"})["family_trust"] == 6.0
    assert _modulate_effects(base, {"value_zh": "怕事"})["local"] == 0.5
    assert _modulate_effects(base, {"desire_zh": "想被人记得"})["honor"] == 3.0
    assert _modulate_effects(base, {"fear_zh": "怕被遗忘"})["memory_clarity"] == "high"
    assert base["wealth"] == 10.0  # 不就地改写


async def test_non_mainline_choice_leaves_specific_consequence(client, session):
    from sqlalchemy import select

    from jiazu_api import drama, models
    from jiazu_api.repositories import new_id

    h = await adult_headers(client, "余波")
    cid = (await client.get("/v1/life", headers=h)).json()["character"]["characterId"]
    char = await session.get(models.Character, cid)
    contract = models.SceneContract(
        id=new_id("sc"), character_id=cid, thread_id=None,
        question="借钱给邻人吗？", stakes="人情", domain=["friendship"], present=[], forbidden=[],
        choices=[{"id": "lend", "label": "借给他", "effects": {"promise": "秋天还钱"}, "result": "你借了。"}],
        hook="", resolved=False, chosen=None,
    )
    session.add(contract)
    await session.commit()
    await drama.apply_choice(session, char, contract.id, "lend", 1000)
    await session.commit()
    cons = list(
        (await session.execute(select(models.LifeConsequence).where(models.LifeConsequence.character_id == cid))).scalars().all()
    )
    assert any("借给他" in (c.summary_zh or "") for c in cons), [c.summary_zh for c in cons]
