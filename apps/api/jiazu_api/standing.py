"""门楣：由宗族等第/官阶/礼制称号/功业/家产推导的**定性**描述。

不是分数、不排名、不比较；只用于叙事、婚配门第与 NPC 待你之法。
"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models


async def standing_of(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    attrs = dict(char.attributes or {})
    soc = dict(attrs.get("society") or {})
    office = str(soc.get("office") or "")
    merit = int(soc.get("merit") or 0)
    titles = [str(t) for t in (attrs.get("titles") or [])]
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    zong_rank = str(getattr(zong, "zong_rank", "") or "")
    honors = len(
        (
            await session.execute(
                select(models.HonorRecord.id).where(models.HonorRecord.character_id == char.id)
            )
        )
        .scalars()
        .all()
    )
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    wealth = float(getattr(household, "wealth_bei", 0.0) or 0.0)

    reasons = []
    tier = "编户"
    if zong_rank in ("king", "state", "minister") or honors >= 5:
        tier = "世族"
        reasons.append("宗族/乡贤")
    elif office.startswith("daifu"):
        tier = "大夫"
        reasons.append("官至大夫")
    elif office or titles or zong_rank == "shi" or honors:
        tier = "士"
        reasons.append("有官/有礼/有记述")
    else:
        tier = "寒门" if wealth < 3 else "编户"
    return {
        "tier": tier,
        "reasons": reasons,
        "office": office,
        "merit": merit,
        "zongRank": zong_rank,
        "honors": honors,
        "titles": titles,
    }
