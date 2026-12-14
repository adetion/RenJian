"""待产空位（BirthOffer）：新玩家或续世玩家认领后成为某户的孩子。

认领是**独立生育路径**（接受即出生），不经 pregnancies；bear_child 仍是未认领时的 NPC 兜底。
claim() 不 commit，由调用方（/v1/incarnate 或 /v1/life/rebirth）负责提交。
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from . import causality, family as family_mod, models, names as names_mod, season as season_mod, timeline
from .repositories import CharacterRepo, new_id

GS_YEAR = 31_556_952
DEFAULT_TTL_DAYS = 7


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _payload(offer: models.BirthOffer, *, include_code: bool = False) -> Dict[str, Any]:
    meta = offer.meta or {}
    out = {
        "offerId": offer.id,
        "visibility": offer.visibility,
        "status": offer.status,
        "fatherName": meta.get("fatherName", ""),
        "motherName": meta.get("motherName", ""),
        "familyName": meta.get("familyName", ""),
        "surname": offer.surname,
        "clanName": offer.clan_name,
        "homeTown": offer.home_town,
        "expiresAt": _aware(offer.expires_at).isoformat() if offer.expires_at else None,
    }
    if include_code:
        out["inviteCode"] = offer.invite_code
        out["householdId"] = offer.household_id
    return out


async def _parents(session: AsyncSession, char: models.Character):
    identity = await session.get(models.Identity, char.identity_id)
    if identity is None:
        raise ValueError("NO_IDENTITY")
    if not char.spouse_character_id:
        raise ValueError("NO_SPOUSE")
    spouse = await session.get(models.Character, char.spouse_character_id)
    if spouse is None or spouse.life_state not in ("alive", "dying"):
        raise ValueError("NO_SPOUSE")
    spouse_identity = await session.get(models.Identity, spouse.identity_id)
    if spouse_identity is None:
        raise ValueError("NO_IDENTITY")
    if identity.gender == spouse_identity.gender:
        raise ValueError("SAME_GENDER")
    father_char, father_identity = (char, identity) if identity.gender == "male" else (spouse, spouse_identity)
    mother_char, mother_identity = (char, identity) if identity.gender == "female" else (spouse, spouse_identity)
    return father_char, father_identity, mother_char, mother_identity


async def create_offer(
    session: AsyncSession, char: models.Character, *, visibility: str = "open", ttl_days: int = DEFAULT_TTL_DAYS, gs: int = 0
) -> Dict[str, Any]:
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    if visibility not in ("directed", "open"):
        raise ValueError("BAD_VISIBILITY")
    father_char, father_identity, mother_char, _mother_identity = await _parents(session, char)
    if char.household_id is None or char.family_id is None or char.zong_id is None:
        raise ValueError("NO_HOUSEHOLD")
    if timeline.realm_key(char) != "shared":
        raise ValueError("PRIVATE_TIMELINE")
    household = await session.get(models.Household, char.household_id)
    family = await session.get(models.Family, char.family_id)
    zong = await session.get(models.Zong, char.zong_id)
    if household is None or family is None or zong is None:
        raise ValueError("NO_HOUSEHOLD")
    for row in (household, family, zong):
        if getattr(row, "status", "active") != "active":
            raise ValueError("HOUSEHOLD_INACTIVE")
    # 一户一活跃 offer（持户锁）
    await session.execute(
        select(models.Household.id).where(models.Household.id == household.id).with_for_update()
    )
    existing = (
        await session.execute(
            select(models.BirthOffer)
            .where(models.BirthOffer.household_id == household.id, models.BirthOffer.status == "open")
            .limit(1)
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ValueError("OFFER_EXISTS")
    code: Optional[str] = None
    if visibility == "directed":
        for _ in range(6):
            candidate = "bo_" + secrets.token_hex(6)
            hit = (
                await session.execute(select(models.BirthOffer.id).where(models.BirthOffer.invite_code == candidate))
            ).scalar_one_or_none()
            if hit is None:
                code = candidate
                break
        if code is None:
            raise ValueError("CODE_CONFLICT")
    offer = models.BirthOffer(
        id=new_id("bo"),
        invite_code=code,
        visibility=visibility,
        status="open",
        father_character_id=father_char.id,
        mother_character_id=mother_char.id,
        household_id=household.id,
        family_id=family.id,
        zong_id=zong.id,
        location_id=household.location_id or father_char.location_id,
        home_town=father_identity.home_town,
        surname=father_identity.surname,
        clan_name=father_identity.clan_name or father_identity.surname,
        expires_at=_now_utc() + timedelta(days=max(1, int(ttl_days or DEFAULT_TTL_DAYS))),
        meta={
            "fatherName": father_char.name,
            "motherName": mother_char.name,
            "familyName": family.name_zh,
        },
    )
    session.add(offer)
    await session.flush()
    try:
        session.add(
            models.Event(
                id=new_id("ev"),
                character_id=char.id,
                type="family.child_offer_created",
                payload={"offerId": offer.id, "visibility": visibility, "householdId": household.id},
                game_seconds=int(gs),
            )
        )
    except Exception:
        pass
    try:
        await causality.record_major(
            session, char, source_kind="family", source_id=offer.id, code="family.child_offer",
            domain="family", zh="你家挂出了一个待产的孩子。", en="Your household offers an unborn child.",
            severity=0.2, game_seconds=int(gs),
        )
    except Exception:
        pass
    return _payload(offer, include_code=True)


async def cancel_offer(session: AsyncSession, char: models.Character, offer_id: str, *, gs: int = 0) -> Dict[str, Any]:
    offer = await session.get(models.BirthOffer, offer_id)
    if offer is None or offer.status != "open":
        raise ValueError("NO_OFFER")
    if char.id not in (offer.father_character_id, offer.mother_character_id):
        raise ValueError("NOT_PARENT")
    offer.status = "cancelled"
    offer.updated_at = _now_utc()
    await session.flush()
    return _payload(offer, include_code=True)


async def list_mine(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    rows = list(
        (
            await session.execute(
                select(models.BirthOffer)
                .where(models.BirthOffer.household_id == char.household_id)
                .order_by(models.BirthOffer.created_at.desc())
                .limit(20)
            )
        )
        .scalars()
        .all()
    )
    return {"offers": [_payload(o, include_code=True) for o in rows]}


async def list_open(session: AsyncSession, limit: int = 20) -> Dict[str, Any]:
    now = _now_utc()
    rows = list(
        (
            await session.execute(
                select(models.BirthOffer)
                .where(models.BirthOffer.visibility == "open", models.BirthOffer.status == "open")
                .order_by(models.BirthOffer.created_at.desc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    out: List[Dict[str, Any]] = []
    for o in rows:
        exp = _aware(o.expires_at)
        if exp is not None and exp < now:
            continue
        out.append(_payload(o, include_code=False))
    return {"offers": out}


async def lookup_by_code(session: AsyncSession, code: str) -> Dict[str, Any]:
    offer = (
        await session.execute(select(models.BirthOffer).where(models.BirthOffer.invite_code == code))
    ).scalar_one_or_none()
    if offer is None or offer.status != "open":
        raise ValueError("NO_OFFER")
    return _payload(offer, include_code=False)


async def claim(
    session: AsyncSession,
    player: models.Player,
    *,
    code: Optional[str] = None,
    offer_id: Optional[str] = None,
    now: int,
    gender: Optional[str] = None,
) -> Dict[str, Any]:
    """认领待产空位，原子创建玩家孩子。调用方负责 commit。"""
    q = select(models.BirthOffer)
    if code:
        q = q.where(models.BirthOffer.invite_code == code)
    elif offer_id:
        q = q.where(models.BirthOffer.id == offer_id)
    else:
        raise ValueError("OFFER_REQUIRED")
    offer = (await session.execute(q)).scalar_one_or_none()
    if offer is None:
        raise ValueError("NO_OFFER")
    # 锁定户与 offer，串行化抢领
    await session.execute(
        select(models.Household.id).where(models.Household.id == offer.household_id).with_for_update()
    )
    offer = (
        await session.execute(select(models.BirthOffer).where(models.BirthOffer.id == offer.id).with_for_update())
    ).scalar_one()

    char_repo = CharacterRepo(session)
    if offer.status == "born":
        if offer.claimed_player_id == player.id and offer.claimed_character_id:
            existing_char = await session.get(models.Character, offer.claimed_character_id)
            existing_ident = await session.get(models.Identity, existing_char.identity_id) if existing_char else None
            return {
                "character": existing_char,
                "identity": existing_ident,
                "incarnation": int(existing_char.incarnation_index if existing_char else 1) or 1,
                "replayed": True,
            }
        raise ValueError("ALREADY_CLAIMED")
    if offer.status != "open":
        raise ValueError("NO_OFFER")
    if offer.expires_at is not None and _aware(offer.expires_at) < _now_utc():
        offer.status = "expired"
        await session.flush()
        raise ValueError("EXPIRED")

    father = await session.get(models.Character, offer.father_character_id)
    mother = await session.get(models.Character, offer.mother_character_id)
    if (
        father is None
        or mother is None
        or father.life_state not in ("alive", "dying")
        or mother.life_state not in ("alive", "dying")
        or father.spouse_character_id != mother.id
        or mother.spouse_character_id != father.id
    ):
        raise ValueError("PARENTS_GONE")
    if timeline.realm_key(father) != "shared" or timeline.realm_key(mother) != "shared":
        raise ValueError("PRIVATE_TIMELINE")
    household = await session.get(models.Household, offer.household_id)
    family = await session.get(models.Family, offer.family_id)
    zong = await session.get(models.Zong, offer.zong_id)
    if household is None or family is None or zong is None:
        raise ValueError("NO_HOUSEHOLD")
    father_identity = await session.get(models.Identity, father.identity_id)
    mother_identity = await session.get(models.Identity, mother.identity_id)
    if father_identity is None or mother_identity is None:
        raise ValueError("NO_IDENTITY")

    # 认领者资格：无存活角色（全新玩家 或 已死玩家续世）
    last = await char_repo.get_by_player(player.id)
    if last is not None and last.life_state in ("alive", "dying"):
        raise ValueError("HAS_LIVING_CHARACTER")
    if not player.soul_id:
        raise ValueError("NO_SOUL")
    soul = await session.get(models.Soul, player.soul_id)
    if soul is None:
        raise ValueError("NO_SOUL")
    incarnation = int(soul.incarnation_count or 0) + 1

    # 系统自动：性别 + 名（姓随父，按父身份子数取排行）
    seed = hashlib.sha256("{}:{}:{}".format(offer.id, player.id, incarnation).encode("utf-8")).hexdigest()
    idx = int(seed[:8], 16)
    chosen_gender = gender if gender in ("male", "female") else ("female" if idx % 2 else "male")
    pool = family_mod.FEMALE_GIVEN if chosen_gender == "female" else family_mod.MALE_GIVEN
    given = pool[idx % len(pool)]
    order = len(
        list(
            (
                await session.execute(
                    select(models.LineageEdge).where(
                        models.LineageEdge.parent_identity_id == father_identity.id
                    )
                )
            )
            .scalars()
            .all()
        )
    )
    given = family_mod.BIRTH_ORDER[min(order, len(family_mod.BIRTH_ORDER) - 1)] + given
    surname = offer.surname or father_identity.surname
    clan = offer.clan_name or father_identity.clan_name or surname
    home = offer.home_town or father_identity.home_town
    birth_gy = int(now // GS_YEAR)

    identity: Optional[models.Identity] = None
    for attempt in range(6):
        cand = given if attempt == 0 else given + "一二三四五"[attempt - 1]
        try:
            async with session.begin_nested():
                identity = await family_mod._new_npc_identity(
                    session,
                    surname=surname,
                    clan_name=clan,
                    given=cand,
                    gender=chosen_gender,
                    birth_gy=birth_gy,
                    home_town=home,
                    father_name=father_identity.full_name,
                )
                identity.source_ref = "birth_offer:" + offer.id
            given = cand
            break
        except IntegrityError:
            identity = None
    if identity is None:
        raise ValueError("IDENTITY_CONFLICT")

    display_name = await names_mod.unique_name(
        session, identity.full_name, gender=chosen_gender,
        clan=identity.clan_name or identity.surname, given=identity.given_name, home=identity.home_town,
    )
    soul.incarnation_count = incarnation
    char = await char_repo.create_character(
        player_id=player.id,
        soul_id=soul.id,
        identity=identity,
        incarnation_index=incarnation,
        game_seconds=int(now),
        location_id=household.location_id or father.location_id,
        display_name=display_name,
    )
    # 接受即出生：出生时刻 = 认领时刻；入父户
    char.birth_game_seconds = int(now)
    char.birth_gy = birth_gy
    char.age_gy = 0.0
    char.life_state = "alive"
    char.location_id = household.location_id or father.location_id
    char.household_id = household.id
    char.family_id = family.id
    char.zong_id = zong.id
    char.is_npc = False

    session.add(
        models.Claim(
            id=new_id("cl"),
            identity_id=identity.id,
            character_id=char.id,
            player_id=player.id,
            claim_kind="player",
            state="active",
            activated_at=_now_utc(),
            fencing=1,
        )
    )
    for role, parent_identity in (("father", father_identity), ("mother", mother_identity)):
        session.add(
            models.LineageEdge(
                id=new_id("ln"),
                parent_identity_id=parent_identity.id,
                child_identity_id=identity.id,
                role=role,
                certainty="certain",
            )
        )
    offer.status = "born"
    offer.claimed_player_id = player.id
    offer.claimed_character_id = char.id
    offer.gender = chosen_gender
    offer.given_name = identity.given_name
    offer.full_name = identity.full_name
    offer.birth_gy = birth_gy
    offer.birth_game_seconds = int(now)
    offer.updated_at = _now_utc()

    try:
        from . import inventory

        await inventory.grant_starter(session, char, identity.era_tag)
    except Exception:
        pass
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=father.id,
            type="family.player_child_born",
            payload={"childCharacterId": char.id, "childName": char.name, "gender": chosen_gender, "offerId": offer.id},
            game_seconds=int(now),
        )
    )
    try:
        await char_repo.add_memory(
            character_id=char.id,
            soul_id=soul.id,
            summary="你出生在{}，成为{}家之子。".format(home, clan),
            kind="this_life",
            game_seconds=int(now),
            clarity=1.0,
        )
    except Exception:
        pass
    try:
        await causality.record_major(
            session, char, source_kind="life", source_id=char.id, code="life.born", domain="inner",
            zh="你在{}出生，成为{}家之子。".format(home, clan),
            en="You were born into the {} family.".format(clan),
            severity=0.9, due_in_days=7, effects={"memory": "你出生了。"}, game_seconds=int(now),
        )
    except Exception:
        pass
    try:
        season_row = await season_mod.current(session, game_year=birth_gy)
        await season_mod.register_character(session, season=season_row, char=char, player=player, mode="season")
    except Exception:
        pass
    await session.flush()
    return {"character": char, "identity": identity, "incarnation": incarnation, "replayed": False}
