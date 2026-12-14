"""按玩家出生时代，从人物库随机认领一位有史可考的真实人物。"""
from __future__ import annotations

import hashlib
import logging
from typing import Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id

logger = logging.getLogger(__name__)


def _era_tag(gy: int) -> str:
    # 时代档位统一收敛到 stages.era_tag_for_year，避免与 kernel/identity_pool 各执一词
    from . import stages as stages_mod
    return stages_mod.era_tag_for_year(int(gy))


def era_range(gy: int) -> Tuple[int, int]:
    from . import stages as stages_mod
    m = stages_mod.module_for(int(gy))
    return int(m.get("startYear", 0)), int(m.get("endYear", models.WORLD_END_GY))


def stage_range(gy: int) -> Tuple[int, int]:
    """当前阶段区间；没有考订阶段时退回整个朝代。"""
    from . import stages as stages_mod
    m = stages_mod.module_for(int(gy))
    bounds = stages_mod.STAGE_BOUNDS.get(m.get("moduleId")) or []
    active = next((x for x in bounds if x[1] <= int(gy) <= x[2]), None)
    if active:
        return int(active[1]), int(active[2])
    return era_range(gy)


async def claim_for_gy(
    session: AsyncSession,
    player_id: str,
    *,
    gy: int,
    gender: Optional[str] = None,
    dynasty_wide: bool = False,
) -> Optional[models.Identity]:
    """优先同阶段，阶段无人时退到同朝代；选朝代者直接按朝代区间。"""
    lo, hi = era_range(gy)
    if not dynasty_wide:
        slo, shi = stage_range(gy)
        identity = await claim_person(session, player_id, start_gy=slo, end_gy=shi, gender=gender)
        if identity is not None:
            return identity
    return await claim_person(session, player_id, start_gy=lo, end_gy=hi, gender=gender)


async def claim_person(
    session: AsyncSession,
    player_id: str,
    *,
    start_gy: int,
    end_gy: int,
    gender: Optional[str] = None,
) -> Optional[models.Identity]:
    """从 person_record 里随机取一个出生于该朝代区间、尚未被认领的人物。"""
    stmt = (
        select(models.PersonRecord)
        .where(models.PersonRecord.birth_year.is_not(None))
        .where(models.PersonRecord.birth_year >= int(start_gy))
        .where(models.PersonRecord.birth_year <= int(end_gy))
        .where(models.PersonRecord.name.not_in(select(models.Character.name)))
        .where(
            ~models.PersonRecord.person_id.in_(
                select(models.Identity.source_ref).where(models.Identity.source_kind == "person_record")
            )
        )
    )
    if gender in ("male", "female"):
        stmt = stmt.where(models.PersonRecord.gender == gender)
    dialect = session.bind.dialect.name if session.bind is not None else ""
    order = func.rand() if dialect in ("mysql", "mariadb") else func.random()
    row = (await session.execute(stmt.order_by(order).limit(1))).scalar_one_or_none()
    if row is None:
        return None
    name = str(row.name or "").strip()
    if not name:
        return None
    birth = int(row.birth_year)
    home = (str(row.native_place or "").strip() or "本乡")[:64]
    person_id = str(row.person_id)
    identity_id = "hi_" + hashlib.sha1(person_id.encode("utf-8")).hexdigest()[:24]
    quad = hashlib.sha256("{}|{}|{}|{}".format(name, home, birth, person_id).encode("utf-8")).hexdigest()
    surname = name[0]
    given = name[1:] or name
    identity = models.Identity(
        id=identity_id,
        tier="crowned",
        surname=surname[:32],
        clan_name="",
        given_name=given[:64],
        full_name=name[:64],
        gender=row.gender if row.gender in ("male", "female") else (gender or "male"),
        birth_gy=birth,
        home_town=home,
        father_name="",
        quad_hash=quad,
        era_tag=_era_tag(birth),
        state="active",
        pending_birth=False,
        source_kind="person_record",
        source_ref=person_id,
    )
    claim = models.Claim(
        id=new_id("cl"),
        identity_id=identity.id,
        player_id=player_id,
        claim_kind="player",
        state="active",
        fencing=1,
        activated_at=models.utcnow(),
    )
    try:
        await session.flush()
        async with session.begin_nested():
            session.add(identity)
            await session.flush()
            session.add(claim)
            await session.flush()
    except Exception:
        logger.warning("claim_historical_person failed", exc_info=True)
        return None
    return identity


async def random_historical_identity(
    session: AsyncSession,
    player_id: str,
    *,
    start_gy: int,
    end_gy: int,
    gender: Optional[str] = None,
) -> Optional[models.Identity]:
    """先走人物库；没有合适人物时返回 None，由调用方回落到普通身份。"""
    return await claim_person(session, player_id, start_gy=start_gy, end_gy=end_gy, gender=gender)
