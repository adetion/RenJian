"""P1 家族最小实现：宗 → 族 → 家 → 人 + 谱系边 + 父母 NPC。

规则（04 章简化版，P1 再补昭穆/五服/大宗小宗算法）：
- 降生/转世时，按「姓 + 氏 + 籍贯」确保一个「宗」，其下「族」，再其下「家（户）」；
- 户内生成父/母两名 NPC 角色（tier=presumed，无 claim），建立父/母 → 我 的谱系边；
- 角色写入 zong_id / family_id / household_id，家谱册据此渲染。
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, names as names_mod
from .repositories import new_id

try:  # kernel 提供四元组哈希；缺失时本地兜底
    from jiazu_kernel.identity import quad_hash as _kernel_quad_hash  # type: ignore
except Exception:  # pragma: no cover
    _kernel_quad_hash = None

MALE_GIVEN = ["伯", "仲", "叔", "季", "禾", "敬", "封", "申", "由", "突", "忽", "寿"]
FEMALE_GIVEN = ["姒", "妊", "姜", "媛", "姝", "女", "媵", "妫"]
MOTHER_SURNAMES = ["姜", "姒", "妫", "嬴", "芈", "祁", "任"]


def _h(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def _quad(name: str, home_town: str, birth_gy: int, father_name: str) -> str:
    if _kernel_quad_hash is not None:
        try:
            return str(_kernel_quad_hash(name, home_town, birth_gy, father_name))
        except Exception:
            pass
    return _h(name, home_town, str(birth_gy), father_name)


async def _get_or_create_zong(session: AsyncSession, identity: models.Identity) -> models.Zong:
    code = "zc_" + _h(identity.home_town, identity.surname, identity.clan_name or "")[:12]
    zong = (
        await session.execute(select(models.Zong).where(models.Zong.code == code))
    ).scalar_one_or_none()
    if zong is not None:
        return zong
    zong = models.Zong(
        id=new_id("zg"),
        code=code,
        surname=identity.surname,
        clan_name=identity.clan_name or "",
        name_zh="{}宗".format((identity.clan_name or identity.surname) + "氏"),
        zong_rank="shi",
        home_town=identity.home_town,
        era_tag="pre_qin",
    )
    try:
        async with session.begin_nested():
            session.add(zong)
            await session.flush()
        return zong
    except IntegrityError:
        found = (
            await session.execute(select(models.Zong).where(models.Zong.code == code))
        ).scalar_one_or_none()
        if found is not None:
            return found
        raise


async def _get_or_create_family(
    session: AsyncSession, zong: models.Zong, identity: models.Identity
) -> models.Family:
    name = "{}支".format(identity.clan_name or identity.surname)
    family = (
        await session.execute(
            select(models.Family).where(
                models.Family.zong_id == zong.id, models.Family.name_zh == name
            )
        )
    ).scalar_one_or_none()
    if family is not None:
        return family
    family = models.Family(
        id=new_id("fm"),
        zong_id=zong.id,
        name_zh=name,
        branch_rank="xiaozong",
    )
    try:
        async with session.begin_nested():
            session.add(family)
            await session.flush()
        return family
    except IntegrityError:
        found = (
            await session.execute(
                select(models.Family).where(
                    models.Family.zong_id == zong.id, models.Family.name_zh == name
                )
            )
        ).scalar_one_or_none()
        if found is not None:
            return found
        raise


async def _get_or_create_household(
    session: AsyncSession, family: models.Family, zong: models.Zong, location_id: str
) -> models.Household:
    household = (
        await session.execute(
            select(models.Household)
            .where(
                models.Household.family_id == family.id,
                models.Household.location_id == location_id,
            )
            .order_by(models.Household.created_at)
            .limit(1)
        )
    ).scalar_one_or_none()
    if household is not None:
        return household
    household = models.Household(
        id=new_id("hh"),
        family_id=family.id,
        zong_id=zong.id,
        location_id=location_id,
        register_kind="civil",
        wealth_bei=12.0,
    )
    session.add(household)
    await session.flush()
    return household


async def _make_parent(
    session: AsyncSession,
    *,
    identity: models.Identity,
    role: str,
    birth_gy: int,
) -> models.Character:
    seed = _h(identity.id, role, str(birth_gy))
    idx = int(seed[:8], 16)
    if role == "father":
        given = MALE_GIVEN[idx % len(MALE_GIVEN)]
        surname, clan = identity.surname, identity.clan_name or identity.surname
        full = "{}{}".format(clan or surname, given)
        gender = "male"
    else:
        surname = MOTHER_SURNAMES[idx % len(MOTHER_SURNAMES)]
        given = FEMALE_GIVEN[idx % len(FEMALE_GIVEN)]
        clan = identity.clan_name or identity.surname
        full = "{}{}".format(surname, given)
        gender = "female"
    # 祖名带唯一后缀，保证四元组不会撞（P1 会改为真实谱系推导）
    grand = "祖{}".format(seed[8:12])
    parent_identity = models.Identity(
        id=new_id("id"),
        tier="presumed",
        surname=surname,
        clan_name=clan,
        given_name=given,
        full_name=full,
        gender=gender,
        birth_gy=birth_gy,
        home_town=identity.home_town,
        father_name=grand,
        quad_hash=_quad(full, identity.home_town, birth_gy, grand),
        era_tag="pre_qin",
        state="active",
        source_kind="presumed",
    )
    session.add(parent_identity)
    await session.flush()
    display = await names_mod.unique_name(
        session, full, gender=gender,
        clan=clan, given=given, home=identity.home_town,
    )
    parent = models.Character(
        id=new_id("ch"),
        identity_id=parent_identity.id,
        soul_id=None,
        player_id=None,
        incarnation_index=1,
        name=display,
        gender=gender,
        birth_gy=birth_gy,
        birth_game_seconds=int(birth_gy) * 31_556_952,
        life_state="alive",
        age_gy=0.0,
        location_id=identity.home_town,
        is_first_life=False,
        is_npc=True,
    )
    session.add(parent)
    await session.flush()
    return parent


async def ensure_lineage(
    session: AsyncSession, identity: models.Identity, char: models.Character,
    *, fresh_household: bool = False,
) -> Dict[str, Optional[str]]:
    """确保降生者有所属 宗/族/家，且至少有父/母两条谱系边。幂等。

    fresh_household=True 用于转世：绝不复用上一世的 household，
    避免重生者与前世父母/配偶/子女同户，也避免旧年龄混进新一户。
    """
    zong = await _get_or_create_zong(session, identity)
    family = await _get_or_create_family(session, zong, identity)
    if fresh_household:
        household = models.Household(
            id=new_id("hh"),
            family_id=family.id,
            zong_id=zong.id,
            location_id=char.location_id or "li_feng",
            register_kind="civil",
            wealth_bei=12.0,
        )
        session.add(household)
        await session.flush()
    else:
        household = await _get_or_create_household(session, family, zong, char.location_id or "li_feng")

    char.zong_id = char.zong_id or zong.id
    char.family_id = char.family_id or family.id
    char.household_id = char.household_id or household.id

    existing = list(
        (
            await session.execute(
                select(models.LineageEdge).where(models.LineageEdge.child_identity_id == identity.id)
            )
        )
        .scalars()
        .all()
    )
    if not existing:
        # 父母年龄以「本次降生的世界年」为基准，而非历史身份的生年；
        # 否则世界钟推进后再降生，会出现「0 岁婴儿有 90 岁父母」的错位。
        base_gy = int(char.birth_gy if char.birth_gy is not None else identity.birth_gy)
        father = await _make_parent(
            session,
            identity=identity,
            role="father",
            birth_gy=base_gy - (22 + int(_h(identity.id, "fa")[:2], 16) % 8),
        )
        mother = await _make_parent(
            session,
            identity=identity,
            role="mother",
            birth_gy=base_gy - (19 + int(_h(identity.id, "mo")[:2], 16) % 6),
        )
        for parent in (father, mother):
            parent.zong_id = zong.id
            parent.family_id = family.id
            parent.household_id = household.id
            parent.location_id = char.location_id or parent.location_id
        for role, parent in (("father", father), ("mother", mother)):
            session.add(
                models.LineageEdge(
                    id=new_id("ln"),
                    parent_identity_id=parent.identity_id,
                    child_identity_id=identity.id,
                    role=role,
                    certainty="certain",
                )
            )
        if household.head_character_id is None:
            household.head_character_id = father.id
        if zong.ancestor_identity_id is None:
            zong.ancestor_identity_id = father.identity_id
    await session.flush()
    # 新户父母年龄必须按「本次出生时间」对齐，避免 0 岁父母/未来出生。
    await refresh_household_ages(session, household.id, char.birth_game_seconds or 0, char.id, emit_events=False)
    await session.flush()
    return {"zongId": char.zong_id, "familyId": char.family_id, "householdId": char.household_id}


async def household_members(session: AsyncSession, char: models.Character) -> List[models.Character]:
    if not char.household_id:
        return [char]
    rows = (
        await session.execute(
            select(models.Character)
            .where(models.Character.household_id == char.household_id)
            .order_by(models.Character.birth_game_seconds)
        )
    ).scalars()
    return list(rows)


# ---------------------------------------------------------------------------
# P1.1 联姻与生育（NPC 配偶 / 子女）
# ---------------------------------------------------------------------------

# 年龄门槛（docs/01：庶人男 16–22、女 14–19 初婚；此处取全族可玩的保守线）
MARRIAGE_MIN_AGE = 15.0
CHILD_MIN_AGE = 16.0
ADOPT_MIN_AGE = 20.0
SPLIT_MIN_AGE = 18.0
MEETING_MIN_AGE = 16.0


GS_YEAR = 31_556_952


def _age_of(char: models.Character) -> float:
    return float(getattr(char, "age_gy", 0.0) or 0.0)


def household_now_gs(char: Optional[models.Character], fallback_gs: int = 0) -> int:
    """玩家一世的「家庭时钟」：出生时刻 + 当前年龄。

    世界钟可能与玩家加速年龄不同步；亲属年龄必须以玩家的这一世为锚，
    否则会出现「玩家 3 岁，父母 10 岁」这类错误。
    """
    if char is None or bool(getattr(char, "is_npc", False)):
        return int(fallback_gs)
    try:
        if char.birth_game_seconds is not None:
            return int(char.birth_game_seconds) + int(max(0.0, _age_of(char)) * GS_YEAR)
    except Exception:
        pass
    return int(fallback_gs)


def _require_age(char: models.Character, minimum: float, code: str) -> None:
    if _age_of(char) < minimum:
        raise ValueError(code)


MATE_SURNAMES = ["姜", "姒", "妫", "嬴", "芈", "祁", "任", "曹"]
BIRTH_ORDER = ["伯", "仲", "叔", "季", "五", "六", "七", "八"]


async def _new_npc_identity(
    session: AsyncSession,
    *,
    surname: str,
    clan_name: str,
    given: str,
    gender: str,
    birth_gy: int,
    home_town: str,
    father_name: str,
) -> models.Identity:
    if not clan_name:
        clan_name = surname  # 先秦必记氏（DDL 约束）；无氏者以姓代
    full = "{}{}".format(clan_name or surname, given)
    identity = models.Identity(
        id=new_id("id"),
        tier="presumed",
        surname=surname,
        clan_name=clan_name,
        given_name=given,
        full_name=full,
        gender=gender,
        birth_gy=birth_gy,
        home_town=home_town,
        father_name=father_name,
        quad_hash=_quad(full, home_town, birth_gy, father_name),
        era_tag="pre_qin",
        state="active",
        source_kind="presumed",
    )
    session.add(identity)
    await session.flush()
    return identity


async def _make_npc_child(
    session: AsyncSession,
    *,
    identity: models.Identity,
    parent: models.Character,
    parent_identity: models.Identity,
    household: models.Household,
    family: models.Family,
    zong: models.Zong,
    game_seconds: int,
    order: int,
) -> models.Character:
    seed = _h(identity.id, parent.id, str(game_seconds), str(order))
    idx = int(seed[:8], 16)
    gender = "female" if idx % 2 else "male"
    given = (FEMALE_GIVEN if gender == "female" else MALE_GIVEN)[idx % len(
        FEMALE_GIVEN if gender == "female" else MALE_GIVEN
    )]
    given = BIRTH_ORDER[min(order, len(BIRTH_ORDER) - 1)] + given
    surname = parent_identity.surname
    clan = parent_identity.clan_name or ""
    birth_gy = int(game_seconds // 31_556_952)
    child_identity = await _new_npc_identity(
        session,
        surname=surname,
        clan_name=clan,
        given=given,
        gender=gender,
        birth_gy=birth_gy,
        home_town=parent_identity.home_town,
        father_name=parent_identity.full_name,
    )
    child = models.Character(
        id=new_id("ch"),
        identity_id=child_identity.id,
        soul_id=None,
        player_id=None,
        incarnation_index=1,
        name=await names_mod.unique_name(
            session, child_identity.full_name, gender=gender,
            clan=child_identity.clan_name or child_identity.surname,
            given=child_identity.given_name, home=child_identity.home_town,
        ),
        gender=gender,
        birth_gy=birth_gy,
        birth_game_seconds=int(game_seconds),
        life_state="alive",
        age_gy=0.0,
        location_id=parent.location_id,
        zong_id=zong.id,
        family_id=family.id,
        household_id=household.id,
        is_first_life=False,
        is_npc=True,
    )
    session.add(child)
    await session.flush()
    return child


async def marry(session: AsyncSession, char: models.Character, game_seconds: int) -> Dict[str, object]:
    """托媒成婚：为角色配一名 NPC 配偶（同户），写双向 relation=spouse。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, MARRIAGE_MIN_AGE, "TOO_YOUNG")
    if char.spouse_character_id:
        raise ValueError("ALREADY_MARRIED")
    identity = await session.get(models.Identity, char.identity_id)
    if identity is None:
        raise ValueError("NO_IDENTITY")
    if not char.household_id:
        await ensure_lineage(session, identity, char)
    household = await session.get(models.Household, char.household_id)
    family = await session.get(models.Family, char.family_id) if char.family_id else None
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    if household is None or family is None or zong is None:
        raise ValueError("NO_HOUSEHOLD")

    seed = _h(identity.id, "marry")
    idx = int(seed[:8], 16)
    spouse_gender = "female" if identity.gender == "male" else "male"
    # 同姓不婚（04 章硬禁）：配偶必须异姓
    other_surnames = [sn for sn in MATE_SURNAMES if sn != identity.surname]
    if spouse_gender == "female":
        spouse_surname = other_surnames[idx % len(other_surnames)]
        spouse_clan = ""
        given = FEMALE_GIVEN[idx % len(FEMALE_GIVEN)]
    else:
        spouse_surname = other_surnames[idx % len(other_surnames)]
        spouse_clan = ""
        given = MALE_GIVEN[idx % len(MALE_GIVEN)]
    # 配偶生年以「此身出生年」为基准；穿越/史实回望中身份生年可能早于角色起始年。
    birth_gy = max(0, int(char.birth_gy or identity.birth_gy or 0) + (idx % 5) - 2)
    spouse_identity = await _new_npc_identity(
        session,
        surname=spouse_surname,
        clan_name=spouse_clan,
        given=given,
        gender=spouse_gender,
        birth_gy=birth_gy,
        home_town=identity.home_town,
        father_name="祖{}".format(seed[8:12]),
    )
    spouse = models.Character(
        id=new_id("ch"),
        identity_id=spouse_identity.id,
        soul_id=None,
        player_id=None,
        incarnation_index=1,
        name=await names_mod.unique_name(session, spouse_identity.full_name, gender=spouse_identity.gender, clan=spouse_identity.clan_name or spouse_identity.surname, given=spouse_identity.given_name, home=spouse_identity.home_town),
        gender=spouse_gender,
        birth_gy=birth_gy,
        birth_game_seconds=int(birth_gy) * 31_556_952,
        life_state="alive",
        age_gy=max(15.0, min(40.0, _age_of(char) + ((idx % 5) - 2))),
        location_id=char.location_id,
        zong_id=zong.id,
        family_id=family.id,
        household_id=household.id,
        is_first_life=False,
        is_npc=True,
    )
    session.add(spouse)
    await session.flush()

    char.spouse_character_id = spouse.id
    spouse.spouse_character_id = char.id
    for a, b in ((char.id, spouse.id), (spouse.id, char.id)):
        session.add(
            models.Relation(
                id=new_id("rl"),
                from_character_id=a,
                to_character_id=b,
                stage="spouse",
                strength=0.6,
                trust=0.6,
                obligation=0.5,
                last_contact_gs=int(game_seconds),
                history=["结为夫妇"],
            )
        )
    fest = None
    try:
        from . import festival_effects, society as society_mod

        fest = festival_effects.current(int(game_seconds))
        if fest and fest.get("marriage"):
            await society_mod.add_reputation(session, char, clan=2, honor=1)
            # 秋社成婚：在现有婚礼基础上加一层族中认可，并让夫妻信任更稳
            rel_rows = list(
                (
                    await session.execute(
                        select(models.Relation).where(
                            models.Relation.from_character_id.in_([char.id, spouse.id]),
                            models.Relation.to_character_id.in_([char.id, spouse.id]),
                        )
                    )
                )
                .scalars()
                .all()
            )
            for rr in rel_rows:
                rr.trust = round(min(1.0, float(rr.trust or 0.0) + 0.1), 3)
                rr.strength = round(min(1.0, float(rr.strength or 0.0) + 0.05), 3)
            session.add(
                models.Event(
                    id=new_id("ev"),
                    character_id=char.id,
                    type="family.festival_wedding",
                    payload={"festival": fest.get("label"), "spouseName": spouse.name},
                    game_seconds=int(game_seconds),
                )
            )
    except Exception:
        fest = None
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.married",
            payload={"spouseCharacterId": spouse.id, "spouseName": spouse.name, "festival": (fest or {}).get("label")},
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {
        "spouse": {"characterId": spouse.id, "name": spouse.name, "gender": spouse.gender, "ageGy": 0.0},
        "message": ("媒妁之言，父母之命。你们在{}的族中见证下结为夫妇。".format(fest.get("label")) if fest and fest.get("marriage") else "媒妁之言，父母之命。你们结为夫妇。"),
        "festival": fest,
    }


async def bear_child(
    session: AsyncSession, char: models.Character, game_seconds: int
) -> Dict[str, object]:
    """生育：需要配偶；孩子在同户出生，写父/母两条谱系边。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, CHILD_MIN_AGE, "TOO_YOUNG")
    if not char.spouse_character_id:
        raise ValueError("NO_SPOUSE")
    identity = await session.get(models.Identity, char.identity_id)
    spouse = await session.get(models.Character, char.spouse_character_id)
    if identity is None or spouse is None or spouse.life_state != "alive":
        raise ValueError("NO_SPOUSE")
    _require_age(spouse, CHILD_MIN_AGE, "SPOUSE_TOO_YOUNG")
    spouse_identity = await session.get(models.Identity, spouse.identity_id)

    household = await session.get(models.Household, char.household_id) if char.household_id else None
    family = await session.get(models.Family, char.family_id) if char.family_id else None
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    if household is None or family is None or zong is None:
        raise ValueError("NO_HOUSEHOLD")

    existing = (
        await session.execute(
            select(models.LineageEdge).where(models.LineageEdge.parent_identity_id == identity.id)
        )
    ).scalars().all()
    order = len(list(existing))

    father_char, father_identity = (char, identity) if identity.gender == "male" else (spouse, spouse_identity)
    mother_char, mother_identity = (char, identity) if identity.gender == "female" else (spouse, spouse_identity)
    assert father_identity is not None and mother_identity is not None
    birth_gs = household_now_gs(char, int(game_seconds))

    child = await _make_npc_child(
        session,
        identity=identity,
        parent=father_char,
        parent_identity=father_identity,
        household=household,
        family=family,
        zong=zong,
        game_seconds=birth_gs,
        order=order,
    )
    for role, parent_identity in (("father", father_identity), ("mother", mother_identity)):
        session.add(
            models.LineageEdge(
                id=new_id("ln"),
                parent_identity_id=parent_identity.id,
                child_identity_id=child.identity_id,
                role=role,
                certainty="certain",
            )
        )
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.child_born",
            payload={"childCharacterId": child.id, "childName": child.name, "gender": child.gender},
            game_seconds=birth_gs,
        )
    )
    await session.flush()
    return {
        "child": {
            "characterId": child.id,
            "name": child.name,
            "gender": child.gender,
            "ageGy": 0.0,
        },
        "message": "屋里多了一个孩子。你听见他/她的哭声，忽然觉得自己老了。",
    }


async def refresh_household_ages(
    session: AsyncSession,
    household_id: Optional[str],
    game_seconds: int,
    narrator_character_id: Optional[str] = None,
    *,
    emit_events: bool = True,
) -> int:
    """岁月如流/推演后，把同户所有在世成员的年龄按世界历刷新。返回更新人数。"""
    if not household_id:
        return 0
    rows = (
        await session.execute(
            select(models.Character).where(
                models.Character.household_id == household_id,
                models.Character.life_state == "alive",
            )
        )
    ).scalars()
    household = await session.get(models.Household, household_id) if household_id else None
    narrator_id = narrator_character_id or (household.head_character_id if household is not None else None)
    now_gs = int(game_seconds)
    if narrator_character_id:
        narrator = await session.get(models.Character, narrator_character_id)
        now_gs = household_now_gs(narrator, now_gs)
    n = 0
    for c in rows:
        # 玩家/独立角色的年龄由 life_anchor 负责；绝不能因为世界钟重置、
        # 穿越或赛季切换，用 birth_game_seconds 倒算出 0 岁。
        if not c.is_npc:
            continue
        birth_s = int(c.birth_game_seconds or int(c.birth_gy or 0) * 31_556_952)
        old_age = float(c.age_gy or 0.0)
        new_age = round(max(0.0, (now_gs - birth_s) / GS_YEAR), 2)
        c.age_gy = new_age
        flags = list(c.status_flags or [])
        if c.is_npc and old_age < 16.0 <= new_age and "grown_16" not in flags:
            flags.append("grown_16")
            c.status_flags = flags
            if not emit_events:
                continue
            session.add(
                models.Event(
                    id=new_id("ev"),
                    character_id=narrator_id or c.id,
                    type="family.child_grown",
                    payload={"childId": c.id, "childName": c.name, "ageGy": new_age},
                    game_seconds=now_gs,
                )
            )
        n += 1
    return n


async def reconcile_lineage_ages(session: AsyncSession, char: models.Character) -> int:
    """修复历史数据里「父母比子女还年轻」的谱系年龄。

    只调整 NPC 父母的推算生年，不改玩家/史实身份；随后按家庭时钟重算同户年龄。
    返回调整的父/母数量。
    """
    adjusted = 0
    seen = set()
    queue = [char]
    while queue:
        child = queue.pop(0)
        if child.identity_id in seen:
            continue
        seen.add(child.identity_id)
        edges = list((await session.execute(
            select(models.LineageEdge).where(models.LineageEdge.child_identity_id == child.identity_id)
        )).scalars().all())
        for edge in edges:
            parent_identity = await session.get(models.Identity, edge.parent_identity_id)
            if parent_identity is None:
                continue
            parent = (await session.execute(
                select(models.Character).where(models.Character.identity_id == parent_identity.id)
            )).scalars().first()
            if parent is None:
                continue
            child_birth = int(child.birth_gy or 0)
            if int(parent_identity.birth_gy or 0) > child_birth - 16:
                if parent.is_npc:
                    seed = int(_h(parent_identity.id, child.id)[:8], 16)
                    new_birth = child_birth - (20 + seed % 8)
                    parent_identity.birth_gy = new_birth
                    parent.birth_gy = new_birth
                    parent.birth_game_seconds = new_birth * GS_YEAR
                    adjusted += 1
            queue.append(parent)
    if adjusted:
        # 递归修正后，按当前玩家这一世的家庭时钟重新折算年龄
        await refresh_household_ages(session, char.household_id, household_now_gs(char, char.birth_game_seconds or 0), char.id)
    return adjusted


async def _ensure_spouse(session: AsyncSession, char: models.Character, game_seconds: int) -> models.Character:
    if char.spouse_character_id:
        spouse = await session.get(models.Character, char.spouse_character_id)
        if spouse is not None:
            return spouse
    await marry(session, char, game_seconds)
    spouse = await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
    if spouse is None:
        raise ValueError("SPOUSE_FAILED")
    return spouse


async def rebirth_into_lineage(
    session: AsyncSession,
    *,
    last: models.Character,
    soul: models.Soul,
    player: models.Player,
    incarnation: int,
    game_seconds: int,
    gender: Optional[str] = None,
) -> Optional[Dict[str, object]]:
    """缘法轮回：若有在世子女，则投生为自己的孙辈（家族延续）。

    返回 None 表示没有可用后代，调用方回退到「随机领取历史身份」。
    """
    edges = list(
        (
            await session.execute(
                select(models.LineageEdge).where(models.LineageEdge.parent_identity_id == last.identity_id)
            )
        )
        .scalars()
        .all()
    )
    if not edges:
        return None
    child_ids = [e.child_identity_id for e in edges]
    candidates = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.identity_id.in_(child_ids))
                .where(models.Character.life_state == "alive")
                # 只在 NPC 子女上继续香火；玩家孩子独立自主，绝不被系统强制婚配/接续。
                .where(models.Character.is_npc.is_(True))
                .order_by(models.Character.birth_game_seconds)
            )
        )
        .scalars()
        .all()
    )
    # 只有已到婚龄的 NPC 子女才能作为「下一代父母」；未成年子女不能被迫婚配。
    adult = []
    for c in candidates:
        birth_s = int(c.birth_game_seconds or int(c.birth_gy or 0) * GS_YEAR)
        if (int(game_seconds) - birth_s) / GS_YEAR >= 15.0:
            adult.append(c)
    if not adult:
        return None
    target = adult[0]
    if not target.is_npc:  # pragma: no cover - 查询已过滤，防御性兜底
        return None
    # NPC 子女可能因跳过多年而 age_gy 尚未刷新；以家庭时钟校正到至少婚龄，
    # 否则后面的 marry() 会按旧 age_gy 判 TOO_YOUNG，玩家会被迫随机转世。
    try:
        _birth_s = int(target.birth_game_seconds or int(target.birth_gy or 0) * GS_YEAR)
        _age_years = max(0.0, (int(game_seconds) - _birth_s) / GS_YEAR)
        if target.age_gy is None or float(target.age_gy) < _age_years:
            target.age_gy = _age_years
    except Exception:
        pass
    target_identity = await session.get(models.Identity, target.identity_id)
    if target_identity is None:
        return None
    spouse = await _ensure_spouse(session, target, game_seconds)
    spouse_identity = await session.get(models.Identity, spouse.identity_id)
    if spouse_identity is None:
        return None
    father_char, father_identity = (target, target_identity) if target_identity.gender == "male" else (spouse, spouse_identity)
    mother_char, mother_identity = (target, target_identity) if target_identity.gender == "female" else (spouse, spouse_identity)

    household = await session.get(models.Household, target.household_id) if target.household_id else None
    family = await session.get(models.Family, target.family_id) if target.family_id else None
    zong = await session.get(models.Zong, target.zong_id) if target.zong_id else None
    if household is None or family is None or zong is None:
        return None

    seed = _h(last.id, target.id, str(incarnation))
    idx = int(seed[:8], 16)
    gender = gender if gender in ("male", "female") else ("female" if idx % 2 else "male")
    given_pool = MALE_GIVEN if gender == "male" else FEMALE_GIVEN
    given = given_pool[idx % len(given_pool)]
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
    given = BIRTH_ORDER[min(order, len(BIRTH_ORDER) - 1)] + given
    birth_gy = int(game_seconds // 31_556_952)
    full = "{}{}".format(father_identity.clan_name or father_identity.surname, given)
    new_identity = models.Identity(
        id=new_id("id"),
        tier="presumed",
        surname=father_identity.surname,
        clan_name=father_identity.clan_name or father_identity.surname,
        given_name=given,
        full_name=full,
        gender=gender,
        birth_gy=birth_gy,
        home_town=father_identity.home_town,
        father_name=father_identity.full_name,
        quad_hash=_quad(full, father_identity.home_town, birth_gy, father_identity.full_name),
        era_tag="pre_qin",
        state="active",
        pending_birth=False,
        source_kind="presumed",
    )
    session.add(new_identity)
    await session.flush()

    child = models.Character(
        id=new_id("ch"),
        identity_id=new_identity.id,
        soul_id=soul.id,
        player_id=player.id,
        incarnation_index=incarnation,
        name=await names_mod.unique_name(
            session, full, gender=gender,
            clan=father_identity.clan_name or father_identity.surname,
            given=given, home=father_identity.home_town,
        ),
        gender=gender,
        birth_gy=birth_gy,
        birth_game_seconds=int(game_seconds),
        life_state="alive",
        age_gy=0.0,
        location_id=target.location_id,
        zong_id=zong.id,
        family_id=family.id,
        household_id=household.id,
        is_first_life=False,
        is_npc=False,
    )
    session.add(child)
    await session.flush()
    session.add(
        models.Claim(
            id=new_id("cl"),
            identity_id=new_identity.id,
            character_id=child.id,
            player_id=player.id,
            claim_kind="player",
            state="active",
            activated_at=models.utcnow(),
            fencing=1,
        )
    )
    for role, parent_identity in (("father", father_identity), ("mother", mother_identity)):
        session.add(
            models.LineageEdge(
                id=new_id("ln"),
                parent_identity_id=parent_identity.id,
                child_identity_id=new_identity.id,
                role=role,
                certainty="certain",
            )
        )
    await session.flush()
    return {
        "character": child,
        "identity": new_identity,
        "mode": "lineage",
        "parents": {"father": father_char.name, "mother": mother_char.name},
        "householdId": household.id,
        "descendantOf": last.name,
    }


# ---------------------------------------------------------------------------
# P1.2 家族共治：族产、分家、族会、五服/昭穆婚禁
# ---------------------------------------------------------------------------


async def estate_summary(session: AsyncSession, char: models.Character) -> Dict[str, object]:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    family = await session.get(models.Family, char.family_id) if char.family_id else None
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    members = await household_members(session, char)
    return {
        "zong": {"id": zong.id, "name": zong.name_zh} if zong else None,
        "family": {"id": family.id, "name": family.name_zh} if family else None,
        "household": {
            "id": household.id if household else None,
            "locationId": household.location_id if household else None,
            "headCharacterId": household.head_character_id if household else None,
            "wealthBei": round(float(household.wealth_bei or 0.0), 2) if household else 0.0,
            "landMu": round(float(household.land_mu or 0.0), 2) if household else 0.0,
            "grainDou": round(float(household.grain_dou or 0.0), 2) if household else 0.0,
            "debtBei": round(float(household.debt_bei or 0.0), 2) if household else 0.0,
            "creditScore": round(float(household.credit_score or 0.0), 2) if household else 0.0,
            "memberCount": len(members),
        },
        "members": [
            {
                "characterId": m.id,
                "name": m.name,
                "isNpc": bool(m.is_npc),
                "lifeState": m.life_state,
            }
            for m in members
        ],
    }


async def split_household(
    session: AsyncSession, char: models.Character, game_seconds: int
) -> Dict[str, object]:
    """分家：主角携配偶与子女另立一户，按比例分得家产。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, SPLIT_MIN_AGE, "TOO_YOUNG")
    if not char.household_id:
        raise ValueError("NO_HOUSEHOLD")
    old = await session.get(models.Household, char.household_id)
    family = await session.get(models.Family, char.family_id) if char.family_id else None
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    if old is None or family is None or zong is None:
        raise ValueError("NO_HOUSEHOLD")
    members = await household_members(session, char)
    moving = [char]
    if char.spouse_character_id:
        spouse = await session.get(models.Character, char.spouse_character_id)
        if spouse is not None and spouse.household_id == old.id:
            moving.append(spouse)
    child_edges = list(
        (
            await session.execute(
                select(models.LineageEdge).where(models.LineageEdge.parent_identity_id == char.identity_id)
            )
        )
        .scalars()
        .all()
    )
    child_ids = [e.child_identity_id for e in child_edges]
    if child_ids:
        children = list(
            (
                await session.execute(
                    select(models.Character)
                    .where(models.Character.identity_id.in_(child_ids))
                    .where(models.Character.household_id == old.id)
                )
            )
            .scalars()
            .all()
        )
        moving.extend(children)

    share = round(float(old.wealth_bei or 0.0) * 0.5, 2)
    old.wealth_bei = round(float(old.wealth_bei or 0.0) - share, 2)
    land_share = round(float(old.land_mu or 0.0) * 0.5, 2)
    grain_share = round(float(old.grain_dou or 0.0) * 0.5, 2)
    old.land_mu = round(float(old.land_mu or 0.0) - land_share, 2)
    old.grain_dou = round(float(old.grain_dou or 0.0) - grain_share, 2)
    new_household = models.Household(
        id=new_id("hh"),
        family_id=family.id,
        zong_id=zong.id,
        head_character_id=char.id,
        location_id=old.location_id,
        register_kind=old.register_kind or "civil",
        wealth_bei=share,
        land_mu=land_share,
        grain_dou=grain_share,
    )
    session.add(new_household)
    await session.flush()
    for m in moving:
        m.household_id = new_household.id
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.split",
            payload={
                "fromHouseholdId": old.id,
                "toHouseholdId": new_household.id,
                "shareBei": share,
                "members": [m.id for m in moving],
            },
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {
        "fromHouseholdId": old.id,
        "householdId": new_household.id,
        "shareBei": share,
        "members": [{"characterId": m.id, "name": m.name} for m in moving],
        "message": "树大分杈，人大分家。你携妻儿另立一户，分得家产 {:.2f} 贝。".format(share),
    }


async def meeting(
    session: AsyncSession, char: models.Character, topic: str, game_seconds: int
) -> Dict[str, object]:
    """族会（P1 最小）：记录一次族议并给出确定性结果文本；暂不改变世界状态。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, MEETING_MIN_AGE, "TOO_YOUNG")
    topic = (topic or "族产").strip()[:32]
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    wealth = float(household.wealth_bei or 0.0) if household else 0.0
    if "分家" in topic:
        verdict = "族老说：分家可以，但须留一份与父母养老。"
    elif "产" in topic:
        verdict = "族老说：家产 {} 贝，明账可查，不得私藏。".format(round(wealth, 2))
    elif "婚" in topic:
        verdict = "族老说：同姓不婚，五服之内更不许，切记。"
    else:
        verdict = "族老沉吟半晌，说：此事再议。"
    echo = await clan_echo(session, char)
    if echo > 0.1:
        verdict = "里中近日多有人替你家说话。" + verdict
    elif echo < -0.1:
        verdict = "里中近日对你家颇多闲话。" + verdict
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.meeting",
            payload={"topic": topic, "verdict": verdict},
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {"topic": topic, "verdict": verdict, "wealthBei": round(wealth, 2)}


async def are_close_kin(
    session: AsyncSession, identity_a: str, identity_b: str, max_up: int = 5
) -> bool:
    """五服简化：向上 max_up 代的共同祖先即视为近亲（禁婚）。"""
    if identity_a == identity_b:
        return True

    async def ancestors(identity_id: str) -> set:
        seen = set()
        frontier = [identity_id]
        for _ in range(max_up):
            if not frontier:
                break
            rows = list(
                (
                    await session.execute(
                        select(models.LineageEdge).where(
                            models.LineageEdge.child_identity_id.in_(frontier)
                        )
                    )
                )
                .scalars()
                .all()
            )
            frontier = [r.parent_identity_id for r in rows if r.parent_identity_id not in seen]
            seen.update(frontier)
        return seen

    return bool(await ancestors(identity_a) & await ancestors(identity_b))


async def clan_echo(session: AsyncSession, char: models.Character) -> float:
    try:
        rows = list(
            (
                await session.execute(
                    select(models.WorldRipple)
                    .where(models.WorldRipple.place_id == char.location_id)
                    .order_by(models.WorldRipple.created_at.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        return round(sum(float((r.effects or {}).get("clan", 0.0)) for r in rows), 3)
    except Exception:
        return 0.0


async def marriage_echo(session: AsyncSession, char: models.Character) -> float:
    """同地里中风声：藏水、兵事、丑闻会改变婚配市场的热度。"""
    try:
        rows = list(
            (
                await session.execute(
                    select(models.WorldRipple)
                    .where(models.WorldRipple.place_id == char.location_id)
                    .order_by(models.WorldRipple.created_at.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        return round(sum(float((r.effects or {}).get("marriage", 0.0)) for r in rows), 3)
    except Exception:
        return 0.0


async def list_marriage_candidates(
    session: AsyncSession, char: models.Character, game_seconds: int, count: int = 3
) -> List[Dict[str, object]]:
    """生成 3 名婚配候选（NPC，未入任何户；异姓、年龄相近）。"""
    _require_age(char, MARRIAGE_MIN_AGE, "TOO_YOUNG")
    echo = await marriage_echo(session, char)
    if echo > 0.1:
        count = min(5, count + 1)
    elif echo < -0.1:
        count = max(1, count - 1)
    identity = await session.get(models.Identity, char.identity_id)
    if identity is None:
        raise ValueError("NO_IDENTITY")
    attrs = dict(char.attributes or {})
    pool = list(attrs.get("marriageCandidatePool") or [])
    existing = []
    if pool:
        ids = [str(x.get("candidateId")) for x in pool if isinstance(x, dict)]
        rows = list((await session.execute(select(models.Character).where(models.Character.id.in_(ids)))).scalars().all()) if ids else []
        by_id = {c.id: c for c in rows}
        for item in pool:
            c = by_id.get(str(item.get("candidateId")))
            if c is None or c.life_state not in ("alive", "dying") or c.spouse_character_id:
                continue
            age = float(c.age_gy or 15.0)
            existing.append({
                "candidateId": c.id, "name": c.name, "gender": c.gender,
                "surname": (c.identity.surname if getattr(c, "identity", None) else ""),
                "ageGy": round(max(15.0, min(40.0, age)), 1), "hint": str(item.get("hint") or ""),
            })
    if existing:
        return existing
    nonce = str(attrs.get("marriageCandidateSeed") or "") or new_id("cm")
    attrs["marriageCandidateSeed"] = nonce
    base = int(_h(identity.id, "cand")[:8], 16)
    out: List[Dict[str, object]] = []
    for i in range(max(1, min(count, 5))):
        idx = base + i
        gender = "female" if identity.gender == "male" else "male"
        other_surnames = [sn for sn in MATE_SURNAMES if sn != identity.surname]
        surname = other_surnames[idx % len(other_surnames)]
        given = (FEMALE_GIVEN if gender == "female" else MALE_GIVEN)[idx % 8]
        age = max(15.0, min(30.0, 16.0 + (idx % 10)))
        birth_gy = max(0, int(int(game_seconds) // 31_556_952) - int(age))
        seed = _h(identity.id, str(i), "cand", nonce)
        cand_identity = await _new_npc_identity(
            session,
            surname=surname,
            clan_name="",
            given=given,
            gender=gender,
            birth_gy=birth_gy,
            home_town=identity.home_town,
            father_name="祖{}".format(seed[8:12]),
        )
        cand = models.Character(
            id=new_id("ch"),
            identity_id=cand_identity.id,
            soul_id=None,
            player_id=None,
            incarnation_index=1,
            name=await names_mod.unique_name(session, cand_identity.full_name, gender=cand_identity.gender, clan=cand_identity.clan_name or cand_identity.surname, given=cand_identity.given_name, home=cand_identity.home_town),
            gender=gender,
            birth_gy=birth_gy,
            birth_game_seconds=int(birth_gy) * 31_556_952,
            life_state="alive",
            age_gy=0.0,
            location_id=char.location_id,
            zong_id=None,
            family_id=None,
            household_id=None,
            is_first_life=False,
            is_npc=True,
        )
        session.add(cand)
        await session.flush()
        cand.age_gy = round(age, 1)
        hint = ["里中口碑清白", "家中薄有田产", "父为乡吏", "善织", "能读简册"][(idx // 7) % 5]
        out.append(
            {
                "candidateId": cand.id,
                "name": cand.name,
                "gender": gender,
                "surname": surname,
                "ageGy": round(age, 1),
                "hint": hint,
            }
        )
        pool.append({"candidateId": cand.id, "hint": hint})
    attrs["marriageCandidatePool"] = pool
    char.attributes = attrs

    # 盟族优先：若有族盟，追加 1 名盟族候选（P2.5 盟约影响婚配）
    if len(out) < 5:
        alliances = [a for a in await list_alliances(session, char) if a.get("withZongId")]
        if alliances:
            al = alliances[0]
            other_zong = await session.get(models.Zong, str(al["withZongId"]))
            if other_zong is not None and other_zong.surname != identity.surname:
                idx = base + 97
                gender = "female" if identity.gender == "male" else "male"
                given = (FEMALE_GIVEN if gender == "female" else MALE_GIVEN)[idx % 8]
                # 配偶生年以「此身出生年」为基准；穿越/史实回望中身份生年可能早于角色起始年。
                birth_gy = max(0, int(char.birth_gy or identity.birth_gy or 0) + (idx % 5) - 2)
                seed = _h(identity.id, "allied", str(al.get("allianceId")))
                cand_identity = await _new_npc_identity(
                    session,
                    surname=other_zong.surname,
                    clan_name="",
                    given=given,
                    gender=gender,
                    birth_gy=birth_gy,
                    home_town=identity.home_town,
                    father_name="祖{}".format(seed[8:12]),
                )
                cand = models.Character(
                    id=new_id("ch"),
                    identity_id=cand_identity.id,
                    soul_id=None,
                    player_id=None,
                    incarnation_index=1,
                    name=await names_mod.unique_name(session, cand_identity.full_name, gender=cand_identity.gender, clan=cand_identity.clan_name or cand_identity.surname, given=cand_identity.given_name, home=cand_identity.home_town),
                    gender=gender,
                    birth_gy=birth_gy,
                    birth_game_seconds=int(birth_gy) * 31_556_952,
                    life_state="alive",
                    age_gy=0.0,
                    location_id=char.location_id,
                    is_first_life=False,
                    is_npc=True,
                )
                session.add(cand)
                await session.flush()
                age = max(0.0, (int(game_seconds) - int(birth_gy) * 31_556_952) / 31_556_952)
                cand.age_gy = max(15.0, min(40.0, age))
                out.append(
                    {
                        "candidateId": cand.id,
                        "name": cand.name,
                        "gender": gender,
                        "surname": other_zong.surname,
                        "ageGy": round(age, 1),
                        "hint": "盟族之{}，两家素有往来".format("女" if gender == "female" else "子"),
                        "allied": True,
                        "alliedZongName": other_zong.name_zh,
                    }
                )
    return out


async def marry_candidate(
    session: AsyncSession, char: models.Character, candidate_id: str, game_seconds: int
) -> Dict[str, object]:
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, MARRIAGE_MIN_AGE, "TOO_YOUNG")
    if char.spouse_character_id:
        raise ValueError("ALREADY_MARRIED")
    identity = await session.get(models.Identity, char.identity_id)
    cand = await session.get(models.Character, candidate_id)
    if identity is None or cand is None or cand.life_state != "alive":
        raise ValueError("NO_CANDIDATE")
    if cand.spouse_character_id:
        raise ValueError("CANDIDATE_MARRIED")
    cand_identity = await session.get(models.Identity, cand.identity_id)
    if cand_identity is None:
        raise ValueError("NO_CANDIDATE")
    _require_age(cand, MARRIAGE_MIN_AGE, "CANDIDATE_TOO_YOUNG")
    if cand_identity.gender == identity.gender:
        raise ValueError("SAME_GENDER")
    if cand_identity.surname == identity.surname:
        raise ValueError("SAME_SURNAME")
    if await are_close_kin(session, identity.id, cand_identity.id):
        raise ValueError("CLOSE_KIN")

    household = await session.get(models.Household, char.household_id) if char.household_id else None
    family = await session.get(models.Family, char.family_id) if char.family_id else None
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    if household is None or family is None or zong is None:
        raise ValueError("NO_HOUSEHOLD")

    cand.household_id = household.id
    cand.family_id = family.id
    cand.zong_id = zong.id
    cand.location_id = char.location_id
    char.spouse_character_id = cand.id
    cand.spouse_character_id = char.id
    for a, b in ((char.id, cand.id), (cand.id, char.id)):
        session.add(
            models.Relation(
                id=new_id("rl"),
                from_character_id=a,
                to_character_id=b,
                stage="spouse",
                strength=0.6,
                trust=0.6,
                obligation=0.5,
                last_contact_gs=int(game_seconds),
                history=["媒妁成婚"],
            )
        )
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.married",
            payload={"spouseCharacterId": cand.id, "spouseName": cand.name, "by": "candidate"},
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {
        "spouse": {"characterId": cand.id, "name": cand.name, "gender": cand.gender},
        "message": "两家换了庚帖，择日成礼。你们结为夫妇。",
    }


async def simulate_generation(
    session: AsyncSession, household_id: Optional[str], game_seconds: int
) -> Dict[str, int]:
    """岁月如流时对同户 NPC 做最小人口模拟：成年者自动议婚，新婚者生育。

    返回 {"married": n, "born": n}。玩家角色不自动婚育（由玩家自己决定）。
    这是「家族传三代」在时间跳帧下的最低成本实现（逐步迭代为完整人口模型）。
    """
    if not household_id:
        return {"married": 0, "born": 0}
    snapshot = [
        m
        for m in (
            await session.execute(
                select(models.Character).where(
                    models.Character.household_id == household_id,
                    models.Character.life_state == "alive",
                )
            )
        ).scalars()
    ]
    married = 0
    born = 0
    for m in snapshot:
        if not m.is_npc:
            continue
        age = float(m.age_gy or 0.0)
        if age < 16.0:
            continue
        if not m.spouse_character_id:
            try:
                await marry(session, m, game_seconds)
                married += 1
            except ValueError:
                continue
        if born >= 6:
            continue
        if m.spouse_character_id and 16.0 <= age <= 48.0:
            child_edges = list(
                (
                    await session.execute(
                        select(models.LineageEdge).where(
                            models.LineageEdge.parent_identity_id == m.identity_id
                        )
                    )
                )
                .scalars()
                .all()
            )
            if len(child_edges) == 0:
                try:
                    await bear_child(session, m, game_seconds)
                    born += 1
                except ValueError:
                    pass
    await session.flush()
    return {"married": married, "born": born}


# ---------------------------------------------------------------------------
# P2 预备：玩家间提亲（同一世界，两个真实玩家）
# ---------------------------------------------------------------------------


async def propose_marriage(
    session: AsyncSession, char: models.Character, target_id: str, game_seconds: int
) -> Dict[str, object]:
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, MARRIAGE_MIN_AGE, "MY_TOO_YOUNG")
    if char.spouse_character_id:
        raise ValueError("ALREADY_MARRIED")
    if target_id == char.id:
        raise ValueError("SELF")
    target = await session.get(models.Character, target_id)
    if target is None or target.life_state != "alive":
        raise ValueError("NO_TARGET")
    if target.is_npc:
        raise ValueError("NPC_TARGET")
    try:
        from . import timeline as timeline_mod

        if target.location_id != char.location_id or not timeline_mod.same_realm(char, target):
            raise ValueError("TARGET_REMOTE")
    except ValueError:
        raise
    except Exception:
        pass
    _require_age(target, MARRIAGE_MIN_AGE, "TARGET_TOO_YOUNG")
    if target.spouse_character_id:
        raise ValueError("TARGET_MARRIED")
    my_identity = await session.get(models.Identity, char.identity_id)
    target_identity = await session.get(models.Identity, target.identity_id)
    if my_identity is None or target_identity is None:
        raise ValueError("NO_IDENTITY")
    if my_identity.gender == target_identity.gender:
        raise ValueError("SAME_GENDER")
    if my_identity.surname == target_identity.surname:
        raise ValueError("SAME_SURNAME")
    if await are_close_kin(session, my_identity.id, target_identity.id):
        raise ValueError("CLOSE_KIN")

    existing = (
        await session.execute(
            select(models.Relation).where(
                models.Relation.from_character_id == char.id,
                models.Relation.to_character_id == target.id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None and existing.stage == "proposed":
        raise ValueError("PENDING")
    if existing is not None:
        existing.stage = "proposed"
        existing.last_contact_gs = int(game_seconds)
        proposal = existing
    else:
        proposal = models.Relation(
            id=new_id("rl"),
            from_character_id=char.id,
            to_character_id=target.id,
            stage="proposed",
            strength=0.2,
            trust=0.3,
            last_contact_gs=int(game_seconds),
            history=["提亲"],
        )
        session.add(proposal)
    await session.flush()
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.proposed",
            payload={
                "targetCharacterId": target.id,
                "targetName": target.name,
                "proposalId": proposal.id,
            },
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {
        "proposalId": proposal.id,
        "target": {"characterId": target.id, "name": target.name},
        "message": "你托媒向{}家提亲。".format(target.name),
    }


async def incoming_proposals(session: AsyncSession, char: models.Character) -> List[Dict[str, object]]:
    rows = list(
        (
            await session.execute(
                select(models.Relation).where(
                    models.Relation.to_character_id == char.id,
                    models.Relation.stage == "proposed",
                )
            )
        )
        .scalars()
        .all()
    )
    out: List[Dict[str, object]] = []
    for r in rows:
        proposer = await session.get(models.Character, r.from_character_id)
        if proposer is None:
            continue
        out.append(
            {
                "proposalId": r.id,
                "fromCharacterId": proposer.id,
                "fromName": proposer.name,
                "gameSeconds": r.last_contact_gs,
            }
        )
    return out


async def respond_proposal(
    session: AsyncSession,
    char: models.Character,
    proposal_id: str,
    accept: bool,
    game_seconds: int,
) -> Dict[str, object]:
    rel = await session.get(models.Relation, proposal_id)
    if rel is None or rel.to_character_id != char.id or rel.stage != "proposed":
        raise ValueError("NO_PROPOSAL")
    _require_age(char, MARRIAGE_MIN_AGE, "TOO_YOUNG")
    proposer = await session.get(models.Character, rel.from_character_id)
    if proposer is None or proposer.life_state != "alive":
        raise ValueError("NO_PROPOSAL")
    if char.spouse_character_id or proposer.spouse_character_id:
        raise ValueError("ALREADY_MARRIED")
    if not accept:
        rel.stage = "declined"
        session.add(
            models.Event(
                id=new_id("ev"),
                character_id=char.id,
                type="family.proposal_declined",
                payload={"proposalId": rel.id, "fromName": proposer.name},
                game_seconds=int(game_seconds),
            )
        )
        await session.flush()
        return {"accepted": False, "message": "你回了这门亲事。", "proposalId": rel.id}

    my_identity = await session.get(models.Identity, char.identity_id)
    other_identity = await session.get(models.Identity, proposer.identity_id)
    if my_identity is None or other_identity is None:
        raise ValueError("NO_IDENTITY")
    groom, bride = (proposer, char) if other_identity.gender == "male" else (char, proposer)
    household = await session.get(models.Household, groom.household_id) if groom.household_id else None
    family = await session.get(models.Family, groom.family_id) if groom.family_id else None
    zong = await session.get(models.Zong, groom.zong_id) if groom.zong_id else None
    if household is None or family is None or zong is None:
        raise ValueError("NO_HOUSEHOLD")
    # 妇从夫居
    bride.household_id = household.id
    bride.family_id = family.id
    bride.zong_id = zong.id
    groom.spouse_character_id = bride.id
    bride.spouse_character_id = groom.id
    for a, b in ((groom.id, bride.id), (bride.id, groom.id)):
        existing = (
            await session.execute(
                select(models.Relation).where(
                    models.Relation.from_character_id == a, models.Relation.to_character_id == b
                )
            )
        ).scalar_one_or_none()
        if existing is None:
            session.add(
                models.Relation(
                    id=new_id("rl"),
                    from_character_id=a,
                    to_character_id=b,
                    stage="spouse",
                    strength=0.6,
                    trust=0.6,
                    obligation=0.5,
                    last_contact_gs=int(game_seconds),
                    history=["两家结亲"],
                )
            )
        else:
            existing.stage = "spouse"
            existing.strength = 0.6
            existing.trust = 0.6
            existing.obligation = 0.5
            existing.last_contact_gs = int(game_seconds)
    rel.stage = "spouse"
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.player_married",
            payload={
                "proposalId": rel.id,
                "groomId": groom.id,
                "brideId": bride.id,
                "householdId": household.id,
            },
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {
        "accepted": True,
        "groom": {"characterId": groom.id, "name": groom.name},
        "bride": {"characterId": bride.id, "name": bride.name},
        "householdId": household.id,
        "message": "两家换了庚帖，择日成礼。从此同灶而食。",
    }


# ---------------------------------------------------------------------------
# P2.5 家族盟约
# ---------------------------------------------------------------------------


async def get_or_create_alliance(
    session: AsyncSession, char: models.Character, other: models.Character, game_seconds: int
) -> Optional[models.Alliance]:
    """两个不同宗的玩家结盟；已存在则幂等返回。同宗/无宗不成盟。"""
    if not char.zong_id or not other.zong_id or char.zong_id == other.zong_id:
        return None
    a, b = sorted([char.zong_id, other.zong_id])
    existing = (
        await session.execute(
            select(models.Alliance).where(
                models.Alliance.zong_id_a == a,
                models.Alliance.zong_id_b == b,
                models.Alliance.kind == "meng",
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        if existing.state != "active":
            terms = dict(existing.terms or {})
            cooldown_until = int(terms.get("cooldownUntil") or 0)
            if int(game_seconds) < cooldown_until:
                return None  # 解盟冷却中，不得复盟
            existing.state = "active"
            existing.ended_game_seconds = None
            terms.pop("cooldownUntil", None)
            existing.terms = terms
        return existing
    alliance = models.Alliance(
        id=new_id("al"),
        zong_id_a=a,
        zong_id_b=b,
        kind="meng",
        state="active",
        terms={"note": "同席击掌为誓", "createdBy": char.id, "supportBei": 2.0},
        formed_game_seconds=int(game_seconds),
        created_by_character_id=char.id,
    )
    session.add(alliance)
    await session.flush()
    # 盟约互助：两宗各户各得 2 贝（仅新盟一次）
    households = list(
        (
            await session.execute(
                select(models.Household).where(
                    models.Household.zong_id.in_([a, b]),
                    models.Household.status == "active",
                )
            )
        )
        .scalars()
        .all()
    )
    for h in households:
        h.wealth_bei = round(float(h.wealth_bei or 0.0) + 2.0, 2)
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.alliance_formed",
            payload={
                "allianceId": alliance.id,
                "a": a,
                "b": b,
                "with": other.name,
                "supportBei": 2.0,
                "households": len(households),
            },
            game_seconds=int(game_seconds),
        )
    )
    return alliance


async def list_alliances(session: AsyncSession, char: models.Character) -> List[Dict[str, object]]:
    if not char.zong_id:
        return []
    rows = list(
        (
            await session.execute(
                select(models.Alliance).where(
                    models.Alliance.state == "active",
                    (models.Alliance.zong_id_a == char.zong_id)
                    | (models.Alliance.zong_id_b == char.zong_id),
                )
            )
        )
        .scalars()
        .all()
    )
    out: List[Dict[str, object]] = []
    for al in rows:
        other_id = al.zong_id_b if al.zong_id_a == char.zong_id else al.zong_id_a
        other = await session.get(models.Zong, other_id)
        out.append(
            {
                "allianceId": al.id,
                "kind": al.kind,
                "state": al.state,
                "withZongId": other_id,
                "withZongName": other.name_zh if other else None,
                "formedGameSeconds": al.formed_game_seconds,
            }
        )
    return out


async def break_alliance(
    session: AsyncSession, char: models.Character, alliance_id: str, game_seconds: int
) -> Dict[str, object]:
    if not char.zong_id:
        raise ValueError("NO_ZONG")
    al = await session.get(models.Alliance, alliance_id)
    if al is None or char.zong_id not in (al.zong_id_a, al.zong_id_b):
        raise ValueError("NO_ALLIANCE")
    if al.state != "active":
        raise ValueError("ALREADY_BROKEN")
    al.state = "broken"
    al.ended_game_seconds = int(game_seconds)
    terms = dict(al.terms or {})
    support_bei = float(terms.get("supportBei") or 0.0)
    cooldown_until = int(game_seconds) + 30 * 86_400  # 30 游戏日冷却
    terms["cooldownUntil"] = cooldown_until
    al.terms = terms
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.alliance_broken",
            payload={
                "allianceId": al.id,
                "a": al.zong_id_a,
                "b": al.zong_id_b,
                "supportBei": support_bei,
                "cooldownUntilGameSeconds": cooldown_until,
            },
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {"allianceId": al.id, "state": al.state, "message": "盟约既解，两家各守其土。"}


async def gift_bei(
    session: AsyncSession,
    giver: models.Character,
    target_character_id: str,
    amount: float,
    game_seconds: int,
) -> Dict[str, object]:
    """族产往来（P2.10）：向盟族/同族玩家的户赠送贝。"""
    if giver.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(giver, 15.0, "TOO_YOUNG")
    if amount <= 0 or amount > 1000:
        raise ValueError("BAD_AMOUNT")
    if target_character_id == giver.id:
        raise ValueError("SELF")
    target = await session.get(models.Character, target_character_id)
    if target is None or target.life_state != "alive":
        raise ValueError("NO_TARGET")
    if target.location_id != giver.location_id:
        raise ValueError("TARGET_REMOTE")
    if not giver.household_id or not target.household_id:
        raise ValueError("NO_HOUSEHOLD")
    same_zong = bool(giver.zong_id) and giver.zong_id == target.zong_id
    allied = False
    if not same_zong and giver.zong_id and target.zong_id:
        a, b = sorted([giver.zong_id, target.zong_id])
        allied = (
            await session.execute(
                select(models.Alliance.id).where(
                    models.Alliance.zong_id_a == a,
                    models.Alliance.zong_id_b == b,
                    models.Alliance.state == "active",
                )
            )
        ).scalar_one_or_none() is not None
    if not same_zong and not allied:
        raise ValueError("NOT_ALLIED")

    src = await session.get(models.Household, giver.household_id)
    dst = await session.get(models.Household, target.household_id)
    if src is None or dst is None:
        raise ValueError("NO_HOUSEHOLD")
    if float(src.wealth_bei or 0.0) < amount:
        raise ValueError("NOT_ENOUGH")
    src.wealth_bei = round(float(src.wealth_bei or 0.0) - amount, 2)
    dst.wealth_bei = round(float(dst.wealth_bei or 0.0) + amount, 2)
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=giver.id,
            type="family.gift",
            payload={
                "toCharacterId": target.id,
                "toName": target.name,
                "amountBei": round(amount, 2),
                "relation": "same_zong" if same_zong else "alliance",
            },
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {
        "toCharacterId": target.id,
        "toName": target.name,
        "amountBei": round(amount, 2),
        "fromWealthBei": src.wealth_bei,
        "toWealthBei": dst.wealth_bei,
        "message": "你命人把 {} 贝送到{}户上。".format(round(amount, 2), target.name),
    }


async def zong_meeting(
    session: AsyncSession,
    char: models.Character,
    topic: str,
    game_seconds: int,
    decision: str = "none",
) -> Dict[str, object]:
    """跨玩家族会（P2.11）：同一宗内至少两名真实玩家共议。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, SPLIT_MIN_AGE, "TOO_YOUNG")
    if not char.zong_id:
        raise ValueError("NO_ZONG")
    members = list(
        (
            await session.execute(
                select(models.Character).where(
                    models.Character.zong_id == char.zong_id,
                    models.Character.life_state == "alive",
                    models.Character.is_npc.is_(False),
                    models.Character.player_id.isnot(None),
                )
            )
        )
        .scalars()
        .all()
    )
    if len(members) < 2:
        raise ValueError("NEED_TWO_PLAYERS")
    topic = (topic or "族产").strip()[:32]
    wealth = 0.0
    for m in members:
        h = await session.get(models.Household, m.household_id) if m.household_id else None
        if h is not None:
            wealth += float(h.wealth_bei or 0.0)
    if "兵" in topic:
        verdict = "族老说：兵凶战危，各家先备粮，再议从军。"
    elif "婚" in topic:
        verdict = "族老说：同姓不婚，五服之内更不许；盟族可先通媒。"
    elif "分" in topic:
        verdict = "族老说：分家可以，但须留一份与父母养老。"
    else:
        verdict = "族老说：两户共 {} 贝，明账可查，不得私藏。".format(round(wealth, 2))
    participants = [{"characterId": m.id, "name": m.name} for m in members]
    decision = (decision or "none").strip()
    if decision not in ("none", "split", "arrange"):
        raise ValueError("BAD_DECISION")
    applied = None
    if decision == "arrange":
        # 族会决议：为族中成年未婚子女安排一门盟族婚事
        child_edges = list(
            (
                await session.execute(
                    select(models.LineageEdge).where(
                        models.LineageEdge.parent_identity_id == char.identity_id
                    )
                )
            )
            .scalars()
            .all()
        )
        candidate_child = None
        if child_edges:
            kids = list(
                (
                    await session.execute(
                        select(models.Character).where(
                            models.Character.identity_id.in_([e.child_identity_id for e in child_edges]),
                            models.Character.life_state == "alive",
                            models.Character.spouse_character_id.is_(None),
                            models.Character.age_gy >= 16.0,
                        )
                    )
                )
                .scalars()
                .all()
            )
            candidate_child = kids[0] if kids else None
        if candidate_child is None:
            raise ValueError("NO_ADULT_CHILD")
        child_identity = await session.get(models.Identity, candidate_child.identity_id)
        if child_identity is None:
            raise ValueError("NO_ADULT_CHILD")
        other_zong = None
        for al in await list_alliances(session, char):
            if not al.get("withZongId"):
                continue
            z = await session.get(models.Zong, str(al["withZongId"]))
            if z is not None and z.surname != child_identity.surname:
                other_zong = z
                break
        if other_zong is None:
            raise ValueError("NO_ALLIANCE")
        seed = _h(char.id, candidate_child.id, "arrange")
        gender = "female" if child_identity.gender == "male" else "male"
        given = (FEMALE_GIVEN if gender == "female" else MALE_GIVEN)[int(seed[:4], 16) % 8]
        birth_gy = max(0, int(child_identity.birth_gy or 0) + 2)
        spouse_identity = await _new_npc_identity(
            session,
            surname=other_zong.surname,
            clan_name="",
            given=given,
            gender=gender,
            birth_gy=birth_gy,
            home_town=child_identity.home_town,
            father_name="祖{}".format(seed[8:12]),
        )
        spouse_char = models.Character(
            id=new_id("ch"),
            identity_id=spouse_identity.id,
            soul_id=None,
            player_id=None,
            incarnation_index=1,
            name=await names_mod.unique_name(session, spouse_identity.full_name, gender=spouse_identity.gender, clan=spouse_identity.clan_name or spouse_identity.surname, given=spouse_identity.given_name, home=spouse_identity.home_town),
            gender=gender,
            birth_gy=birth_gy,
            birth_game_seconds=int(birth_gy) * 31_556_952,
            life_state="alive",
            age_gy=max(15.0, min(40.0, _age_of(candidate_child) + ((int(seed[:2], 16) % 3) - 1))),
            location_id=candidate_child.location_id,
            is_first_life=False,
            is_npc=True,
        )
        session.add(spouse_char)
        await session.flush()
        married = await marry_candidate(session, candidate_child, spouse_char.id, game_seconds)
        applied = {
            "kind": "arranged_marriage",
            "childCharacterId": candidate_child.id,
            "childName": candidate_child.name,
            "spouseName": married["spouse"]["name"],
            "alliedZongName": other_zong.name_zh,
        }
        verdict = verdict + " 族会为{}定了{}家的亲事。".format(candidate_child.name, other_zong.name_zh)
    elif decision == "split":
        # 族会决议：分家（由发起玩家携配偶/子女另立一户）
        split = await split_household(session, char, game_seconds)
        applied = {"kind": "split", **split}
        verdict = verdict + " 族会准其分家。"

    for m in members:
        session.add(
            models.Event(
                id=new_id("ev"),
                character_id=m.id,
                type="family.zong_meeting",
                payload={
                    "topic": topic,
                    "verdict": verdict,
                    "participants": participants,
                    "decision": decision,
                    "applied": applied,
                },
                game_seconds=int(game_seconds),
            )
        )
    await session.flush()
    return {
        "zongId": char.zong_id,
        "topic": topic,
        "verdict": verdict,
        "participants": participants,
        "memberWealthBei": round(wealth, 2),
        "decision": decision,
        "applied": applied,
    }


async def adopt_child(
    session: AsyncSession, char: models.Character, game_seconds: int
) -> Dict[str, object]:
    """过继（P2.22）：无亲生子女者可过继一名同宗幼子/幼女入谱、入同户。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, ADOPT_MIN_AGE, "TOO_YOUNG")
    identity = await session.get(models.Identity, char.identity_id)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    family = await session.get(models.Family, char.family_id) if char.family_id else None
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    if identity is None or household is None or family is None or zong is None:
        raise ValueError("NO_HOUSEHOLD")

    existing = list(
        (
            await session.execute(
                select(models.LineageEdge).where(models.LineageEdge.parent_identity_id == identity.id)
            )
        )
        .scalars()
        .all()
    )
    if any(e.role in ("father", "mother") for e in existing):
        raise ValueError("HAS_CHILD")

    seed = _h(char.id, "adopt", str(game_seconds))
    idx = int(seed[:8], 16)
    age = 5 + idx % 6
    birth_gy = max(0, int(game_seconds // 31_556_952) - age)
    gender = "female" if idx % 2 else "male"
    given = (FEMALE_GIVEN if gender == "female" else MALE_GIVEN)[idx % 8]
    given = BIRTH_ORDER[min(idx % 8, len(BIRTH_ORDER) - 1)] + given
    child_identity = await _new_npc_identity(
        session,
        surname=identity.surname,
        clan_name=identity.clan_name,
        given=given,
        gender=gender,
        birth_gy=birth_gy,
        home_town=identity.home_town,
        father_name=identity.full_name,
    )
    child = models.Character(
        id=new_id("ch"),
        identity_id=child_identity.id,
        soul_id=None,
        player_id=None,
        incarnation_index=1,
        name=await names_mod.unique_name(session, child_identity.full_name, gender=child_identity.gender, clan=child_identity.clan_name or child_identity.surname, given=child_identity.given_name, home=child_identity.home_town),
        gender=gender,
        birth_gy=birth_gy,
        birth_game_seconds=int(birth_gy) * 31_556_952,
        life_state="alive",
        age_gy=float(age),
        location_id=char.location_id,
        zong_id=zong.id,
        family_id=family.id,
        household_id=household.id,
        is_first_life=False,
        is_npc=True,
        status_flags=["adopted"],
    )
    session.add(child)
    await session.flush()

    session.add(
        models.LineageEdge(
            id=new_id("ln"),
            parent_identity_id=identity.id,
            child_identity_id=child_identity.id,
            role="adopt",
            certainty="certain",
        )
    )
    if char.spouse_character_id:
        spouse = await session.get(models.Character, char.spouse_character_id)
        if spouse is not None:
            session.add(
                models.LineageEdge(
                    id=new_id("ln"),
                    parent_identity_id=spouse.identity_id,
                    child_identity_id=child_identity.id,
                    role="adopt",
                    certainty="certain",
                )
            )
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=char.id,
            type="family.adopted",
            payload={"childId": child.id, "childName": child.name, "gender": gender, "ageGy": age},
            game_seconds=int(game_seconds),
        )
    )
    await session.flush()
    return {
        "child": {"characterId": child.id, "name": child.name, "gender": gender, "ageGy": age},
        "message": "族中议定，将{}过继到你名下。".format(child.name),
    }


PREGNANCY_MIN_AGE = 16.0
PREGNANCY_MAX_AGE = 45.0


def _pregnancy_payload(preg: models.Pregnancy, mother: models.Character, father: models.Character, viewer: models.Character) -> Dict[str, object]:
    return {
        "pregnancyId": preg.id,
        "state": preg.state,
        "mother": {"characterId": mother.id, "name": mother.name},
        "father": {"characterId": father.id, "name": father.name},
        "initiatedBy": preg.initiated_by_character_id,
        "needsConsent": preg.state == "pending" and preg.initiated_by_character_id != viewer.id,
        "canBirth": preg.state == "pregnant" and viewer.id in (mother.id, father.id),
        "childCharacterId": preg.child_character_id,
        "birthGameSeconds": preg.birth_game_seconds,
    }


async def _pregnancy_pair(session: AsyncSession, char: models.Character):
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    _require_age(char, PREGNANCY_MIN_AGE, "TOO_YOUNG")
    if not char.spouse_character_id:
        raise ValueError("NO_SPOUSE")
    spouse = await session.get(models.Character, char.spouse_character_id)
    if spouse is None or spouse.life_state != "alive":
        raise ValueError("NO_SPOUSE")
    _require_age(spouse, PREGNANCY_MIN_AGE, "SPOUSE_TOO_YOUNG")
    my = await session.get(models.Identity, char.identity_id)
    other = await session.get(models.Identity, spouse.identity_id)
    if my is None or other is None:
        raise ValueError("NO_IDENTITY")
    mother, father = (char, spouse) if my.gender == "female" else (spouse, char)
    if _age_of(mother) > PREGNANCY_MAX_AGE:
        raise ValueError("MOTHER_TOO_OLD")
    if mother.location_id != father.location_id:
        raise ValueError("REMOTE")
    return mother, father


async def active_pregnancy(session: AsyncSession, char: models.Character) -> Optional[models.Pregnancy]:
    if not char.household_id:
        return None
    return (
        await session.execute(
            select(models.Pregnancy).where(
                models.Pregnancy.household_id == char.household_id,
                models.Pregnancy.state.in_(["pending", "pregnant"]),
            ).order_by(models.Pregnancy.created_at.desc())
        )
    ).scalars().first()


async def start_pregnancy(session: AsyncSession, char: models.Character, game_seconds: int) -> Dict[str, object]:
    mother, father = await _pregnancy_pair(session, char)
    existing = await active_pregnancy(session, char)
    if existing is not None:
        return {"pregnancy": _pregnancy_payload(existing, mother, father, char), "resumed": True}
    spouse = await session.get(models.Character, char.spouse_character_id)
    pending = bool(spouse is not None and spouse.player_id and spouse.id != char.id)
    preg = models.Pregnancy(
        id=new_id("pg"), household_id=char.household_id,
        mother_character_id=mother.id, father_character_id=father.id,
        initiated_by_character_id=char.id,
        state="pending" if pending else "pregnant",
        conceived_game_seconds=int(game_seconds),
        meta={"initiatorName": char.name},
    )
    session.add(preg)
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="family.pregnancy_started",
        payload={"pregnancyId": preg.id, "state": preg.state, "motherId": mother.id, "fatherId": father.id},
        game_seconds=int(game_seconds),
    ))
    await session.flush()
    return {
        "pregnancy": _pregnancy_payload(preg, mother, father, char),
        "resumed": False,
        "needsConsent": pending,
        "message": (
            "你与配偶议定求子，须等对方应允。"
            if pending else
            "她有孕了。只要愿意，随时可以生产；生产时岁月会自动往前走。"
        ),
    }


async def respond_pregnancy(session: AsyncSession, char: models.Character, *, pregnancy_id: str, accept: bool, game_seconds: int) -> Dict[str, object]:
    preg = await session.get(models.Pregnancy, pregnancy_id)
    if preg is None or preg.state != "pending":
        raise ValueError("NO_PREGNANCY")
    if char.id not in (preg.mother_character_id, preg.father_character_id) or char.id == preg.initiated_by_character_id:
        raise ValueError("NOT_SPOUSE")
    preg.state = "pregnant" if accept else "lost"
    preg.meta = {**(preg.meta or {}), "responded_by": char.id, "accepted": accept}
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="family.pregnancy_responded",
        payload={"pregnancyId": preg.id, "accept": accept}, game_seconds=int(game_seconds),
    ))
    await session.flush()
    mother = await session.get(models.Character, preg.mother_character_id)
    father = await session.get(models.Character, preg.father_character_id)
    return {"accepted": accept, "pregnancy": _pregnancy_payload(preg, mother, father, char)}


async def get_pregnancy(session: AsyncSession, char: models.Character) -> Dict[str, object]:
    preg = await active_pregnancy(session, char)
    if preg is None:
        return {"active": False, "pregnancy": None}
    mother = await session.get(models.Character, preg.mother_character_id)
    father = await session.get(models.Character, preg.father_character_id)
    if mother is None or father is None:
        return {"active": False, "pregnancy": None}
    return {"active": True, "pregnancy": _pregnancy_payload(preg, mother, father, char)}


async def birth_pregnancy(session: AsyncSession, char: models.Character, game_seconds: int) -> Dict[str, object]:
    preg = await active_pregnancy(session, char)
    if preg is None or preg.state != "pregnant":
        raise ValueError("NOT_PREGNANT")
    if char.id not in (preg.mother_character_id, preg.father_character_id):
        raise ValueError("NOT_PARENT")
    result = await bear_child(session, char, game_seconds)
    child = result.get("child") or {}
    preg.state = "born"
    preg.birth_game_seconds = int(game_seconds)
    preg.child_character_id = child.get("characterId")
    preg.meta = {**(preg.meta or {}), "childName": child.get("name")}
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="family.birth",
        payload={"pregnancyId": preg.id, "childCharacterId": child.get("characterId"), "childName": child.get("name")},
        game_seconds=int(game_seconds),
    ))
    await session.flush()
    return {**result, "pregnancyId": preg.id, "child": child, "timeSkipDays": 30}


async def lifecycle(session: AsyncSession, char: models.Character, locale: str = "zh", gs: int = 0) -> Dict[str, object]:
    """家庭生命周期总览：配偶、子女、身孕、提案、同户、家产。"""
    en = locale == "en"
    try:
        await reconcile_lineage_ages(session, char)
    except Exception:
        pass
    if gs:
        try:
            await refresh_household_ages(session, char.household_id, int(gs), char.id)
        except Exception:
            pass
    spouse = await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
    children = list((await session.execute(
        select(models.Character)
        .join(models.LineageEdge, models.LineageEdge.child_identity_id == models.Character.identity_id)
        .where(models.LineageEdge.parent_identity_id == char.identity_id)
        .where(models.Character.life_state.in_(("alive", "dying", "dead")))
        .limit(16)
    )).scalars().all())
    try:
        pregnancy = await get_pregnancy(session, char)
    except Exception:
        pregnancy = {}
    try:
        proposals = await incoming_proposals(session, char)
    except Exception:
        proposals = []
    members = await household_members(session, char)
    estate = await estate_summary(session, char)
    age = float(char.age_gy or 0)
    return {
        "age": round(age, 1),
        "canMarry": age >= 15 and char.spouse_character_id is None and char.life_state in ("alive", "dying"),
        "canTryChild": char.spouse_character_id is not None and age >= 16 and char.life_state in ("alive", "dying"),
        "canAdopt": age >= 20 and not children and char.life_state in ("alive", "dying"),
        "spouse": ({"characterId": spouse.id, "name": spouse.name, "ageGy": round(float(spouse.age_gy or 0), 1)} if spouse is not None else None),
        "children": [{"characterId": c.id, "name": c.name, "lifeState": c.life_state, "ageGy": round(float(c.age_gy or 0), 1), "isHeir": str((char.attributes or {}).get("heirCharacterId") or "") == c.id, "education": int((c.attributes or {}).get("education") or 0), "canTeach": c.life_state in ("alive", "dying") and 5 <= float(c.age_gy or 0) <= 18 and int((c.attributes or {}).get("education") or 0) < 9, "isAdult": bool((c.attributes or {}).get("adult")) or float(c.age_gy or 0) >= 15, "canComingOfAge": c.life_state in ("alive", "dying") and 15 <= float(c.age_gy or 0) <= 40 and not bool((c.attributes or {}).get("adult")), "canArrangeMarriage": c.life_state in ("alive", "dying") and float(c.age_gy or 0) >= 15 and not c.spouse_character_id, "canIndependence": c.life_state in ("alive", "dying") and (float(c.age_gy or 0) >= 15 or bool((c.attributes or {}).get("adult"))) and c.household_id == char.household_id} for c in children],
        "heirId": str((char.attributes or {}).get("heirCharacterId") or ""),
        "pregnancy": pregnancy,
        "proposals": proposals,
        "household": estate.get("household"),
        "members": [{"characterId": m.id, "name": m.name, "isNpc": bool(m.is_npc)} for m in members],
        "locale": locale,
    }


async def designate_heir(session: AsyncSession, char: models.Character, child_id: str, game_seconds: int) -> Dict[str, object]:
    """在亲生/过继子女中指定承嗣者；只影响家族叙事与继承标记。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    child = await session.get(models.Character, child_id)
    if child is None or not child.identity_id:
        raise ValueError("NO_CHILD")
    edge = (await session.execute(
        select(models.LineageEdge)
        .where(models.LineageEdge.parent_identity_id == char.identity_id)
        .where(models.LineageEdge.child_identity_id == child.identity_id)
        .limit(1)
    )).scalar_one_or_none()
    if edge is None:
        raise ValueError("NOT_YOUR_CHILD")
    if child.life_state not in ("alive", "dying"):
        raise ValueError("CHILD_DEAD")
    attrs = dict(char.attributes or {})
    attrs["heirCharacterId"] = child.id
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="family.heir",
                             payload={"childCharacterId": child.id, "childName": child.name}, game_seconds=int(game_seconds)))
    await session.flush()
    return {"heirId": child.id, "heirName": child.name, "lifecycle": await lifecycle(session, char)}


async def teach_child(session: AsyncSession, char: models.Character, child_id: str, game_seconds: int) -> Dict[str, object]:
    """亲自教子：子女 5–18 岁可受教，积累教育值；不直接造历史身份。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    child = await session.get(models.Character, child_id)
    if child is None or not child.identity_id:
        raise ValueError("NO_CHILD")
    edge = (await session.execute(
        select(models.LineageEdge)
        .where(models.LineageEdge.parent_identity_id == char.identity_id)
        .where(models.LineageEdge.child_identity_id == child.identity_id)
        .limit(1)
    )).scalar_one_or_none()
    if edge is None:
        raise ValueError("NOT_YOUR_CHILD")
    if child.life_state not in ("alive", "dying"):
        raise ValueError("CHILD_DEAD")
    age = float(child.age_gy or 0)
    if age < 5:
        raise ValueError("TOO_YOUNG")
    if age > 18:
        raise ValueError("TOO_OLD")
    attrs = dict(child.attributes or {})
    education = int(attrs.get("education") or 0)
    if education >= 9:
        raise ValueError("ENOUGH")
    attrs["education"] = education + 1
    child.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="family.teach",
                             payload={"childCharacterId": child.id, "childName": child.name, "education": education + 1},
                             game_seconds=int(game_seconds)))
    milestone = ""
    if education + 1 in (3, 6, 9):
        milestone = {3: "已能读简", 6: "已能属文", 9: "已通经义"}[education + 1]
        session.add(models.Event(id=new_id("ev"), character_id=char.id, type="family.child_milestone",
                                 payload={"childCharacterId": child.id, "childName": child.name, "education": education + 1, "label": milestone},
                                 game_seconds=int(game_seconds)))
        try:
            from . import society as _society
            await _society.add_reputation(session, char, clan=1, fame=1)
        except Exception:
            pass
    await session.flush()
    return {"childId": child.id, "childName": child.name, "education": education + 1, "milestone": milestone,
            "message": "你教了{}一课；{}。".format(child.name, (milestone + "，") if milestone else "他/她记下了")}


async def coming_of_age(session: AsyncSession, char: models.Character, child_id: str, game_seconds: int) -> Dict[str, object]:
    """为十五岁以上子女行成年礼；只写家族/角色标记，不生成历史身份。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    child = await session.get(models.Character, child_id)
    if child is None or not child.identity_id:
        raise ValueError("NO_CHILD")
    edge = (await session.execute(
        select(models.LineageEdge)
        .where(models.LineageEdge.parent_identity_id == char.identity_id)
        .where(models.LineageEdge.child_identity_id == child.identity_id)
        .limit(1)
    )).scalar_one_or_none()
    if edge is None:
        raise ValueError("NOT_YOUR_CHILD")
    if child.life_state not in ("alive", "dying"):
        raise ValueError("CHILD_DEAD")
    if float(child.age_gy or 0) < 15:
        raise ValueError("TOO_YOUNG")
    attrs = dict(child.attributes or {})
    if attrs.get("adult"):
        raise ValueError("ALREADY")
    attrs["adult"] = True
    child.attributes = attrs
    flags = list(child.status_flags or [])
    if "adult" not in flags:
        flags.append("adult")
        child.status_flags = flags
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="family.coming_of_age",
                             payload={"childCharacterId": child.id, "childName": child.name, "ageGy": round(float(child.age_gy or 0), 1)},
                             game_seconds=int(game_seconds)))
    await session.flush()
    return {"childId": child.id, "childName": child.name, "message": "{}行了成年礼；从此可议婚、可出门。".format(child.name)}


async def arrange_child_marriage(session: AsyncSession, char: models.Character, child_id: str, game_seconds: int) -> Dict[str, object]:
    """为成年子女托媒成婚（复用既有 marry：异姓、同户、双向 spouse）。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    child = await session.get(models.Character, child_id)
    if child is None or not child.identity_id:
        raise ValueError("NO_CHILD")
    edge = (await session.execute(
        select(models.LineageEdge)
        .where(models.LineageEdge.parent_identity_id == char.identity_id)
        .where(models.LineageEdge.child_identity_id == child.identity_id)
        .limit(1)
    )).scalar_one_or_none()
    if edge is None:
        raise ValueError("NOT_YOUR_CHILD")
    if child.life_state not in ("alive", "dying"):
        raise ValueError("CHILD_DEAD")
    if child.spouse_character_id:
        raise ValueError("ALREADY_MARRIED")
    result = await marry(session, child, game_seconds)
    await session.flush()
    return {"childId": child.id, "childName": child.name, "spouse": result.get("spouse") or {}, "message": "你为{}议定了婚事。".format(child.name)}


async def independent_child(session: AsyncSession, char: models.Character, child_id: str, game_seconds: int) -> Dict[str, object]:
    """成年子女分家：另立一户，分得部分家产；仍属同族同房。"""
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    child = await session.get(models.Character, child_id)
    if child is None or not child.identity_id:
        raise ValueError("NO_CHILD")
    edge = (await session.execute(
        select(models.LineageEdge)
        .where(models.LineageEdge.parent_identity_id == char.identity_id)
        .where(models.LineageEdge.child_identity_id == child.identity_id)
        .limit(1)
    )).scalar_one_or_none()
    if edge is None:
        raise ValueError("NOT_YOUR_CHILD")
    if child.life_state not in ("alive", "dying"):
        raise ValueError("CHILD_DEAD")
    if float(child.age_gy or 0) < 15 and not bool((child.attributes or {}).get("adult")):
        raise ValueError("TOO_YOUNG")
    if not child.household_id or child.household_id != char.household_id:
        raise ValueError("ALREADY_OUT")
    old = await session.get(models.Household, char.household_id)
    if old is None:
        raise ValueError("NO_HOUSEHOLD")
    family_id = child.family_id or char.family_id
    zong_id = child.zong_id or char.zong_id
    if not family_id or not zong_id:
        raise ValueError("NO_HOUSEHOLD")
    share = round(float(old.wealth_bei or 0.0) * 0.25, 2)
    old.wealth_bei = round(float(old.wealth_bei or 0.0) - share, 2)
    land_share = round(float(old.land_mu or 0.0) * 0.25, 2)
    grain_share = round(float(old.grain_dou or 0.0) * 0.25, 2)
    old.land_mu = round(float(old.land_mu or 0.0) - land_share, 2)
    old.grain_dou = round(float(old.grain_dou or 0.0) - grain_share, 2)
    new_household = models.Household(
        id=new_id("hh"), family_id=family_id, zong_id=zong_id,
        head_character_id=child.id, location_id=child.location_id or old.location_id,
        register_kind=old.register_kind or "civil", wealth_bei=share,
        land_mu=land_share, grain_dou=grain_share,
    )
    session.add(new_household)
    await session.flush()
    child.household_id = new_household.id
    if child.spouse_character_id:
        spouse = await session.get(models.Character, child.spouse_character_id)
        if spouse is not None and spouse.household_id == old.id:
            spouse.household_id = new_household.id
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="family.child_independent",
                             payload={"childCharacterId": child.id, "childName": child.name, "shareBei": share, "landMu": land_share, "grainDou": grain_share, "householdId": new_household.id},
                             game_seconds=int(game_seconds)))
    await session.flush()
    return {"childId": child.id, "childName": child.name, "householdId": new_household.id, "shareBei": share,
            "message": "{}另立一户，分得家产 {:.2f} 贝。".format(child.name, share)}
