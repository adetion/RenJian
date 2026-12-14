"""API 侧闸门编排（P0）。

内核 ``jiazu_kernel.narrative.run_gates`` 负责可判定的 G1/G2/G5 与 G6 结构占位；
本模块补上**G6 双语一致性**（必须同时看到 ZH 与 EN 两侧文本，所以只能放在 API 层）：

``gate_bilingual`` 只做 P0 可判定的结构比对：
1. 两侧非空、语种与文字系统匹配；
2. 同一个 fact_pack hash；
3. 英文侧不得直述宿世之忆（"past life" 等，05.9.8 第 7 条）；
4. 阿拉伯数字集合一致（数值事实不得中英漂移）。

真正的「事实集等价」需要 S8 抽取 + KG，属 P1；P0 用结构比对兜底，
并在 ``detail`` 中显式标注 ``structural``，避免被误当成完整 G6。
"""

from __future__ import annotations

import re
from typing import Iterable, List, Optional, Sequence, Tuple

from jiazu_kernel import narrative as kn
from jiazu_kernel.contracts import FactPack, GateName, GateResult

#: 英文侧宿世之忆直述（05.9.1 Direct 形态，100% 判废；docs/05 05.9.8-7）
PAST_LIFE_DIRECT_EN: Tuple[str, ...] = (
    "past life",
    "past lives",
    "previous life",
    "previous incarnation",
    "in my last life",
    "when i lived before",
    "i remember dying",
    "reincarnat",
)

#: 英文里允许出现的 CJK 上限（专名括注），超过视为「英文线混入中文正文」
EN_MAX_CJK_RATIO = 0.10

_DIGITS_RE = re.compile(r"\d+")
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
_LATIN_RE = re.compile(r"[A-Za-z]")


def _gate(passed: bool, detail: str = "", hard: bool = False) -> GateResult:
    return GateResult(gate=GateName.BILINGUAL, passed=bool(passed), detail=detail, hard_failure=bool(hard))


def _digit_set(text: str) -> set:
    return set(_DIGITS_RE.findall(text or ""))


def gate_bilingual(zh_text: str, en_text: str, fact_pack: Optional[FactPack] = None) -> GateResult:
    """G6（P0 结构版）：中英两侧同一事实包、同一数值、英文不得直述前世。"""

    zh_text = (zh_text or "").strip()
    en_text = (en_text or "").strip()
    if not zh_text:
        return _gate(False, "EMPTY_ZH", hard=True)
    if not en_text:
        return _gate(False, "EMPTY_EN", hard=True)

    if fact_pack is not None and not fact_pack.hash:
        return _gate(False, "MISSING_FACT_PACK_HASH", hard=True)

    # 英文线必须是英文：CJK 占比过高说明把中文正文直接塞进了 EN 槽位。
    cjk = len(_CJK_RE.findall(en_text))
    latin = len(_LATIN_RE.findall(en_text))
    if latin == 0:
        return _gate(False, "EN_NOT_ENGLISH: no Latin letters", hard=True)
    if cjk / float(cjk + latin) > EN_MAX_CJK_RATIO:
        return _gate(False, "EN_NOT_ENGLISH: cjk_ratio=%.2f" % (cjk / float(cjk + latin)), hard=True)

    lowered = en_text.lower()
    for phrase in PAST_LIFE_DIRECT_EN:
        if phrase in lowered:
            return _gate(False, "PAST_LIFE_DIRECT_EN:" + phrase, hard=True)

    # 数值事实中英不得漂移（P0 只比阿拉伯数字；中文数字写法不在此列）
    zh_digits, en_digits = _digit_set(zh_text), _digit_set(en_text)
    if zh_digits != en_digits:
        return _gate(
            False,
            "NUMBER_MISMATCH: zh=%s en=%s" % (sorted(zh_digits), sorted(en_digits)),
            hard=False,
        )

    return _gate(
        True,
        "ok(structural, fact_pack_hash=%s)" % (getattr(fact_pack, "hash", "") or "none"),
    )


def run_text_gates(
    text: str,
    fact_pack: Optional[FactPack] = None,
    locale: str = "zh",
    *,
    present_names: Sequence[str] = (),
    present_places: Sequence[str] = (),
    era_tag: str = "pre_qin",
) -> List[GateResult]:
    """单语闸门（G1–G6 可判定子集），转调内核纯函数。"""

    return kn.run_gates(
        text,
        fact_pack,
        locale,
        present_names=present_names,
        present_places=present_places,
        era_tag=era_tag,
    )


def run_bilingual_gates(
    zh_text: str,
    en_text: str,
    fact_pack: Optional[FactPack] = None,
    *,
    present_names: Sequence[str] = (),
    present_places: Sequence[str] = (),
    era_tag: str = "pre_qin",
) -> List[GateResult]:
    """双语闸门：双方各 6 条 + 真正的 G6（追加在最后）。"""

    results = run_text_gates(zh_text, fact_pack, "zh", present_names=present_names, present_places=present_places)
    results.extend(run_text_gates(en_text, fact_pack, "en", present_names=present_names, present_places=present_places))
    results.append(gate_bilingual(zh_text, en_text, fact_pack))
    return results


def all_passed(results: Sequence[GateResult]) -> bool:
    return bool(results) and all(result.passed for result in results)


def failure_summary(results: Iterable[GateResult]) -> str:
    """失败摘要（写日志 / SSE meta；不含正文）。"""

    parts: List[str] = []
    for result in results or ():
        if result.passed:
            continue
        name = str(getattr(result.gate, "value", result.gate))
        parts.append("%s:%s" % (name, result.detail))
    return " | ".join(parts)


def trace_to_meta(results: Sequence[GateResult]) -> List[dict]:
    """闸门 trace 的可 JSON 化形式（SSE / 落库 meta 用）。"""

    out: List[dict] = []
    for result in results or ():
        out.append(
            {
                "gate": str(getattr(result.gate, "value", result.gate)),
                "passed": bool(result.passed),
                "detail": result.detail,
                "hard_failure": bool(result.hard_failure),
            }
        )
    return out


__all__ = [
    "PAST_LIFE_DIRECT_EN",
    "all_passed",
    "failure_summary",
    "gate_bilingual",
    "run_bilingual_gates",
    "run_text_gates",
    "trace_to_meta",
]
