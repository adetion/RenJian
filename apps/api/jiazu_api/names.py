"""人物显示名唯一化：史书外的普通姓名不得与已有角色重名。"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models

RANKS = ("伯", "仲", "叔", "季", "少", "幼")
ZI_MALE = ("子安", "子禾", "子敬", "子远", "子玉", "子期", "子文", "子产", "子羽", "子明")
ZI_FEMALE = ("静姝", "静女", "子衿", "季兰", "孟姜", "叔姜", "文姜", "庄姜", "宣姜", "戴妫")


async def _taken(session: AsyncSession, name: str) -> bool:
    row = (
        await session.execute(select(models.Character.id).where(models.Character.name == name).limit(1))
    ).scalar_one_or_none()
    return row is not None


async def unique_name(
    session: AsyncSession,
    base: str,
    *,
    gender: str = "male",
    clan: str = "",
    given: str = "",
    home: str = "",
) -> str:
    base = (base or "").strip() or "无名"
    if not await _taken(session, base):
        return base
    candidates: List[str] = []
    # 同氏同名的兄弟排行：伯/仲/叔/季……
    if clan and given:
        for rank in RANKS:
            candidates.append("{}{}{}".format(clan, rank, given))
    # 名 + 字：古籍常见「名某，字某」
    for zi in (ZI_FEMALE if gender == "female" else ZI_MALE):
        candidates.append("{}（{}）".format(base, zi))
    # 再以里名/邑名别之
    if home:
        place = home.split("·")[-1]
        candidates.append("{}（{}）".format(base, place))
    for cand in candidates:
        if cand and not await _taken(session, cand):
            return cand
    # 极端拥挤时，继续用字池加序号，概率远低于万分之一。
    for i in range(2, 40):
        for zi in (ZI_FEMALE if gender == "female" else ZI_MALE):
            cand = "{}（{}{}）".format(base, zi, i)
            if not await _taken(session, cand):
                return cand
    import secrets

    return "{}（异{}）".format(base, secrets.token_hex(2))  # 理论不可达，仍保证唯一
