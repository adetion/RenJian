"""轻量本地化工具：英文名罗马化（pypinyin）。"""

from __future__ import annotations

from typing import Iterable

try:
    from pypinyin import lazy_pinyin

    def romanize(text: str) -> str:
        if not text:
            return ""
        parts = lazy_pinyin(str(text))
        return " ".join(part.capitalize() for part in parts if part)

except Exception:  # pragma: no cover - 缺包时退回原文
    def romanize(text: str) -> str:
        return str(text or "")


def name_en(text: str) -> str:
    return romanize(text)


def join_en(parts: Iterable[str]) -> str:
    return ", ".join(str(p) for p in parts if p)
