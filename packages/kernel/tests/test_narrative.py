"""内核叙事层纯函数测试（P0）。

覆盖：
- 视口分档与单屏预算（300 / 200 / 600 / 1200）
- 分屏：不超预算、不破句、保留段落、超长段落按句切、中英文口径
- 一拍一屏与末屏「你可做」动作钩子
- FactPack 规范化 JSON 与 sha256 稳定性、序列化往返
- 闸门 G1（穿越词/现代单位/场景总量）、G2（专名白名单）、
  G5（语体/记忆直述/AI 腔）、G6（结构占位）
"""

from __future__ import annotations

import json
import re

import pytest

from jiazu_kernel import narrative
from jiazu_kernel.contracts import (
    CharacterSnapshot,
    Command,
    Fact,
    GateName,
    Gender,
    IntentType,
    Locale,
    LocationSnapshot,
    SceneKind,
    SceneRequest,
    VolumeState,
    WorldSnapshot,
)

# ---------------------------------------------------------------------------
# 样本（全部为周档干净文本：无穿越词、无现代单位、无 AI 腔）
# ---------------------------------------------------------------------------

CLEAN_ZH = (
    "四月，镐京的雨下了一夜。井边的土是软的。"
    "母亲把最后一升粟倒进陶罐，刮了刮罐底。"
    "「今日去邑中，换些盐回来。」你应了一声。檐下的铜铃响了一下。"
)

SENTENCES_ZH = [
    "四月，镐京的雨下了一夜。",
    "井边的土是软的。",
    "母亲把最后一升粟倒进陶罐，刮了刮罐底。",
    "「今日去邑中，换些盐回来。」",
    "你应了一声。",
    "檐下的铜铃响了一下。",
    "父亲从里门回来，肩上落着雨。",
    "他把陶罐放在门槛边，没有进屋。",
]

CLEAN_EN = (
    "The rain fell all night over Haojing. The earth by the well was soft. "
    "Your mother poured the last measure of millet into the jar and scraped the bottom. "
    "\"Go to the settlement today,\" she said, \"and trade for salt.\" "
    "You answered her. The bronze bell under the eaves rang once."
)


def _long_zh(repeat: int = 30) -> str:
    return "".join(SENTENCES_ZH * repeat)


def _long_en(repeat: int = 60) -> str:
    return " ".join(
        ["The rain fell all night.", "The earth by the well was soft."] * repeat
    )


def _no_ws(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _screen_request(**overrides):
    world = WorldSnapshot(
        clock_generation=3,
        game_seconds=1046 * 365 * 86400 // 2,
        year_label="成王三年",
        volume_id="V01",
        volume_state=VolumeState.LIVE,
        location=LocationSnapshot(
            location_id="PL-0007",
            name="井邑",
            kind="邑",
            region_id="RG-01",
            weather="雨",
            season_label="春",
        ),
        scripted_events_due=("EV-0001",),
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
        locale=Locale.ZH,
        raw_text="问 母亲 家中田亩",
        intent=IntentType.ASK,
        target="母亲",
    )
    defaults = dict(
        command=command,
        world=world,
        character=character,
        locale=Locale.ZH,
        kind=SceneKind.DAILY,
        viewport_width_px=390,
    )
    defaults.update(overrides)
    return SceneRequest(**defaults)


# ---------------------------------------------------------------------------
# 视口与预算
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "width,expected",
    [(320, "S1"), (375, "S1"), (479, "S1"), (480, "S2"), (768, "S2"), (899, "S2"), (900, "S3"), (1280, "S3")],
)
def test_viewport_bands(width, expected):
    assert narrative.Viewport(width) == expected


def test_screen_budget_mobile_and_desktop():
    assert narrative.screen_budget("S1", "zh") == 300
    assert narrative.screen_budget("S1", "en") == 200
    assert narrative.screen_budget("S2", "zh") == 600
    assert narrative.screen_budget("S2", "en") == 380
    assert narrative.screen_budget("S3", "zh") == 1200
    assert narrative.screen_budget("S3", "en") == 760
    # 也接受像素宽度
    assert narrative.screen_budget(320, "zh") == 300


def test_paragraph_and_dialogue_caps():
    assert narrative.paragraph_cap("S1", "zh") == 120
    assert narrative.paragraph_cap("S1", "en") == 80
    assert narrative.dialogue_cap("S1", "zh") == 80
    assert narrative.dialogue_cap("S3", "zh") == 120
    assert narrative.inner_cap("S1", "zh") == 60


def test_count_han_and_words():
    # 汉字按字计；数字串按 1 字计；标点/空格不计
    assert narrative.count_han("你好，world 12") == 3
    assert narrative.count_han("成王三年") == 4
    assert narrative.count_words("thou art well-read") == 3
    assert narrative.weight("你好", "zh") == 2
    assert narrative.weight("you are", "en") == 2


# ---------------------------------------------------------------------------
# 分屏
# ---------------------------------------------------------------------------


def test_split_screens_short_text_is_one_screen():
    screens = narrative.split_screens(CLEAN_ZH, 320, "zh")
    assert len(screens) == 1
    assert screens[0].strip() == CLEAN_ZH


def test_split_screens_mobile_budget_and_no_sentence_break():
    text = _long_zh(30)
    screens = narrative.split_screens(text, 320, "zh")
    assert len(screens) >= 3
    assert all(narrative.weight(s, "zh") <= 300 for s in screens)
    for screen in screens:
        assert screen[-1] in "。！？」』”", screen
    # 不丢字（空白归一后逐字一致）
    assert _no_ws("".join(screens)) == _no_ws(text)


def test_split_screens_preserves_paragraphs_and_clamps_long_paragraph():
    text = "\n".join([SENTENCES_ZH[0] * 20, SENTENCES_ZH[1], SENTENCES_ZH[2] * 20])
    screens = narrative.split_screens(text, "S1", "zh")
    assert all(narrative.weight(s, "zh") <= 300 for s in screens)
    for screen in screens:
        for line in screen.split("\n"):
            assert narrative.weight(line, "zh") <= narrative.paragraph_cap("S1", "zh")
    assert _no_ws("".join(screens)) == _no_ws(text)


def test_split_screens_empty():
    assert narrative.split_screens("", "S1", "zh") == []
    assert narrative.split_screens("   \n ", "S1", "zh") == []


def test_split_screens_english_budget():
    text = _long_en(60)
    screens = narrative.split_screens(text, 320, "en")
    assert len(screens) >= 2
    assert all(narrative.weight(s, "en") <= 200 for s in screens)
    assert narrative.count_words(" ".join(screens)) == narrative.count_words(text)


def test_split_screens_pathological_sentence_still_fits():
    # 无标点的超长句：兜底硬切，单屏仍 ≤ 预算，且不丢字
    text = "粟" * 800
    screens = narrative.split_screens(text, "S1", "zh")
    assert all(narrative.weight(s, "zh") <= 300 for s in screens)
    assert _no_ws("".join(screens)) == text


def test_split_screens_viewport_only_changes_screen_count():
    text = _long_zh(20)
    s1 = narrative.split_screens(text, "S1", "zh")
    s3 = narrative.split_screens(text, "S3", "zh")
    assert len(s1) > len(s3)
    assert _no_ws("".join(s1)) == _no_ws("".join(s3)) == _no_ws(text)


# ---------------------------------------------------------------------------
# 一拍一屏（plan_screens）
# ---------------------------------------------------------------------------


def test_plan_screens_one_beat_per_screen_and_last_action_hook():
    beats = ["母亲把陶罐推到你面前。", "「这粟，是留给谁的？」"]
    screens = narrative.plan_screens(beats, "S1", "zh")
    assert len(screens) == 2
    assert all(narrative.weight(s, "zh") <= 300 for s in screens)
    assert "你可做" in screens[-1]
    assert screens[0].startswith("母亲把陶罐推到你面前")


def test_plan_screens_with_custom_hook():
    scenes = narrative.plan_screens(
        ["第一拍。", "第二拍。"], "S1", "zh", hooks=["（你伸手，还没碰到。）"]
    )
    assert "还没碰到" in scenes[0]
    assert "你可做" in scenes[-1]


def test_plan_screens_english_action_hook():
    screens = narrative.plan_screens(["The rain fell all night."], "S1", "en")
    assert screens[-1].endswith("(You may: look, ask, go.)")


def test_plan_screens_empty_gives_action_hook_only():
    screens = narrative.plan_screens([], "S1", "zh")
    assert len(screens) == 1
    assert "你可做" in screens[0]


# ---------------------------------------------------------------------------
# FactPack
# ---------------------------------------------------------------------------


def test_fact_pack_hash_is_order_independent_and_stable():
    facts = [Fact("b", "2"), Fact("a", "1", "person"), Fact("c", "3", "place")]
    p1 = narrative.build_fact_pack("SC-0001", facts)
    p2 = narrative.build_fact_pack("SC-0001", list(reversed(facts)))
    assert p1.hash == p2.hash
    assert len(p1.hash) == 64
    assert p1.locale_neutral is True
    # 同一输入多次构建 hash 一致
    assert narrative.build_fact_pack("SC-0001", facts).hash == p1.hash


def test_fact_pack_hash_changes_with_content_or_scene():
    base = narrative.build_fact_pack("SC-0001", [Fact("a", "1")])
    changed = narrative.build_fact_pack("SC-0001", [Fact("a", "2")])
    other_scene = narrative.build_fact_pack("SC-0002", [Fact("a", "1")])
    assert base.hash != changed.hash
    assert base.hash != other_scene.hash


def test_fact_pack_json_roundtrip():
    pack = narrative.build_fact_pack("SC-0001", [Fact("person.name", "井季禾", "person")])
    payload = narrative.pack_to_json(pack)
    restored = narrative.pack_from_json(payload)
    assert restored.hash == pack.hash
    assert restored.scene_id == pack.scene_id
    assert restored.facts == pack.facts
    assert narrative.pack_from_json(json.loads(payload)).hash == pack.hash


def test_fact_pack_json_distrusts_stale_hash():
    pack = narrative.build_fact_pack("SC-0001", [Fact("a", "1")])
    data = json.loads(narrative.pack_to_json(pack))
    data["hash"] = "deadbeef"
    restored = narrative.pack_from_json(data)
    assert restored.hash == pack.hash


def test_fact_pack_from_request_is_locale_neutral():
    req_zh = _screen_request(locale=Locale.ZH)
    req_en = _screen_request(locale=Locale.EN)
    pack_zh = narrative.fact_pack_from_request(req_zh)
    pack_en = narrative.fact_pack_from_request(req_en)
    assert pack_zh.hash == pack_en.hash
    values = {f.key: f.value for f in pack_zh.facts}
    assert values["person.self.name"] == "井季禾"
    assert values["place.name"] == "井邑"
    assert values["world.year_label"] == "成王三年"
    assert values["person.self.first_life"] == "true"


# ---------------------------------------------------------------------------
# 闸门
# ---------------------------------------------------------------------------


def test_clean_zh_text_passes_all_p0_gates():
    results = narrative.run_gates(CLEAN_ZH, None, "zh")
    assert [r.gate for r in results] == [
        GateName.RULE,
        GateName.KNOWLEDGE,
        GateName.CAUSAL,
        GateName.PERSONA,
        GateName.REGISTER,
        GateName.BILINGUAL,
    ]
    assert narrative.gates_passed(results), [r.detail for r in results]
    assert narrative.failed_gate_names(results) == []


def test_clean_en_text_passes_all_p0_gates():
    results = narrative.run_gates(CLEAN_EN, None, "en")
    assert narrative.gates_passed(results), [r.detail for r in results]


def test_empty_text_fails_g1():
    results = narrative.run_gates("", None, "zh")
    assert not narrative.gates_passed(results)
    assert "EMPTY_TEXT" in results[0].detail


def test_anachronism_word_list_is_public_constant():
    # 词表是公开常量，app 层可预检（不得依赖闸门私有实现）
    for term in ("手机", "皇帝", "科举", "上辈子", "公元"):
        assert term in narrative.ANACHRONISM_ZH
    assert "手机" not in narrative.REGISTER_BAN_ZH
    assert "上辈子" in narrative.REGISTER_BAN_ZH


def test_g1_blocks_modern_object():
    results = narrative.run_gates("你从袖中掏出手机看了看。", None, "zh")
    g1 = results[0]
    assert g1.gate == GateName.RULE
    assert not g1.passed
    assert "手机" in g1.detail
    assert g1.hard_failure is True
    assert not narrative.gates_passed(results)


@pytest.mark.parametrize("text,term", [("公元前一千年，天下大乱。", "公元"), ("皇帝派来了使者。", "皇帝"), ("他准备去参加科举。", "科举")])
def test_g1_blocks_era_anachronisms(text, term):
    g1 = narrative.run_gates(text, None, "zh")[0]
    assert not g1.passed
    assert term in g1.detail


def test_g1_and_g2_block_later_era_entity():
    text = "汉朝的使节到了邑中。"
    results = narrative.run_gates(text, None, "zh")
    by_gate = {r.gate: r for r in results}
    assert not by_gate[GateName.RULE].passed
    assert not by_gate[GateName.KNOWLEDGE].passed
    assert "汉朝" in by_gate[GateName.KNOWLEDGE].detail


def test_g2_requires_known_proper_names():
    text = "姜子牙曰：「此处可居。」"
    results = narrative.run_gates(text, None, "zh")
    g2 = results[1]
    assert g2.gate == GateName.KNOWLEDGE
    assert not g2.passed
    assert "姜子牙" in g2.detail
    # 明确登记为在场人物后放行
    allowed = narrative.run_gates(text, None, "zh", present_names=("姜子牙",))
    assert allowed[1].passed, allowed[1].detail


def test_g2_accepts_fact_pack_person():
    pack = narrative.build_fact_pack("SC-0001", [Fact("person.self.name", "井季禾", "person")])
    good = narrative.run_gates("井季禾曰：「雨要停了。」", pack, "zh")
    assert good[1].passed, good[1].detail
    bad = narrative.run_gates("微仲亢曰：「雨要停了。」", pack, "zh")
    assert not bad[1].passed
    assert "微仲亢" in bad[1].detail


def test_g2_ignores_common_kinship_nouns():
    results = narrative.run_gates("母亲说：「回来吃饭。」父亲没有应声。", None, "zh")
    assert results[1].passed, results[1].detail


@pytest.mark.parametrize("text", ["他忽然想起上辈子的事。", "他说自己是穿越来的。", "这是前世的记忆。"])
def test_g5_blocks_past_life_direct_speech(text):
    results = narrative.run_gates(text, None, "zh")
    g5 = results[4]
    assert g5.gate == GateName.REGISTER
    assert not g5.passed
    assert "BAN_HARD" in g5.detail


def test_g5_blocks_ai_tone():
    results = narrative.run_gates("这一刻，他仿佛听见了很远的声音。", None, "zh")
    g5 = results[4]
    assert not g5.passed
    assert "AI_TONE" in g5.detail


def test_g5_blocks_en_contractions_and_ai_words():
    contractions = narrative.run_gates("He doesn't know the way home.", None, "en")
    assert not contractions[4].passed
    assert "CONTRACTION" in contractions[4].detail
    ai = narrative.run_gates("A tapestry of fate covered the village.", None, "en")
    assert not ai[4].passed


def test_g5_allows_single_as_if():
    results = narrative.run_gates("He stopped as if he had heard a bell.", None, "en")
    assert results[4].passed, results[4].detail


def test_g1_blocks_modern_units_with_digits():
    results = narrative.run_gates("他等了 3 分钟。", None, "zh")
    assert not results[0].passed


def test_g1_blocks_scene_total_overlong():
    results = narrative.run_gates("粟" * 2100, None, "zh")
    g1 = results[0]
    assert not g1.passed
    assert "SCENE_OVERLONG" in g1.detail


def test_g6_is_structural_placeholder_and_annotated():
    results = narrative.run_gates(CLEAN_ZH, narrative.build_fact_pack("SC-1", []), "zh")
    g6 = results[5]
    assert g6.gate == GateName.BILINGUAL
    assert g6.passed
    assert "structural_placeholder" in g6.detail


def test_gate_helpers():
    results = narrative.run_gates("手机", None, "zh")
    assert not narrative.gates_passed(results)
    assert "G1" in narrative.failed_gate_names(results)
    assert narrative.hard_failed(results)
    summary = narrative.gate_trace_summary(results)
    assert "G1=FAIL" in summary
    assert "G6=PASS" in summary


def test_anachronism_hits_shape():
    hits = narrative.anachronism_hits("你拿着手机，坐着汽车。", "zh")
    terms = [h[0] for h in hits]
    assert "手机" in terms and "汽车" in terms
    assert all(len(h) == 3 for h in hits)
    en_hits = narrative.anachronism_hits("He checked his phone.", "en")
    assert en_hits and en_hits[0][0] == "phone"


def test_default_action_hook_is_not_cheap_foreshadowing():
    for hook in narrative.DEFAULT_ACTION_HOOK.values():
        assert "欲知后事" not in hook
        assert "……" not in hook


# ---------------------------------------------------------------------------
# G3 因果 / G4 人物一致性（P0 启发式）
# ---------------------------------------------------------------------------


def test_g3_rejects_uncaused_world_claim():
    results = narrative.run_gates("你忽然登基为天子。", None, "zh", present_names=("你",))
    g3 = next(r for r in results if r.gate == GateName.CAUSAL)
    assert not g3.passed
    assert "UNCAUSED_WORLD_CLAIM" in g3.detail


def test_g3_allows_normal_scene():
    results = narrative.run_gates(CLEAN_ZH, None, "zh")
    g3 = next(r for r in results if r.gate == GateName.CAUSAL)
    assert g3.passed, g3.detail


def test_g4_rejects_unknown_speaker():
    results = narrative.run_gates("张三曰：「今日有雨。」", None, "zh", present_names=("井季禾",))
    g4 = next(r for r in results if r.gate == GateName.PERSONA)
    assert not g4.passed
    assert "UNKNOWN_SPEAKER" in g4.detail


def test_g4_allows_present_and_common_speakers():
    ok = narrative.run_gates("井季禾曰：「今日有雨。」", None, "zh", present_names=("井季禾",))
    g4 = next(r for r in ok if r.gate == GateName.PERSONA)
    assert g4.passed, g4.detail
    common = narrative.run_gates("母亲说：「回来吃饭。」", None, "zh", present_names=("井季禾",))
    g4c = next(r for r in common if r.gate == GateName.PERSONA)
    assert g4c.passed, g4c.detail


def test_era_tag_allows_era_terms_in_g1():
    # 唐宋：科举/长安属于本时代
    ok = narrative.run_gates("他准备去参加科举。", None, "zh", era_tag="tang_song")
    g1 = next(r for r in ok if r.gate == GateName.RULE)
    assert g1.passed, g1.detail
    # 先秦：同一句仍是穿越
    bad = narrative.run_gates("他准备去参加科举。", None, "zh")
    g1b = next(r for r in bad if r.gate == GateName.RULE)
    assert not g1b.passed


def test_era_tag_g5_era_taboo():
    bad = narrative.run_gates("席上摆着一部手机。", None, "zh", era_tag="pre_qin")
    g5 = next(r for r in bad if r.gate == GateName.REGISTER)
    assert not g5.passed and "ERA_TABOO" in g5.detail
    ok = narrative.run_gates("席上摆着一部手机。", None, "zh", era_tag="modern")
    g5ok = next(r for r in ok if r.gate == GateName.REGISTER)
    assert g5ok.passed, g5ok.detail
