"""地方自愿结社：社/里社、社邑、乡约、行会、同乡会。

严格按朝代取历史语义，不叫公会、不设秘密会社/政治组织、不卖权限。
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, openworld
from .repositories import new_id

KIND_BY_MODULE: Dict[str, str] = {}
for _mid in ("western_zhou", "spring_autumn", "warring_states", "qin", "western_han", "eastern_han", "three_kingdoms", "western_jin", "eastern_jin", "northern_southern"):
    KIND_BY_MODULE[_mid] = "she"
for _mid in ("sui", "tang", "five_dynasties"):
    KIND_BY_MODULE[_mid] = "yishe"
for _mid in ("northern_song", "southern_song"):
    KIND_BY_MODULE[_mid] = "xiangyue"
for _mid in ("liao_jin_xia", "yuan"):
    KIND_BY_MODULE[_mid] = "she"
for _mid in ("ming", "qing"):
    KIND_BY_MODULE[_mid] = "hanghui"
KIND_BY_MODULE["republic"] = "tongxianghui"

KIND_META = {
    "she": ("社", "Village association", "里社/乡社：地方祭祀、互助与公事；不是现代公会。", "Local cult and mutual-aid association, not a modern guild."),
    "yishe": ("社邑", "Village covenant", "隋唐五代社邑：邻里结社、互助营葬与公共法事。", "A Tang-era neighbourhood association for mutual aid and public rites."),
    "xiangyue": ("乡约", "Village covenant", "宋乡约：以乡里规约相劝、共办公事；不涉秘密结社。", "A Song local covenant for moral suasion and common affairs."),
    "hanghui": ("行会", "Guild", "明清行会/会馆：同业或同乡互助、议价、共祀；不卖身份与特权。", "A Ming-Qing trade or native-place guild for mutual aid and price custom."),
    "tongxianghui": ("同乡会", "Native-place association", "民国同乡会：旅居互助、介绍职业与寄送乡信。", "A Republican-era native-place association for mutual aid."),
}

MAX_MEMBERS = 30
MIN_AGE = 20.0


def kind_for_module(module_id: str) -> str:
    return KIND_BY_MODULE.get(str(module_id or ""), "she")


def kind_meta(kind: str) -> Tuple[str, str, str, str]:
    return KIND_META.get(str(kind or ""), KIND_META["she"])


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


async def my_association(session: AsyncSession, char: models.Character) -> Optional[models.WorldAssociation]:
    member = (
        await session.execute(
            select(models.WorldAssociationMember).where(
                models.WorldAssociationMember.character_id == char.id,
                models.WorldAssociationMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if member is None:
        return None
    row = await session.get(models.WorldAssociation, member.association_id)
    if row is None or row.state == "disbanded":
        return None
    return row


async def member_rows(session: AsyncSession, assoc_id: str) -> List[Tuple[models.WorldAssociationMember, models.Character]]:
    return list(
        (
            await session.execute(
                select(models.WorldAssociationMember, models.Character)
                .join(models.Character, models.Character.id == models.WorldAssociationMember.character_id)
                .where(models.WorldAssociationMember.association_id == assoc_id, models.WorldAssociationMember.state == "active")
                .order_by(models.WorldAssociationMember.joined_at)
            )
        ).all()
    )


async def posts(session: AsyncSession, assoc_id: str, limit: int = 30) -> List[Dict[str, Any]]:
    rows = list(
        (
            await session.execute(
                select(models.WorldAssociationPost)
                .where(models.WorldAssociationPost.association_id == assoc_id)
                .order_by(models.WorldAssociationPost.created_at.desc()).limit(limit)
            )
        ).scalars().all()
    )
    rows.reverse()
    return [
        {"postId": p.id, "author": p.author_name, "text": p.text,
         "createdAt": _aware(p.created_at).isoformat() if _aware(p.created_at) else None}
        for p in rows
    ]


async def payload(session: AsyncSession, assoc: models.WorldAssociation, locale: str = "zh") -> Dict[str, Any]:
    members = await member_rows(session, assoc.id)
    label_zh, label_en, note_zh, note_en = kind_meta(assoc.kind)
    return {
        "associationId": assoc.id,
        "name": assoc.name,
        "kind": assoc.kind,
        "kindLabel": label_en if locale == "en" else label_zh,
        "kindNote": note_en if locale == "en" else note_zh,
        "moduleId": assoc.module_id,
        "regionId": assoc.region_id,
        "purpose": assoc.purpose,
        "leaderCharacterId": assoc.leader_character_id,
        "maxMembers": int(assoc.max_members),
        "treasuryBei": round(float(assoc.treasury_bei or 0), 2),
        "treasuryGrain": round(float(assoc.treasury_grain or 0), 2),
        "state": assoc.state,
        "members": [
            {"characterId": c.id, "name": c.name, "role": m.role,
             "contributionBei": round(float(m.contribution_bei or 0), 2)}
            for m, c in members
        ],
        "posts": await posts(session, assoc.id),
    }



async def create(
    session: AsyncSession, char: models.Character, *, name: str, purpose: str, game_seconds: int, season_id: Optional[str]
) -> models.WorldAssociation:
    if char.life_state not in ("alive", "dying"):
        raise ValueError("DEAD")
    if float(char.age_gy or 0.0) < MIN_AGE:
        raise ValueError("TOO_YOUNG")
    if not char.household_id:
        raise ValueError("NO_HOUSEHOLD")
    if await my_association(session, char) is not None:
        raise ValueError("ALREADY_IN")
    era = openworld.era_context(char, game_seconds)
    region = openworld.current_region(char, game_seconds)
    kind = kind_for_module(era["moduleId"])
    row = models.WorldAssociation(
        id=new_id("wa"), season_id=season_id, module_id=era["moduleId"], region_id=region["regionId"],
        name=(name or "里社").strip()[:64], kind=kind,
        purpose=(purpose or "互助与公事").strip()[:160],
        leader_character_id=char.id, max_members=MAX_MEMBERS, state="open",
    )
    session.add(row)
    await session.flush()
    session.add(models.WorldAssociationMember(
        id=new_id("wam"), association_id=row.id, character_id=char.id, role="leader", state="active",
    ))
    session.add(models.WorldAssociationPost(
        id=new_id("wap"), association_id=row.id, character_id=char.id, author_name=char.name,
        text="{}立社：{}。".format(char.name, row.purpose),
    ))
    await session.flush()
    return row


async def join(session: AsyncSession, char: models.Character, assoc_id: str, game_seconds: int) -> models.WorldAssociation:
    if await my_association(session, char) is not None:
        raise ValueError("ALREADY_IN")
    assoc = await session.get(models.WorldAssociation, assoc_id)
    if assoc is None or assoc.state == "disbanded":
        raise ValueError("NO_ASSOCIATION")
    if float(char.age_gy or 0.0) < MIN_AGE:
        raise ValueError("TOO_YOUNG")
    era = openworld.era_context(char, game_seconds)
    region = openworld.current_region(char, game_seconds)
    if assoc.module_id != era["moduleId"] or assoc.region_id != region["regionId"]:
        raise ValueError("REMOTE")
    members = await member_rows(session, assoc.id)
    if len(members) >= int(assoc.max_members):
        raise ValueError("FULL")
    session.add(models.WorldAssociationMember(
        id=new_id("wam"), association_id=assoc.id, character_id=char.id, role="member", state="active",
    ))
    await session.flush()
    return assoc


async def leave(session: AsyncSession, char: models.Character, assoc_id: str) -> bool:
    row = (
        await session.execute(
            select(models.WorldAssociationMember).where(
                models.WorldAssociationMember.association_id == assoc_id,
                models.WorldAssociationMember.character_id == char.id,
                models.WorldAssociationMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise ValueError("NOT_MEMBER")
    await session.delete(row)
    assoc = await session.get(models.WorldAssociation, assoc_id)
    if assoc is not None and assoc.leader_character_id == char.id:
        others = [m for m, _c in await member_rows(session, assoc.id) if m.character_id != char.id]
        if others:
            assoc.leader_character_id = others[0].character_id
            others[0].role = "leader"
        else:
            assoc.state = "disbanded"
    await session.flush()
    return True


async def contribute(session: AsyncSession, char: models.Character, assoc_id: str, amount: float, game_seconds: int) -> Dict[str, Any]:
    amount = round(max(0.1, min(10.0, float(amount))), 2)
    member = (
        await session.execute(
            select(models.WorldAssociationMember).where(
                models.WorldAssociationMember.association_id == assoc_id,
                models.WorldAssociationMember.character_id == char.id,
                models.WorldAssociationMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise ValueError("NOT_MEMBER")
    assoc = await session.get(models.WorldAssociation, assoc_id)
    if assoc is None:
        raise ValueError("NO_ASSOCIATION")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None or float(household.wealth_bei or 0.0) < amount:
        raise ValueError("NO_MONEY")
    household.wealth_bei = round(float(household.wealth_bei or 0.0) - amount, 2)
    assoc.treasury_bei = round(float(assoc.treasury_bei or 0.0) + amount, 2)
    member.contribution_bei = round(float(member.contribution_bei or 0.0) + amount, 2)
    session.add(models.WorldAssociationPost(
        id=new_id("wap"), association_id=assoc.id, character_id=char.id, author_name=char.name,
        text="{}入公账 {:.2f} 贝。".format(char.name, amount),
    ))
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="world.association.contribute",
        payload={"associationId": assoc.id, "amount": amount}, game_seconds=int(game_seconds),
    ))
    await session.flush()
    return {"amount": amount, "treasuryBei": assoc.treasury_bei}


async def add_post(session: AsyncSession, char: models.Character, assoc_id: str, text: str) -> models.WorldAssociationPost:
    member = (
        await session.execute(
            select(models.WorldAssociationMember).where(
                models.WorldAssociationMember.association_id == assoc_id,
                models.WorldAssociationMember.character_id == char.id,
                models.WorldAssociationMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise ValueError("NOT_MEMBER")
    text = " ".join(str(text or "").split())[:500]
    if not text:
        raise ValueError("EMPTY")
    row = models.WorldAssociationPost(
        id=new_id("wap"), association_id=assoc_id, character_id=char.id,
        author_name=char.name, text=text,
    )
    session.add(row)
    await session.flush()
    return row


# 不同时代可办的社中公事：不让学舍/社仓等后世制度穿越到先秦。
PROJECTS_BY_MODULE: Dict[str, List[str]] = {
    "western_zhou": ["road", "bridge", "well", "dyke", "rite"],
    "spring_autumn": ["road", "bridge", "well", "dyke", "rite"],
    "warring_states": ["road", "bridge", "well", "dyke", "rite", "granary"],
    "qin": ["road", "bridge", "well", "dyke", "granary", "rite"],
    "western_han": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "eastern_han": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "three_kingdoms": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "western_jin": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "eastern_jin": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "northern_southern": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "sui": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "tang": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "five_dynasties": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "northern_song": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "southern_song": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "liao_jin_xia": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "yuan": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "ming": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "qing": ["road", "bridge", "well", "dyke", "granary", "rite", "school"],
    "republic": ["road", "bridge", "well", "dyke", "school"],
}


PROJECT_KINDS = {
    "road": ("补路", "里中道路被雨水冲坏，社人合钱补一补。"),
    "bridge": ("修桥", "溪上木桥朽了，过河的人多，社中议修。"),
    "well": ("淘井", "井底淤塞，水味变苦，社中要出钱淘井。"),
    "dyke": ("修渠", "渠岸漏水，若不修，秋收要少几成。"),
    "granary": ("社仓", "社中要立一个小仓，丰年存粟，荒年平粜。"),
    "rite": ("社祭", "社树下的祭器与席次要整修，社日不可失礼。"),
    "school": ("学舍", "里中孩童无地识字，社中议置一间学舍。"),
}


def project_payload(row: models.WorldAssociationProject) -> Dict[str, Any]:
    kind_label = PROJECT_KINDS.get(str(row.kind), (str(row.kind), ""))[0]
    return {
        "projectId": row.id,
        "associationId": row.association_id,
        "kind": row.kind,
        "kindLabel": kind_label,
        "title": row.title,
        "body": row.body,
        "regionId": row.region_id,
        "targetBei": round(float(row.target_bei or 0), 2),
        "contributedBei": round(float(row.contributed_bei or 0), 2),
        "status": row.status,
    }


async def list_projects(session: AsyncSession, assoc_id: str, limit: int = 20) -> List[models.WorldAssociationProject]:
    return list(
        (
            await session.execute(
                select(models.WorldAssociationProject)
                .where(models.WorldAssociationProject.association_id == assoc_id)
                .order_by(models.WorldAssociationProject.created_at.desc()).limit(limit)
            )
        ).scalars().all()
    )


async def create_project(
    session: AsyncSession, char: models.Character, assoc_id: str, *, kind: str, title: str = "", target_bei: float = 10.0
) -> models.WorldAssociationProject:
    assoc = await session.get(models.WorldAssociation, assoc_id)
    if assoc is None or assoc.state == "disbanded":
        raise ValueError("NO_ASSOCIATION")
    row = (
        await session.execute(
            select(models.WorldAssociationMember).where(
                models.WorldAssociationMember.association_id == assoc.id,
                models.WorldAssociationMember.character_id == char.id,
                models.WorldAssociationMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if row is None or row.role not in ("leader", "elder"):
        raise ValueError("NOT_ELDER")
    if kind not in PROJECT_KINDS:
        raise ValueError("BAD_KIND")
    if kind not in PROJECTS_BY_MODULE.get(str(assoc.module_id), []):
        raise ValueError("ERA_KIND")
    target = round(max(2.0, min(100.0, float(target_bei))), 2)
    title = (title or PROJECT_KINDS[kind][0]).strip()[:120]
    project = models.WorldAssociationProject(
        id=new_id("wapj"), association_id=assoc.id, module_id=assoc.module_id, region_id=assoc.region_id,
        kind=kind, title=title, body=PROJECT_KINDS[kind][1], target_bei=target,
        status="open", created_by_character_id=char.id,
    )
    session.add(project)
    await session.flush()
    return project


async def set_member_role(
    session: AsyncSession, actor: models.Character, assoc_id: str, target_id: str, role: str
) -> models.WorldAssociationMember:
    if role not in ("elder", "member"):
        raise ValueError("BAD_ROLE")
    assoc = await session.get(models.WorldAssociation, assoc_id)
    if assoc is None:
        raise ValueError("NO_ASSOCIATION")
    leader = (
        await session.execute(
            select(models.WorldAssociationMember).where(
                models.WorldAssociationMember.association_id == assoc_id,
                models.WorldAssociationMember.character_id == actor.id,
                models.WorldAssociationMember.role == "leader",
                models.WorldAssociationMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if leader is None:
        raise ValueError("NOT_LEADER")
    target = (
        await session.execute(
            select(models.WorldAssociationMember).where(
                models.WorldAssociationMember.association_id == assoc_id,
                models.WorldAssociationMember.character_id == target_id,
                models.WorldAssociationMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if target is None:
        raise ValueError("NOT_MEMBER")
    if target.role == "leader":
        raise ValueError("CANNOT_DEMOTE_LEADER")
    if role == "elder":
        elders = (
            await session.execute(
                select(models.WorldAssociationMember).where(
                    models.WorldAssociationMember.association_id == assoc_id,
                    models.WorldAssociationMember.role == "elder",
                    models.WorldAssociationMember.state == "active",
                )
            )
        ).scalars().all()
        if len(list(elders)) >= 3 and target.role != "elder":
            raise ValueError("ELDERS_FULL")
    target.role = role
    await session.flush()
    return target


async def contribute_project(
    session: AsyncSession, char: models.Character, project_id: str, amount: float, game_seconds: int
) -> Dict[str, Any]:
    project = await session.get(models.WorldAssociationProject, project_id)
    if project is None or project.status != "open":
        raise ValueError("NO_PROJECT")
    member = (
        await session.execute(
            select(models.WorldAssociationMember).where(
                models.WorldAssociationMember.association_id == project.association_id,
                models.WorldAssociationMember.character_id == char.id,
                models.WorldAssociationMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise ValueError("NOT_MEMBER")
    amount = round(max(0.1, min(20.0, float(amount))), 2)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None or float(household.wealth_bei or 0) < amount:
        raise ValueError("NO_MONEY")
    household.wealth_bei = round(float(household.wealth_bei or 0) - amount, 2)
    project.contributed_bei = round(float(project.contributed_bei or 0) + amount, 2)
    member.contribution_bei = round(float(member.contribution_bei or 0) + amount, 2)
    completed = float(project.contributed_bei) >= float(project.target_bei)
    if completed:
        project.status = "completed"
        project.completed_at = models.utcnow()
        era = {"moduleId": project.module_id, "eraTag": ""}
        await openworld.adjust_region_state(
            session, season_id=await openworld.active_season_id(session), era=era,
            region_id=project.region_id, prosperity=0.03, security=0.02, mood=0.03,
        )
        session.add(models.ChronicleEntry(
            id=new_id("ce"), scope="locality", place_id=project.region_id,
            character_id=char.id, title="社中公事·{}".format(project.title),
            body="{}社共成「{}」，里中受其利。".format(char.name, project.title),
            game_year=int(game_seconds // 31_556_952),
        ))
        attrs = dict(char.attributes or {})
        soc = dict(attrs.get("society") or {})
        rep = dict(soc.get("reputation") or {})
        rep["local"] = int(rep.get("local", 50)) + 2
        rep["clan"] = int(rep.get("clan", 50)) + 1
        soc["reputation"] = rep
        attrs["society"] = soc
        char.attributes = attrs
        try:
            from . import causality
            await causality.record_major(
                session, char, source_kind="association_project", source_id=project.id,
                code="association.project", domain="reputation",
                zh="社中公事「{}」办成，里中记下了你的出资。".format(project.title),
                en="Your association completed a public work: {}.".format(project.title),
                severity=0.35, due_in_days=14,
                effects={"memory": "你为乡里公事出过钱。"}, game_seconds=int(game_seconds),
            )
        except Exception:
            pass
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="world.association.project.contribute",
        payload={"projectId": project.id, "associationId": project.association_id, "amount": amount, "completed": completed},
        game_seconds=int(game_seconds),
    ))
    await session.flush()
    return {"project": project_payload(project), "completed": completed, "message": "公事入账。" if not completed else "社中公事办成了。"}
