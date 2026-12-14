"""家族接力托管：户主死亡/长期离线后，由托管人按遗嘱与家规继续维持门户。

托管人是 NPC（或指定的真实玩家角色）；系统不冒充玩家做决定，只执行
「保户、护幼、守住家产」等最低限度事务，并把每次动作写入家族事件。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, names as names_mod
from .repositories import new_id

GS_YEAR = 31_556_952


def _policy(household: models.Household) -> Dict[str, Any]:
    return dict(household.trust_policy or {})


def _alive(c: Optional[models.Character]) -> bool:
    return c is not None and c.life_state in ("alive", "dying")


async def _household(session: AsyncSession, char: models.Character) -> Optional[models.Household]:
    return await session.get(models.Household, char.household_id) if char.household_id else None


async def candidates(session: AsyncSession, household: models.Household) -> List[models.Character]:
    if household is None:
        return []
    rows = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.household_id == household.id)
                .where(models.Character.life_state.in_(["alive", "dying"]))
                .order_by(models.Character.age_gy.desc())
            )
        )
        .scalars()
        .all()
    )
    return rows


async def set_steward(session: AsyncSession, char: models.Character, steward_id: Optional[str], policy: Optional[Dict[str, Any]] = None) -> models.Household:
    if float(char.age_gy or 0.0) < 18.0:
        raise ValueError("TOO_YOUNG")
    household = await _household(session, char)
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    if char.is_npc and household.head_character_id and household.head_character_id != char.id:
        raise ValueError("NOT_HEAD")
    if steward_id:
        st = await session.get(models.Character, steward_id)
        if st is None or st.household_id != household.id or not _alive(st):
            raise ValueError("BAD_STEWARD")
    household.steward_character_id = steward_id
    if policy is not None:
        household.trust_policy = dict(policy)
    await session.flush()
    return household


async def _create_steward(session: AsyncSession, household: models.Household, char: models.Character) -> models.Character:
    """没有可托付的家人时，由族中老仆/族老代管；明确标为 NPC。"""
    from .family import _new_npc_identity
    from .repositories import new_id as _new

    zong = await session.get(models.Zong, household.zong_id)
    fam = await session.get(models.Family, household.family_id)
    ident = await _new_npc_identity(
        session,
        surname=(zong.surname if zong else "族"),
        clan_name=(zong.clan_name if zong else ""),
        given="老",
        gender="male",
        birth_gy=max(0, int((char.birth_gy or 0)) - 40),
        home_town=(zong.home_town if zong else "宗周"),
        father_name="族老",
    )
    st = models.Character(
        id=_new("ch"),
        identity_id=ident.id,
        soul_id=None,
        player_id=None,
        incarnation_index=1,
        name=await names_mod.unique_name(
            session, ident.full_name, gender="male",
            clan=ident.clan_name or ident.surname, given=ident.given_name, home=ident.home_town,
        ),
        gender="male",
        birth_gy=max(0, int((char.birth_gy or 0)) - 40),
        birth_game_seconds=max(0, int((char.birth_game_seconds or 0)) - 40 * GS_YEAR),
        life_state="alive",
        age_gy=40.0,
        location_id=household.location_id,
        zong_id=household.zong_id,
        family_id=household.family_id,
        household_id=household.id,
        is_first_life=False,
        is_npc=True,
    )
    session.add(st)
    await session.flush()
    return st


async def ensure_successor(session: AsyncSession, char: models.Character, game_seconds: int) -> Optional[models.Character]:
    household = await _household(session, char)
    if household is None:
        return None
    current = await session.get(models.Character, household.head_character_id) if household.head_character_id else None
    if _alive(current):
        return current
    steward = await session.get(models.Character, household.steward_character_id) if household.steward_character_id else None
    if _alive(steward):
        household.head_character_id = steward.id
    else:
        # 优先配偶、成年子女，再退到族中老仆
        candidates_list = await candidates(session, household)
        spouse = await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
        adults = [c for c in candidates_list if c.id != char.id and float(c.age_gy or 0) >= 16]
        chosen = spouse if _alive(spouse) and spouse.household_id == household.id else (adults[0] if adults else None)
        if chosen is None:
            chosen = await _create_steward(session, household, char)
        household.head_character_id = chosen.id
        household.steward_character_id = chosen.id
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=household.head_character_id,
            type="family.steward",
            payload={"householdId": household.id, "stewardId": household.head_character_id, "reason": "succession"},
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return await session.get(models.Character, household.head_character_id)


async def advance(session: AsyncSession, char: models.Character, game_seconds: int) -> None:
    household = await _household(session, char)
    if household is None:
        return
    await ensure_successor(session, char, game_seconds)
    steward_id = household.steward_character_id
    if not steward_id:
        return
    year = int(game_seconds // GS_YEAR)
    last_year = int((household.steward_last_gs or 0) // GS_YEAR)
    if year <= last_year:
        return
    # 每年最低限度：守住门户，不替玩家做人生决定
    policy = _policy(household)
    income = float(policy.get("annualStipendBei", 2.0) or 0.0)
    if income:
        household.wealth_bei = round(float(household.wealth_bei or 0.0) + income, 2)
    household.steward_last_gs = int(game_seconds)
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=steward_id,
            type="family.steward_year",
            payload={"householdId": household.id, "incomeBei": income, "year": year},
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()


async def view(session: AsyncSession, char: models.Character, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    household = await _household(session, char)
    if household is None:
        return {"householdId": None, "steward": None, "policy": {}, "candidates": []}
    steward = await session.get(models.Character, household.steward_character_id) if household.steward_character_id else None
    cands = await candidates(session, household)
    return {
        "householdId": household.id,
        "headCharacterId": household.head_character_id,
        "steward": (
            {"characterId": steward.id, "name": steward.name, "isNpc": bool(steward.is_npc)} if steward else None
        ),
        "policy": _policy(household),
        "candidates": [
            {"characterId": c.id, "name": c.name, "ageGy": round(float(c.age_gy or 0), 1), "isNpc": bool(c.is_npc)}
            for c in cands
        ],
        "note": "The steward keeps the household alive; it never impersonates a real player."
        if en else "托管人只守住门户，不冒充真实玩家做决定。",
    }
