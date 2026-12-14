"""FactPack 渲染：按重要度分级 + 字符预算。

事实按 key 前缀归入三级：
- must（0）：人物/地点/时间/季节/身份/动作契约/因果/场景种子/脚本史事/上一场。
- prefer（1）：称号/人格/物品/技能/戏剧/在场/缺席/社会/历史/近期活动。
- drop（2）：其余。
渲染时 must 事实即使超出预算也保留；prefer/drop 在预算耗尽后截断。
"""

from __future__ import annotations

from typing import Iterable, List, Sequence

_MUST_PREFIXES = (
    "character.name",
    "character.age",
    "character.gender",
    "character.premise",
    "place.",
    "time.",
    "season.",
    "identity.",
    "world.",
    "action.",
    "causal.",
    "scene.seed",
    "scene.hook",
    "history.scripted",
    "continuity.last_scene",
    "life.memory_brief",
)
_PREFER_PREFIXES = (
    "character.titles",
    "character.persona",
    "honor.",
    "life.items",
    "life.skill",
    "life.chronicle",
    "drama.",
    "present.",
    "absent.",
    "social.",
    "history.recent",
    "continuity.",
    "recent.activity",
    "relation.",
    "household.",
    "heirloom.",
    "contract.",
    "omen.",
    "letter.",
    "board.",
    "community.",
    "cult.",
    "karma.",
    "memory.past",
)


def tier_of(key: str) -> int:
    for prefix in _MUST_PREFIXES:
        if key.startswith(prefix):
            return 0
    for prefix in _PREFER_PREFIXES:
        if key.startswith(prefix):
            return 1
    return 2


# 同一层内，先给“这个人自己”的事实（人格/功业/编年/关系/因果/跨世记忆），
# 再给共享的世界纹理；否则预算紧张时，个人连续性最先被截断。
_PERSONAL_PREFIXES = (
    "character.persona",
    "honor.",
    "life.chronicle",
    "life.items",
    "life.skill",
    "relation.",
    "karma.",
    "memory.past",
    "heirloom.",
    "drama.",
    "omen.",
    "letter.",
    "contract.",
    "household.",
    "social.",
)


def _personal_rank(key: str) -> int:
    return 0 if any(key.startswith(p) for p in _PERSONAL_PREFIXES) else 1


def ordered(facts: Sequence) -> List:
    """稳定排序：must(0) → prefer(1) → drop(2)；同层内个人事实先于共享纹理。"""
    return sorted(facts, key=lambda f: (tier_of(f.key), _personal_rank(f.key)))


def render(facts: Iterable, *, max_chars: int = 6000, max_facts: int = 200) -> List[str]:
    lines: List[str] = []
    total = 0
    for fact in ordered(list(facts)):
        line = "{}={}".format(fact.key, fact.value)
        if len(lines) >= max_facts:
            break
        over = bool(lines) and total + len(line) > max_chars
        if over and tier_of(fact.key) > 0:
            break
        lines.append(line)
        total += len(line) + 1
    return lines
