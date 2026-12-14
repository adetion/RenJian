"""修复历史数据中的 UTF-8 → Latin-1 二次编码乱码（只修明显乱码，不碰正常文本）。"""

from __future__ import annotations

import re

_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_MOJI = re.compile(r"[ÃÂåæçèéêëìíîïðñòóôõöøùúûüýþÿ]")

# UTF-8 bytes misread as Windows-1252: build the exact reverse map, including
# the five bytes Windows-1252 leaves undefined (they appear as C1 controls).
_CP1252_REV = {}
for _b in range(256):
    try:
        _c = bytes([_b]).decode("cp1252")
    except UnicodeDecodeError:
        _c = chr(_b)
    _CP1252_REV[_c] = _b
del _b, _c


def _encode_cp1252_like(s: str) -> bytes:
    out = bytearray()
    for ch in s:
        b = _CP1252_REV.get(ch)
        if b is None:
            try:
                out.extend(ch.encode("latin-1"))
                continue
            except UnicodeEncodeError:
                raise
        out.append(b)
    return bytes(out)


def repair_mojibake(value: str | None) -> str:
    s = str(value or "")
    if not s:
        return ""
    # 典型“UTF-8 字节被当 Latin-1”串：包含 å/æ/ç 等，且中文字符很少
    if not _MOJI.search(s):
        return s
    for enc in ("cp1252-like", "latin-1"):
        try:
            raw = _encode_cp1252_like(s) if enc == "cp1252-like" else s.encode(enc)
            fixed = raw.decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if fixed == s:
            continue
        if len(_CJK.findall(fixed)) > len(_CJK.findall(s)):
            return fixed
    return s
