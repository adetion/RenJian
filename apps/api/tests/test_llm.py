"""DeepSeek 客户端 + Narrator/闸门集成测试（P0）。

约束：
- 测试**不得访问真实网络**：全部用 ``httpx.MockTransport``；
- 无 key / ``MOCK_LLM=1`` 时客户端必须抛 ``LlmUnavailable``，Narrator 必须降级模板；
- Narrator 产物必须过闸门、按视口分屏、双语同一 ``fact_pack_hash``、不写任何状态。
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest

from jiazu_kernel import narrative as kn
from jiazu_kernel.contracts import (
    CharacterSnapshot,
    Command,
    GateName,
    Gender,
    IntentType,
    Locale,
    LocationSnapshot,
    SceneKind,
    SceneRequest,
    StrangerCard,
    StrangerKind,
    VolumeState,
    WorldSnapshot,
)
from jiazu_api.llm.client import (
    DeepSeekClient,
    LlmResponse,
    LlmUnavailable,
    estimate_cost_cny,
    estimate_messages_tokens,
    estimate_tokens,
    make_llm_client,
)
from jiazu_api.narrative import (
    MockNarrator,
    Narrator,
    all_passed,
    build_messages,
    build_translation_messages,
    gate_bilingual,
    make_narrator,
    mock_screens,
    render_mock_text,
    run_bilingual_gates,
    screen_contract,
)

# 说明：conftest.py 会在导入时设置 MOCK_LLM=1（离线跑 API 测试）；本文件里
# 需要真实调用路径的客户端必须显式 mock=False，见 _client()。
CLEAN_ZH = "四月，镐京的雨下了一夜。井边的土是软的。"
CLEAN_ZH_DIALOGUE = (
    "四月，镐京的雨下了一夜。井边的土是软的。\n"
    "[SPEAK:母亲]\n「今日去邑中，换些盐回来。」\n"
    "你应了一声。檐下的铜铃响了一下。"
)
CLEAN_EN = "The rain fell all night over Haojing. The earth by the well was soft."


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------


def _scene_request(
    *,
    kind: SceneKind = SceneKind.DAILY,
    locale: Locale = Locale.ZH,
    viewport_width_px: int = 390,
    mock: bool = False,
    nearby=(),
) -> SceneRequest:
    world = WorldSnapshot(
        clock_generation=7,
        game_seconds=1_000_000,
        year_label="成王三年",
        volume_id="V01",
        volume_state=VolumeState.LIVE,
        location=LocationSnapshot(
            location_id="PL-0007",
            name="井邑",
            kind="邑",
            weather="雨",
            season_label="春",
        ),
    )
    character = CharacterSnapshot(
        character_id="CH-000031",
        identity_id="ID-000031",
        name="井季禾",
        gender=Gender.MALE,
        birth_game_seconds=0,
        age_gy=9.0,
        household_id="HH-1",
        family_id="FM-1",
        zong_id="ZG-1",
        titles=("士",),
        is_first_life=True,
        first_life_grace_active=True,
        memory_brief="梦里有一道墙。",
    )
    command = Command(
        request_id="RQ-0001",
        player_id="P-1",
        character_id="CH-000031",
        locale=locale,
        raw_text="问 母亲 家中田亩",
        intent=IntentType.ASK,
        target="母亲",
    )
    return SceneRequest(
        command=command,
        world=world,
        character=character,
        locale=locale,
        kind=kind,
        nearby=nearby,
        viewport_width_px=viewport_width_px,
        mock=mock,
    )


def _chat_response(text: str, *, usage=None, status: int = 200) -> httpx.Response:
    body = {
        "id": "cmpl-test",
        "object": "chat.completion",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": "stop",
            }
        ],
    }
    if usage:
        body["usage"] = usage
    return httpx.Response(status, json=body)


def _client(handler, *, mock: bool = False, **kwargs) -> DeepSeekClient:
    return DeepSeekClient(
        api_key="sk-test",
        base_url="https://api.deepseek.com",
        transport=httpx.MockTransport(handler),
        retry_backoff_seconds=0.0,
        mock=mock,
        **kwargs,
    )


def _block_text(result) -> str:
    parts = []
    for block in result.blocks:
        parts.extend(paragraph.text for paragraph in block.body)
        parts.extend(turn.text for turn in block.dialogue)
        if block.inner:
            parts.append(block.inner)
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# token / 成本
# ---------------------------------------------------------------------------


def test_estimate_tokens_mixed_language():
    assert estimate_tokens("") == 0
    zh = "雨下了一夜"  # 5 个汉字 → 5/1.6 ≈ 3
    assert estimate_tokens(zh) == 3
    en = "the rain fell all night"  # 23 字符 → 23/4 ≈ 6
    assert estimate_tokens(en) == 6
    assert estimate_tokens("你好world") >= 2


def test_estimate_messages_tokens():
    messages = [{"role": "system", "content": CLEAN_ZH}, {"role": "user", "content": "看"}]
    assert estimate_messages_tokens(messages) > estimate_tokens(CLEAN_ZH)


def test_estimate_cost_cny_uses_a_tier_prices():
    # 1000 输入 token × 8 元/百万 + 1000 输出 token × 24 元/百万 = 0.032 元
    assert estimate_cost_cny(1000, 1000) == pytest.approx(0.032)
    assert estimate_cost_cny(0, 0) == 0.0


# ---------------------------------------------------------------------------
# DeepSeekClient
# ---------------------------------------------------------------------------


async def test_complete_sends_openai_compatible_request():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["method"] = request.method
        captured["auth"] = request.headers.get("Authorization")
        captured["payload"] = json.loads(request.content.decode("utf-8"))
        return _chat_response("四月，雨。", usage={"prompt_tokens": 100, "completion_tokens": 50})

    client = _client(handler)
    response = await client.complete(
        [{"role": "system", "content": "L0"}, {"role": "user", "content": "写一场雨"}],
        temperature=0.6,
        max_tokens=256,
    )

    assert captured["method"] == "POST"
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    assert captured["auth"] == "Bearer sk-test"
    payload = captured["payload"]
    assert payload["model"] == "deepseek-flash"
    assert payload["temperature"] == 0.6
    assert payload["max_tokens"] == 256
    assert payload["stream"] is False
    assert payload["messages"][1]["content"] == "写一场雨"

    assert isinstance(response, LlmResponse)
    assert response.text == "四月，雨。"
    assert response.prompt_tokens == 100
    assert response.completion_tokens == 50
    assert response.model == "deepseek-flash"
    assert response.cost_cny == pytest.approx(0.002)
    assert client.last_response is response


async def test_complete_model_override():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content.decode("utf-8"))
        return _chat_response("ok")

    client = _client(handler)
    response = await client.complete([{"role": "user", "content": "hi"}], model="deepseek-test")
    assert captured["payload"]["model"] == "deepseek-test"
    assert response.model == "deepseek-test"


async def test_complete_without_key_raises_and_does_not_call_network():
    called = []

    def handler(request: httpx.Request) -> httpx.Response:
        called.append(request)
        return _chat_response("should not happen")

    client = DeepSeekClient(api_key="", mock=False, transport=httpx.MockTransport(handler))
    with pytest.raises(LlmUnavailable) as excinfo:
        await client.complete([{"role": "user", "content": "hi"}])
    assert excinfo.value.reason == "missing_api_key"
    assert called == []
    assert client.mock_configured is True


async def test_mock_env_flag_raises_unavailable(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    client = make_llm_client()
    assert client.available is False
    assert client.mock_configured is True
    with pytest.raises(LlmUnavailable) as excinfo:
        await client.complete([{"role": "user", "content": "hi"}])
    assert excinfo.value.reason == "mock_mode"


async def test_retry_then_success():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(503, json={"error": "busy"})
        return _chat_response("第三次成功")

    client = _client(handler, max_retries=2)
    response = await client.complete([{"role": "user", "content": "hi"}])
    assert response.text == "第三次成功"
    assert calls["n"] == 3


async def test_retry_exhausted_raises_unavailable():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(500, json={"error": "boom"})

    client = _client(handler, max_retries=1)
    with pytest.raises(LlmUnavailable) as excinfo:
        await client.complete([{"role": "user", "content": "hi"}])
    assert excinfo.value.reason == "retry_exhausted"
    assert calls["n"] == 2


async def test_non_retryable_http_error_fails_fast():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(401, json={"error": "unauthorized"})

    client = _client(handler, max_retries=2)
    with pytest.raises(LlmUnavailable) as excinfo:
        await client.complete([{"role": "user", "content": "hi"}])
    assert excinfo.value.status_code == 401
    assert calls["n"] == 1


async def test_stream_aggregation():
    sse = (
        'data: {"choices":[{"delta":{"content":"雨"}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"下了"}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"一夜"}}],"usage":{"prompt_tokens":10,"completion_tokens":3}}\n\n'
        "data: [DONE]\n\n"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=sse.encode("utf-8"), headers={"content-type": "text/event-stream"})

    client = _client(handler)
    response = await client.complete([{"role": "user", "content": "hi"}], stream=True)
    assert response.text == "雨下了一夜"
    assert response.streamed is True
    assert response.prompt_tokens == 10
    assert response.completion_tokens == 3


async def test_recorder_receives_each_call():
    recorded = []

    def handler(request: httpx.Request) -> httpx.Response:
        return _chat_response("ok", usage={"prompt_tokens": 2, "completion_tokens": 3})

    client = _client(handler, recorder=recorded.append)
    await client.complete([{"role": "user", "content": "hi"}])
    assert len(recorded) == 1
    assert recorded[0].text == "ok"


async def test_complete_text_returns_string():
    def handler(request: httpx.Request) -> httpx.Response:
        return _chat_response("你好")

    client = _client(handler)
    text = await client.complete_text([{"role": "user", "content": "hi"}])
    assert text == "你好"


def test_make_llm_client_from_settings(monkeypatch):
    for name in ("DEEPSEEK_API_KEY", "MOCK_LLM", "DEEPSEEK_BASE_URL", "DEEPSEEK_MODEL"):
        monkeypatch.delenv(name, raising=False)
    settings = SimpleNamespace(
        deepseek_api_key="sk-from-settings",
        deepseek_base_url="https://example.test/v1/",
        deepseek_model="deepseek-flash",
        mock_llm=False,
    )
    client = make_llm_client(settings)
    assert client.available is True
    assert client.api_key == "sk-from-settings"
    assert client.endpoint == "https://example.test/v1/chat/completions"
    assert client.model == "deepseek-flash"


def test_make_llm_client_settings_mock_offline(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-env")
    settings = SimpleNamespace(deepseek_api_key="", mock_llm=True)
    client = make_llm_client(settings)
    assert client.available is False
    assert client.mock_configured is True


# ---------------------------------------------------------------------------
# 提示分层
# ---------------------------------------------------------------------------


def test_prompts_layers_and_budget():
    req = _scene_request(viewport_width_px=320)
    pack = kn.fact_pack_from_request(req)
    messages = build_messages(req, pack, "zh")
    assert messages[0]["role"] == "system" and messages[-1]["role"] == "user"
    assert all(m["role"] in ("system", "user") for m in messages)
    system, user = messages[0]["content"], messages[-1]["content"]
    for layer in ("L0", "L1", "L5", "L6"):
        assert layer in system
    assert "300" in system and "120" in system  # 手机单屏/段落预算写进提示
    assert "ZHOU" in system or "西周" in system
    assert "L8" not in system  # 无记忆不注入 L8
    assert "L2" in user and "L4" in user and pack.hash in user
    assert "井邑" in user

    chatty = build_messages(
        _scene_request(), pack, "zh"
    )
    assert "L8" not in chatty[0]["content"]


def test_prompts_memory_filter_layer_injected():
    from jiazu_kernel.contracts import MemoryHit

    req = _scene_request()
    req_with_memory = SceneRequest(
        command=req.command,
        world=req.world,
        character=req.character,
        locale=req.locale,
        kind=req.kind,
        memories=(MemoryHit("M-1", "past_life", "一座极大的城。", 0.4),),
        viewport_width_px=req.viewport_width_px,
    )
    pack = kn.fact_pack_from_request(req_with_memory)
    system = build_messages(req_with_memory, pack, "zh")[0]["content"]
    assert "L8" in system
    assert "宿世之忆" in system
    assert "上辈子" in system  # 禁词表进入提示


def test_prompts_english_layer():
    req = _scene_request(locale=Locale.EN)
    pack = kn.fact_pack_from_request(req)
    messages = build_messages(req, pack, "en")
    assert "EN-ARCHAIC-I" in messages[0]["content"]
    assert "Fact Pack" in messages[-1]["content"]
    assert "200" in messages[0]["content"]


def test_translation_messages_include_source():
    req = _scene_request(locale=Locale.EN)
    pack = kn.fact_pack_from_request(req)
    messages = build_translation_messages(CLEAN_ZH, req, pack)
    assert "Translation Task" in messages[1]["content"]
    assert CLEAN_ZH in messages[1]["content"]
    assert pack.hash in messages[1]["content"]


def test_screen_contract_matches_docs():
    contract = screen_contract(_scene_request(viewport_width_px=320), "zh")
    assert contract["viewport"] == "S1"
    assert contract["screen"] == 300
    assert contract["paragraph"] == 120
    assert contract["total"] == 2000


# ---------------------------------------------------------------------------
# Narrator：模板路径 / 降级 / 分屏
# ---------------------------------------------------------------------------


async def test_offline_narrator_is_not_available():
    narrator = Narrator(offline=True)
    assert narrator.available is False


async def test_narrator_without_key_uses_template():
    narrator = Narrator(offline=True)
    result = await narrator.generate(_scene_request())
    assert result.fallback_used is True
    assert result.model == "mock-template"
    assert 2 <= len(result.blocks) <= 4
    assert [block.chunk_seq for block in result.blocks] == list(range(1, len(result.blocks) + 1))
    assert all(block.locale == Locale.ZH for block in result.blocks)
    assert all(block.fact_pack_hash for block in result.blocks)
    assert all(block.time_label == "成王三年" and block.place_label == "井邑" for block in result.blocks)
    assert all(block.actions for block in result.blocks)
    assert kn.gates_passed(result.gate_trace)


async def test_narrator_mock_request_never_calls_network():
    called = []

    def handler(request: httpx.Request) -> httpx.Response:
        called.append(request)
        return _chat_response("should not happen")

    narrator = Narrator(llm=_client(handler))
    result = await narrator.generate(_scene_request(mock=True))
    assert called == []
    assert result.fallback_used is True
    assert result.blocks


async def test_narrator_llm_success_and_dialogue_parsing():
    def handler(request: httpx.Request) -> httpx.Response:
        return _chat_response(CLEAN_ZH_DIALOGUE, usage={"prompt_tokens": 80, "completion_tokens": 40})

    narrator = Narrator(llm=_client(handler))
    result = await narrator.generate(_scene_request())
    assert result.fallback_used is False
    assert result.model == "deepseek-flash"
    assert result.prompt_tokens == 80
    assert result.completion_tokens == 40
    assert result.cost_cny > 0
    assert len(result.blocks) >= 1
    joined = _block_text(result)
    assert "铜铃" in joined
    assert any(block.dialogue for block in result.blocks)
    speaker = result.blocks[0].dialogue[0].speaker
    assert speaker == "母亲"


async def test_narrator_gate_fallback_strips_anachronism():
    def handler(request: httpx.Request) -> httpx.Response:
        return _chat_response("你从袖中掏出手机看了看。", usage={"prompt_tokens": 10, "completion_tokens": 10})

    narrator = Narrator(llm=_client(handler))
    result = await narrator.generate(_scene_request())
    assert result.fallback_used is True
    assert "手机" not in _block_text(result)
    failed = [r for r in result.gate_trace if not r.passed]
    assert failed and failed[0].gate == GateName.RULE
    # 模板兜底本身仍然通过闸门（trace 末尾的模板段为 PASS）
    assert any(r.gate == GateName.RULE and r.passed for r in result.gate_trace)


async def test_narrator_handles_llm_exception_without_raising():
    class BoomClient:
        model = "boom"
        available = True

        async def complete(self, *args, **kwargs):
            raise RuntimeError("network exploded")

    narrator = Narrator(llm=BoomClient())
    result = await narrator.generate(_scene_request())
    assert result.fallback_used is True
    assert result.blocks


async def test_narrator_respects_mobile_text_budget():
    narrator = Narrator(offline=True)
    req = _scene_request(viewport_width_px=320)
    result = await narrator.generate(req)
    for block in result.blocks:
        text = "\n".join(p.text for p in block.body)
        assert kn.weight(text, "zh") <= 300
    assert result.blocks[-1].meta["is_last"] is True
    assert result.blocks[-1].meta["viewport"] == "S1"


async def test_narrator_reduced_motion_meta():
    narrator = Narrator(offline=True)
    req = _scene_request()
    req = SceneRequest(
        command=req.command,
        world=req.world,
        character=req.character,
        locale=req.locale,
        kind=req.kind,
        viewport_width_px=req.viewport_width_px,
        reduced_motion=True,
    )
    result = await narrator.generate(req)
    assert all(block.meta["stream"] == "single_flush" for block in result.blocks)


async def test_narrator_bilingual_same_fact_pack_hash():
    narrator = Narrator(offline=True)
    zh, en = await narrator.generate_bilingual(_scene_request())
    assert zh.blocks and en.blocks
    zh_hashes = {block.fact_pack_hash for block in zh.blocks}
    en_hashes = {block.fact_pack_hash for block in en.blocks}
    assert len(zh_hashes) == 1
    assert zh_hashes == en_hashes
    assert all(block.locale == Locale.ZH for block in zh.blocks)
    assert all(block.locale == Locale.EN for block in en.blocks)
    # 真实 G6（结构版）追加在 EN trace 末尾且通过
    g6 = [r for r in en.gate_trace if r.gate == GateName.BILINGUAL]
    assert g6 and g6[-1].passed
    assert "structural" in g6[-1].detail
    # 英文单屏 ≤200 words
    for block in en.blocks:
        text = "\n".join(p.text for p in block.body)
        assert kn.weight(text, "en") <= 200


async def test_narrator_bilingual_g6_rejects_number_drift():
    class BadEnClient:
        model = "deepseek-flash"
        available = True

        async def complete(self, messages, **kwargs):
            # EN 侧系统提示是英文（L0 World Bible），ZH 侧是中文
            if "[L0 World Bible" in messages[0]["content"]:
                # 英文侧单语言闸门通过（无现代词/无现代单位），但数值与 ZH 不一致
                return LlmResponse(text="The millet was 3 shi.", model="deepseek-flash")
            return LlmResponse(text=CLEAN_ZH, model="deepseek-flash")

    narrator = Narrator(llm=BadEnClient())
    zh, en = await narrator.generate_bilingual(_scene_request())
    g6 = [r for r in en.gate_trace if r.gate == GateName.BILINGUAL]
    assert g6 and not g6[-1].passed
    assert "NUMBER_MISMATCH" in g6[-1].detail
    assert en.fallback_used is True


# ---------------------------------------------------------------------------
# Mock 模板与 MockNarrator
# ---------------------------------------------------------------------------


async def test_mock_narrator_matches_contract():
    narrator = MockNarrator()
    result = await narrator.generate(_scene_request())
    assert result.blocks
    assert result.model == "mock-template"
    assert result.fallback_used is True
    assert all(block.meta["mock"] is True for block in result.blocks)


def test_mock_screens_are_deterministic_and_bounded():
    req = _scene_request(viewport_width_px=320)
    first = mock_screens(req, "zh")
    second = mock_screens(req, "zh")
    assert first == second
    assert 2 <= len(first) <= 4
    assert all(kn.weight(screen, "zh") <= 300 for screen in first)
    text = "\n\n".join(first)
    assert "成王三年" in text and "井邑" in text


def test_mock_english_screens_are_bounded():
    req = _scene_request(locale=Locale.EN, viewport_width_px=320)
    screens = mock_screens(req, "en")
    assert 2 <= len(screens) <= 4
    assert all(kn.weight(screen, "en") <= 200 for screen in screens)
    text = "\n\n".join(screens)
    assert not any("\u4e00" <= char <= "\u9fff" for char in text)
    assert "past life" not in text.lower()


def test_mock_text_passes_gates_for_all_scene_kinds():
    for kind in SceneKind:
        for locale in ("zh", "en"):
            req = _scene_request(kind=kind, locale=Locale.EN if locale == "en" else Locale.ZH)
            text = render_mock_text(req, locale)
            pack = kn.fact_pack_from_request(req)
            results = kn.run_gates(text, pack, locale)
            assert kn.gates_passed(results), (kind, locale, [r.detail for r in results if not r.passed])


def test_mock_encounter_does_not_reveal_full_name():
    stranger = StrangerCard(
        stranger_id="ST-1",
        kind=StrangerKind.NPC,
        display_name=None,
        hint="一个挑担的年轻人",
        location_id="PL-0007",
    )
    req = _scene_request(kind=SceneKind.ENCOUNTER, nearby=(stranger,))
    text = render_mock_text(req, "zh")
    assert "一个挑担的年轻人" in text


def test_mock_uses_fact_pack_consistent_with_request():
    req = _scene_request()
    pack = kn.fact_pack_from_request(req)
    assert pack.hash
    assert any(f.key == "person.self.name" and f.value == "井季禾" for f in pack.facts)


# ---------------------------------------------------------------------------
# G6 结构与闸门编排
# ---------------------------------------------------------------------------


def test_gate_bilingual_accepts_clean_pair():
    result = gate_bilingual(CLEAN_ZH, CLEAN_EN, kn.build_fact_pack("SC-1", []))
    assert result.gate == GateName.BILINGUAL
    assert result.passed, result.detail
    assert "ok(structural" in result.detail


def test_gate_bilingual_rejects_missing_side():
    assert not gate_bilingual("", CLEAN_EN).passed
    assert not gate_bilingual(CLEAN_ZH, "").passed


def test_gate_bilingual_rejects_past_life_direct():
    result = gate_bilingual(CLEAN_ZH, "He remembered his past life.", None)
    assert not result.passed
    assert "PAST_LIFE_DIRECT_EN" in result.detail


def test_gate_bilingual_rejects_number_mismatch():
    result = gate_bilingual("粟三石。", "Three measures, 3 shi.", None)
    assert not result.passed
    assert "NUMBER_MISMATCH" in result.detail


def test_gate_bilingual_rejects_chinese_in_english_slot():
    result = gate_bilingual(CLEAN_ZH, "四月，镐京的雨下了一夜。井边的土是软的。", None)
    assert not result.passed
    assert "EN_NOT_ENGLISH" in result.detail


def test_run_bilingual_gates_runs_all_six_per_side():
    results = run_bilingual_gates(CLEAN_ZH, CLEAN_EN, kn.build_fact_pack("SC-1", []))
    assert len(results) == 13  # 6 道 ZH + 6 道 EN + 1 道 G6 双侧比对
    assert all_passed(results)
    assert [r.gate for r in results[-1:]] == [GateName.BILINGUAL]


def test_make_narrator_factory_offline():
    narrator = make_narrator(offline=True)
    assert isinstance(narrator, Narrator)
    assert narrator.available is False


async def test_narrator_passes_era_tag_to_gates():
    """多时代档位：han_wei 请求的 mock 场景同样能过六道闸门。"""
    from dataclasses import replace

    req = replace(_scene_request(), era_tag="han_wei")
    narrator = Narrator(offline=True)
    result = await narrator.generate(req)
    assert kn.gates_passed(result.gate_trace), [g for g in result.gate_trace if not g.passed]
    assert any(g.gate.value == "G3" for g in result.gate_trace)
    assert any(g.gate.value == "G4" for g in result.gate_trace)


def test_era_card_injected_into_system_prompt():
    from dataclasses import replace

    from jiazu_api.narrative import prompts

    pre = prompts.build_messages(_scene_request(), None, "zh")[0]["content"]
    han_req = replace(_scene_request(), era_tag="han_wei")
    han = prompts.build_messages(han_req, None, "zh")[0]["content"]
    assert "西周" in pre
    assert "汉魏" in han
    assert "郡县" in han
    assert "科举" in han  # 汉魏禁忌里仍无科举
    en_req = replace(_scene_request(), era_tag="tang_song", locale=Locale.EN)
    en = prompts.build_messages(en_req, None, "en")[0]["content"]
    assert "Tang–Song" in en


def test_era_prompt_includes_dress_and_money():
    from dataclasses import replace

    from jiazu_api.narrative import prompts

    req = replace(_scene_request(), era_tag="tang_song")
    text = prompts.build_messages(req, None, "zh")[0]["content"]
    assert "圆领袍" in text
    assert "开元通宝" in text
    assert "官家" in text


def test_character_items_injected_into_prompt():
    from dataclasses import replace

    from jiazu_api.narrative import prompts

    req = _scene_request()
    char = replace(req.character, items=("陶罐", "竹简数片"))
    req = replace(req, character=char)
    zh = prompts.user_prompt(req, None, "zh")
    assert "随身" in zh and "陶罐" in zh


async def test_complete_stream_yields_deltas_and_usage():
    import json

    import httpx

    from jiazu_api.llm.client import DeepSeekClient

    chunks = [
        {"choices": [{"delta": {"content": "天刚"}}]},
        {"choices": [{"delta": {"content": "泛白。"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}},
    ]
    body = "".join("data: {}\n\n".format(json.dumps(c, ensure_ascii=False)) for c in chunks) + "data: [DONE]\n\n"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer test-key"
        return httpx.Response(200, content=body.encode("utf-8"), headers={"content-type": "text/event-stream"})

    client = DeepSeekClient(
        api_key="test-key",
        model="deepseek-flash",
        transport=httpx.MockTransport(handler),
        mock=False,
    )
    parts = []

    async def cb(text):
        parts.append(text)

    resp = await client.complete_stream([{"role": "user", "content": "hi"}], cb)
    assert "".join(parts) == "天刚泛白。"
    assert resp.text == "天刚泛白。"
    assert resp.completion_tokens == 5
    assert resp.streamed is True


def test_spring_autumn_era_card_not_western_zhou():
    from jiazu_api.narrative import prompts

    zh = prompts.era_system_layer("pre_qin", "zh", "春秋（王年未详）")
    assert "春秋" in zh
    assert "西周初年" not in zh
    en = prompts.era_system_layer("pre_qin", "en", "Spring and Autumn")
    assert "Spring and Autumn" in en
    assert "Early Western Zhou" not in en


def test_specific_dynasty_prompt_does_not_mix_other_dynasties():
    from jiazu_api.narrative import prompts

    zh = prompts.era_system_layer("tang_song", "zh", "唐（年号未详）")
    assert "唐" in zh
    assert "不得出现其他朝代" in zh
    en = prompts.era_system_layer("tang_song", "en", "Tang")
    assert "Tang" in en
    assert "Never import another dynasty" in en
