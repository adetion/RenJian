"""地方自愿结社 API：社/里社、社邑、乡约、行会、同乡会。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import associations as assoc_mod, models, openworld
from .. import timeline as timeline_mod
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["associations"])


class AssociationIn(BaseModel):
    name: str = Field(default="里社", max_length=64)
    purpose: str = Field(default="互助与公事", max_length=160)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class ContributeIn(BaseModel):
    amount: float = Field(default=0.5, gt=0, le=10)


class PostIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class ProjectIn(BaseModel):
    kind: str = Field(default="road", max_length=24)
    title: str = Field(default="", max_length=120)
    targetBei: float = Field(default=10.0, ge=2, le=100)


class ProjectContributeIn(BaseModel):
    amount: float = Field(default=1.0, gt=0, le=20)


class RoleIn(BaseModel):
    role: str = Field(default="member", pattern="^(elder|member)$")


async def _assoc(session: AsyncSession, assoc_id: str) -> models.WorldAssociation:
    row = await session.get(models.WorldAssociation, assoc_id)
    if row is None or row.state == "disbanded":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="没有这个社")
    return row


@router.get("/v1/world/associations")
async def list_associations(
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    mine = await assoc_mod.my_association(session, char)
    rows = list(
        (
            await session.execute(
                select(models.WorldAssociation).where(
                    models.WorldAssociation.module_id == era["moduleId"],
                    models.WorldAssociation.region_id == region["regionId"],
                    models.WorldAssociation.state == "open",
                ).order_by(models.WorldAssociation.updated_at.desc()).limit(20)
            )
        ).scalars().all()
    )
    kind = assoc_mod.kind_for_module(era["moduleId"])
    lzh, len_, nzh, nen = assoc_mod.kind_meta(kind)
    return {
        "kind": kind,
        "kindLabel": len_ if locale == "en" else lzh,
        "kindNote": nen if locale == "en" else nzh,
        "mine": await assoc_mod.payload(session, mine, locale) if mine else None,
        "associations": [await assoc_mod.payload(session, a, locale) for a in rows],
        "current": {"regionId": region["regionId"], "moduleId": era["moduleId"]},
    }


@router.get("/v1/world/associations/mine")
async def my_association(
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    mine = await assoc_mod.my_association(session, char)
    return {"association": await assoc_mod.payload(session, mine, locale) if mine else None}


@router.post("/v1/world/associations")
async def create_association(
    body: AssociationIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        row = await assoc_mod.create(
            session, char, name=body.name, purpose=body.purpose, game_seconds=gs,
            season_id=await openworld.active_season_id(session),
        )
    except ValueError as exc:
        mapping = {
            "DEAD": "此生已终", "TOO_YOUNG": "年未及冠，尚不能立社",
            "NO_HOUSEHOLD": "尚无家户", "ALREADY_IN": "你已入一社",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法立社"))
    await session.commit()
    return {"association": await assoc_mod.payload(session, row, body.locale), "message": "你与邻里立下一社。"}


@router.post("/v1/world/associations/{assoc_id}/join")
async def join_association(
    assoc_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        row = await assoc_mod.join(session, char, assoc_id, gs)
    except ValueError as exc:
        mapping = {
            "ALREADY_IN": "你已入一社", "TOO_YOUNG": "年未及冠，不能入社",
            "REMOTE": "此社不在同地", "FULL": "此社已满", "NO_ASSOCIATION": "没有这个社",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法入社"))
    await session.commit()
    return {"association": await assoc_mod.payload(session, row), "message": "你入了社。"}


@router.post("/v1/world/associations/{assoc_id}/leave")
async def leave_association(
    assoc_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        await assoc_mod.leave(session, char, assoc_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="不在社中")
    await session.commit()
    return {"left": True, "associationId": assoc_id}


@router.post("/v1/world/associations/{assoc_id}/contribute")
async def contribute(
    assoc_id: str,
    body: ContributeIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await assoc_mod.contribute(session, char, assoc_id, body.amount, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NOT_MEMBER": "不在社中", "NO_MONEY": "家中贝不足", "NO_ASSOCIATION": "没有这个社"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法入公账"))
    await session.commit()
    return {**data, "message": "公账已记下。"}


@router.get("/v1/world/associations/{assoc_id}/posts")
async def list_posts(
    assoc_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    row = await _assoc(session, assoc_id)
    return {"associationId": row.id, "posts": await assoc_mod.posts(session, row.id)}


@router.post("/v1/world/associations/{assoc_id}/posts")
async def create_post(
    assoc_id: str,
    body: PostIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    await _assoc(session, assoc_id)
    try:
        row = await assoc_mod.add_post(session, char, assoc_id, body.text)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="不在社中，不能贴文")
    await session.commit()
    return {"postId": row.id, "message": "已贴于社中。"}


@router.get("/v1/world/associations/{assoc_id}/projects")
async def list_projects(
    assoc_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    await _assoc(session, assoc_id)
    return {"associationId": assoc_id, "projects": [assoc_mod.project_payload(p) for p in await assoc_mod.list_projects(session, assoc_id)]}


@router.post("/v1/world/associations/{assoc_id}/projects")
async def create_project(
    assoc_id: str,
    body: ProjectIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        row = await assoc_mod.create_project(session, char, assoc_id, kind=body.kind, title=body.title, target_bei=body.targetBei)
    except ValueError as exc:
        mapping = {"NO_ASSOCIATION": "没有这个社", "NOT_LEADER": "只有社长能发起公事", "NOT_ELDER": "只有社长或社老能发起公事", "BAD_KIND": "没有这种公事", "ERA_KIND": "此朝尚无这种公事"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法发起公事"))
    await session.commit()
    return {"project": assoc_mod.project_payload(row), "message": "社中公事已立。"}


@router.post("/v1/world/associations/{assoc_id}/projects/{project_id}/contribute")
async def contribute_project(
    assoc_id: str,
    project_id: str,
    body: ProjectContributeIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await assoc_mod.contribute_project(session, char, project_id, body.amount, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"NO_PROJECT": "此公事已了", "NOT_MEMBER": "不在社中", "NO_MONEY": "家中贝不足"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法出资"))
    await session.commit()
    return data


@router.post("/v1/world/associations/{assoc_id}/members/{target_id}/role")
async def set_member_role(
    assoc_id: str,
    target_id: str,
    body: RoleIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        row = await assoc_mod.set_member_role(session, char, assoc_id, target_id, body.role)
    except ValueError as exc:
        mapping = {
            "BAD_ROLE": "没有这种身份", "NO_ASSOCIATION": "没有这个社", "NOT_LEADER": "只有社长能任免",
            "NOT_MEMBER": "此人不在社中", "CANNOT_DEMOTE_LEADER": "不能改社长身份",
            "ELDERS_FULL": "社老最多三位",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法任免"))
    await session.commit()
    return {"targetId": target_id, "role": row.role}
