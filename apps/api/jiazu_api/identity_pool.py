"""P0 身份池审计：普查 person_record 与已认领真实身份，不读取隐私。"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models

def _era(gy: int) -> str:
    # 时代档位统一收敛到 stages.era_tag_for_year，与 kernel/identity 分桶一致
    from . import stages as stages_mod
    return stages_mod.era_tag_for_year(int(gy))


async def stats(session: AsyncSession) -> Dict[str, Any]:
    rows = list(
        (
            await session.execute(
                select(models.PersonRecord.person_id, models.PersonRecord.birth_year)
                .where(models.PersonRecord.birth_year.is_not(None))
            )
        ).all()
    )
    claimed = set(
        str(x)
        for x in (
            await session.execute(
                select(models.Identity.source_ref).where(models.Identity.source_kind == "person_record")
            )
        ).scalars().all()
        if x
    )
    by_era: Dict[str, Dict[str, int]] = {}
    for pid, birth in rows:
        era = _era(int(birth or 0))
        slot = by_era.setdefault(era, {"total": 0, "used": 0, "unused": 0})
        slot["total"] += 1
        if str(pid) in claimed:
            slot["used"] += 1
        else:
            slot["unused"] += 1
    total = len(rows)
    used = sum(1 for pid, _ in rows if str(pid) in claimed)
    return {
        "total": total,
        "used": used,
        "unused": max(0, total - used),
        "byEra": by_era,
        "rule": "历史出生只从未用池抽取；池空时回落到普通身份。",
        "ruleEn": "Historical births draw only from the unused pool; when empty, fall back to ordinary identities.",
    }
