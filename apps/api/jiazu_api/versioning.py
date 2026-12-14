"""《人间》版本号规则：xx.xx.xxx，初始 0.1.1。"""

from __future__ import annotations

MAJOR = 0
MINOR = 3
PATCH = 374


def version(major: int = MAJOR, minor: int = MINOR, patch: int = PATCH) -> str:
    """三段式：major/minor 0—99，patch 1—999；不补前导零。"""
    major, minor, patch = int(major), int(minor), int(patch)
    if not 0 <= major <= 99:
        raise ValueError("major must be between 0 and 99")
    if not 0 <= minor <= 99:
        raise ValueError("minor must be between 0 and 99")
    if not 1 <= patch <= 999:
        raise ValueError("patch must be between 1 and 999")
    return "{}.{}.{}".format(major, minor, patch)
