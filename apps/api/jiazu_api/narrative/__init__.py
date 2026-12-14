"""叙事管线（API 层）：提示、闸门、Narrator、模板降级。

对外入口::

    from jiazu_api.narrative import make_narrator, MockNarrator

    narrator = make_narrator(settings)          # 无 key 时自动降级模板
    result = await narrator.generate(scene_request)

分层（docs/05）：
- ``prompts``  L0–L8 分层提示组装（纯字符串）；
- ``gates``    G1/G2/G5（转调内核）+ G6 双语结构比对；
- ``narrator`` 事实包 → LLM/mock → 闸门 → 分屏 → ``SceneBlock``；
- ``mock``     确定性模板叙事（无 key / CI / 演示）。
"""

from __future__ import annotations

from .gates import (
    PAST_LIFE_DIRECT_EN,
    all_passed,
    failure_summary,
    gate_bilingual,
    run_bilingual_gates,
    run_text_gates,
    trace_to_meta,
)
from .mock import mock_scene_summary, mock_screens, render_mock_text
from .narrator import (
    DEFAULT_ACTIONS_EN,
    DEFAULT_ACTIONS_ZH,
    MockNarrator,
    Narrator,
    default_actions,
    make_narrator,
    normalize_llm_text,
)
from .prompts import (
    REGISTER_EN,
    REGISTER_ZH,
    build_messages,
    build_translation_messages,
    format_fact_pack,
    scene_kind_label,
    screen_contract,
    system_prompt,
    user_prompt,
)

__all__ = [
    "DEFAULT_ACTIONS_EN",
    "DEFAULT_ACTIONS_ZH",
    "MockNarrator",
    "Narrator",
    "PAST_LIFE_DIRECT_EN",
    "REGISTER_EN",
    "REGISTER_ZH",
    "all_passed",
    "build_messages",
    "build_translation_messages",
    "default_actions",
    "failure_summary",
    "format_fact_pack",
    "gate_bilingual",
    "make_narrator",
    "mock_scene_summary",
    "mock_screens",
    "normalize_llm_text",
    "render_mock_text",
    "run_bilingual_gates",
    "run_text_gates",
    "scene_kind_label",
    "screen_contract",
    "system_prompt",
    "trace_to_meta",
    "user_prompt",
]
