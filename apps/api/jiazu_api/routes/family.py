"""P1 家族行动：托媒议婚、生育（NPC 配偶/子女）。

- ``POST /v1/family/marry``  为当前角色配一名 NPC 配偶（同户），写双向 spouse 关系
- ``POST /v1/family/child``  在已有配偶前提下生育，写父/母谱系边

P1 简化：婚姻不涉聘财流程、不涉玩家间婚配（P2）；离婚/纳妾/过继后续版本。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import family as family_service
from .. import models
from ..i18n import name_en
from .. import timeline as timeline_mod
from ..config import settings
from . import clock_labels, current_player_id, game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["family"])


async def _bump_thread(session: AsyncSession, char: models.Character, key: str, gs: int, points: int = 1) -> None:
    try:
        from .. import threads as thread_mod

        await thread_mod.record_thread(session, char, key, game_seconds=gs, points=points)
    except Exception:
        pass


def _act_message(locale: str, zh: str, en: str) -> str:
    return en if locale == "en" else zh


async def _record_family(
    session: AsyncSession,
    char: models.Character,
    *,
    code: str,
    zh: str,
    en: str,
    gs: int,
    severity: float = 0.5,
    due_in_days: Optional[int] = None,
    effects: Optional[dict] = None,
) -> None:
    try:
        from .. import causality

        await causality.record_major(
            session, char, source_kind="family", source_id=code, code=code, domain="family",
            zh=zh, en=en, severity=severity, due_in_days=due_in_days,
            effects=effects or {"memory": zh[:200]}, game_seconds=gs,
        )
    except Exception:
        pass


class FamilyActionIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")
    candidate_id: Optional[str] = Field(default=None, max_length=32)


class ProposeIn(BaseModel):
    targetCharacterId: str = Field(max_length=32)
    # 古代婚配须媒妁；前端只展示「请媒」，不可自行登门提亲
    viaMatchmaker: bool = Field(default=False)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class ProposalRespondIn(BaseModel):
    accept: bool = Field(default=True)
    locale: str = Field(default="zh", pattern="^(zh|en)")


class GiftIn(BaseModel):
    targetCharacterId: str = Field(max_length=32)
    amountBei: float = Field(gt=0, le=1000)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class PregnancyRespondIn(BaseModel):
    accept: bool = Field(default=True)
    pregnancyId: Optional[str] = Field(default=None, max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)")


class MeetingIn(BaseModel):
    topic: str = Field(default="族产", max_length=32)
    decision: str = Field(default="none", pattern="^(none|split|arrange)$")
    locale: str = Field(default="zh", pattern="^(zh|en)")


class HeirIn(BaseModel):
    childId: str = Field(min_length=1, max_length=32)


class TeachIn(BaseModel):
    childId: str = Field(min_length=1, max_length=32)


class ComingOfAgeIn(BaseModel):
    childId: str = Field(min_length=1, max_length=32)


class ChildMarryIn(BaseModel):
    childId: str = Field(min_length=1, max_length=32)


class IndependentIn(BaseModel):
    childId: str = Field(min_length=1, max_length=32)


@router.post("/v1/family/child/independent")
async def independent_child(
    body: IndependentIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await family_service.independent_child(session, char, body.childId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"DEAD": "此生已终。", "NO_CHILD": "无此子女。", "NOT_YOUR_CHILD": "此非你名下子女。", "CHILD_DEAD": "此子女已故。", "TOO_YOUNG": "子女尚幼，不能分家。", "ALREADY_OUT": "子女已另立门户。", "NO_HOUSEHOLD": "无户可分。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法分家"))
    await _record_family(session, char, code="family.child_independent", gs=timeline_mod.scene_gs(char, game_seconds_now()), zh="{}另立一户。".format(data.get("childName") or ""), en="{} set up a separate household.".format(data.get("childName") or ""), severity=0.6, due_in_days=40, effects={"wealth": -float(data.get("shareBei") or 0), "memory": "子女分家另过。"})
    await session.commit()
    return data


@router.post("/v1/family/child/marry")
async def arrange_child_marriage(
    body: ChildMarryIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await family_service.arrange_child_marriage(session, char, body.childId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"DEAD": "此生已终。", "NO_CHILD": "无此子女。", "NOT_YOUR_CHILD": "此非你名下子女。", "CHILD_DEAD": "此子女已故。", "ALREADY_MARRIED": "此子女已有婚配。", "TOO_YOUNG": "子女年幼，尚不能议婚。", "NO_HOUSEHOLD": "子女无户可立。", "SAME_SURNAME": "同姓不婚。", "CLOSE_KIN": "五服之内不可为婚。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法为子女议婚"))
    await _record_family(session, char, code="family.child.marry", gs=timeline_mod.scene_gs(char, game_seconds_now()), zh="你为{}议定了婚事。".format(data.get("childName") or ""), en="You arranged a marriage for {}.".format(data.get("childName") or ""), severity=0.6, due_in_days=30, effects={"memory": "你为子女议定了婚事。"})
    await session.commit()
    return data


@router.post("/v1/family/coming-of-age")
async def coming_of_age(
    body: ComingOfAgeIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await family_service.coming_of_age(session, char, body.childId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"DEAD": "此生已终。", "NO_CHILD": "无此子女。", "NOT_YOUR_CHILD": "此非你名下子女。", "CHILD_DEAD": "此子女已故。", "TOO_YOUNG": "未满十五，尚不能行成年礼。", "ALREADY": "已行过成年礼。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法行成年礼"))
    await _record_family(session, char, code="family.coming_of_age", gs=timeline_mod.scene_gs(char, game_seconds_now()), zh="{}行了成年礼。".format(data.get("childName") or ""), en="{} came of age.".format(data.get("childName") or ""), severity=0.5, due_in_days=20, effects={"memory": "子女行了成年礼。"})
    await session.commit()
    return data


@router.post("/v1/family/teach")
async def teach_child(
    body: TeachIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await family_service.teach_child(session, char, body.childId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"DEAD": "此生已终。", "NO_CHILD": "无此子女。", "NOT_YOUR_CHILD": "此非你名下子女。", "CHILD_DEAD": "此子女已故。", "TOO_YOUNG": "子女尚幼，五岁后可教。", "TOO_OLD": "子女已长大，不需再教。", "ENOUGH": "已教到足够。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法教子"))
    await session.commit()
    return data


@router.post("/v1/family/heir")
async def designate_heir(
    body: HeirIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await family_service.designate_heir(session, char, body.childId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        mapping = {"DEAD": "此生已终。", "NO_CHILD": "无此子女。", "NOT_YOUR_CHILD": "此非你名下子女。", "CHILD_DEAD": "此子女已故。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法立嗣"))
    await _record_family(session, char, code="family.heir", gs=timeline_mod.scene_gs(char, game_seconds_now()), zh="你立{}为嗣。".format(data.get("heirName") or ""), en="You name {} as heir.".format(data.get("heirName") or ""), severity=0.6, due_in_days=30, effects={"memory": "你立了承嗣之人。", "status": "has_heir"})
    await session.commit()
    return data


@router.get("/v1/family/lifecycle")
async def family_lifecycle(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    data = await family_service.lifecycle(session, char, locale, timeline_mod.scene_gs(char, game_seconds_now()))
    await session.commit()
    return data


@router.post("/v1/family/marry")
async def marry(
    body: FamilyActionIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        if body.candidate_id:
            result = await family_service.marry_candidate(session, char, body.candidate_id, gs)
        else:
            result = await family_service.marry(session, char, gs)
    except ValueError as exc:
        code = str(exc)
        if code == "ALREADY_MARRIED":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="已有婚配，不可再娶/再嫁")
        if code == "DEAD":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此生已终")
        if code == "TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="年幼，尚不能议婚（十五岁后可行）")
        if code == "CANDIDATE_TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="对方年幼，尚不能议婚")
        if code == "SAME_SURNAME":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="同姓不婚（04 章硬禁）")
        if code == "CLOSE_KIN":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="五服之内，不可为婚")
        if code == "CANDIDATE_MARRIED":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此人已有婚配")
        if code == "NO_CANDIDATE":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="婚配候选不存在")
        if code == "TARGET_REMOTE":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="对方不在当前地点，不能直接提亲；可先写信约定。")
        if code == "SAME_GENDER":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此世礼法不许（P2 再议）")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法成婚：{}".format(code))
    if body.locale == "en" and result.get("spouse"):
        result["spouse"]["nameEn"] = name_en(result["spouse"].get("name", ""))
        result["message"] = "You are wed to {}.".format(result["spouse"]["nameEn"])
    spouse = result.get("spouse") or {}
    await _record_family(
        session, char, code="family.marry", gs=gs,
        zh="你成婚了：{}。这段婚姻从此进入你的人生。".format(spouse.get("name") or "新人"),
        en="You married {}.".format(spouse.get("name") or "a spouse"),
        severity=0.75, due_in_days=30,
        effects={
            "memory": "你成婚了，屋里从此多了一个人。",
            "relation": {"targetId": spouse.get("characterId"), "strength": 0.1, "trust": 0.05, "note": "成婚"},
        },
    )
    await _bump_thread(session, char, "bond", gs, 2)
    await session.commit()
    return {**result, "worldClock": _clock(gs)}


@router.post("/v1/family/child")
async def bear_child(
    body: FamilyActionIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.bear_child(session, char, gs)
    except ValueError as exc:
        code = str(exc)
        if code == "NO_SPOUSE":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚无婚配，不能生育")
        if code == "TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="年幼，尚不能生育（十六岁后可行）")
        if code == "SPOUSE_TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="配偶年幼，尚不能生育")
        if code == "DEAD":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此生已终")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法生育：{}".format(code))
    if body.locale == "en" and result.get("child"):
        result["child"]["nameEn"] = name_en(result["child"].get("name", ""))
        result["message"] = "A child is born: {}.".format(result["child"]["nameEn"])
    _clear_expecting(char)
    child = result.get("child") or {}
    await _record_family(
        session, char, code="family.child", gs=gs,
        zh="你的孩子{}出生了。此后的选择会关系到他/她的一生。".format(child.get("name") or ""),
        en="Your child {} was born.".format(child.get("name") or ""),
        severity=0.8, due_in_days=60,
        effects={"memory": "你有了孩子。", "status": "has_child"},
    )
    await _bump_thread(session, char, "bond", gs, 2)
    await session.commit()
    return {**result, "worldClock": _clock(gs)}


async def _resolve_pregnancy_causality(session: AsyncSession, char: models.Character, gs: int) -> None:
    """生育完成后，把「求子」留下的 pending 后果结掉，避免 30 日后又回写成“有孕”。"""
    from sqlalchemy import select as _select
    rows = (
        await session.execute(
            _select(models.LifeConsequence).where(
                models.LifeConsequence.character_id == char.id,
                models.LifeConsequence.code == "family.pregnancy",
                models.LifeConsequence.status == "pending",
            )
        )
    ).scalars().all()
    for row in rows:
        row.status = "resolved"
        row.resolved_game_seconds = int(gs)
        row.meta = {**(row.meta or {}), "resolvedBy": "birth"}


def _clear_expecting(char: models.Character) -> None:
    flags = [f for f in (char.status_flags or []) if f != "expecting"]
    if "has_child" not in flags:
        flags.append("has_child")
    char.status_flags = flags


def _clock(gs: int) -> dict:
    return clock_labels(gs)


@router.post("/v1/family/try_child")
async def try_child(
    body: FamilyActionIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.start_pregnancy(session, char, gs)
    except ValueError as exc:
        code = str(exc)
        mapping = {
            "NO_SPOUSE": "尚无婚配，不能求子",
            "TOO_YOUNG": "年幼，尚不能求子（十六岁后可行）",
            "SPOUSE_TOO_YOUNG": "配偶年幼，尚不能求子",
            "MOTHER_TOO_OLD": "母亲年岁已高，不宜再孕",
            "REMOTE": "夫妻不在同一地点，不能同房求子",
            "DEAD": "此生已终",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(code, "无法求子：{}".format(code)))
    await _record_family(
        session, char, code="family.pregnancy", gs=gs,
        zh=result.get("message") or "你们议定求子。",
        en="You and your spouse try for a child.",
        severity=0.45, due_in_days=10,
        effects={"memory": "你们求过子。", "status": "expecting"},
    )
    await session.commit()
    return {**result, "worldClock": _clock(gs)}


@router.get("/v1/family/pregnancy")
async def pregnancy_state(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return await family_service.get_pregnancy(session, char)


@router.post("/v1/family/pregnancy/respond")
async def pregnancy_respond(
    body: PregnancyRespondIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    pregnancy_id: str = "",
) -> dict:
    if not pregnancy_id and body.pregnancyId:
        pregnancy_id = body.pregnancyId
    if not pregnancy_id:
        state = await family_service.get_pregnancy(session, char)
        preg = (state or {}).get("pregnancy") or {}
        pregnancy_id = preg.get("pregnancyId") or ""
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.respond_pregnancy(session, char, pregnancy_id=pregnancy_id, accept=body.accept, game_seconds=gs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法答复求子：{}".format(exc))
    await session.commit()
    return {**result, "worldClock": _clock(gs)}


@router.post("/v1/family/birth")
async def give_birth(
    body: FamilyActionIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.birth_pregnancy(session, char, gs)
    except ValueError as exc:
        code = str(exc)
        mapping = {
            "NOT_PREGNANT": "尚无身孕，不能生产",
            "NOT_PARENT": "你不是这胎的父母",
            "NO_SPOUSE": "婚配记录缺失",
            "TOO_YOUNG": "年幼，尚不能生育",
            "SPOUSE_TOO_YOUNG": "配偶年幼，尚不能生育",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(code, "无法生产：{}".format(code)))
    new_gs = int(gs) + 30 * 86_400
    try:
        if not settings.season_mode:
            from .life import _advance_world
            await _advance_world(session, new_gs)
    except Exception:
        new_gs = int(gs)
    # 生产/赛季切换后世界历可能回卷；玩家年龄只按现实推演前进 30 日，不按 birth_game_seconds 重算。
    try:
        old_age = float(char.age_gy or 0.0)
        char.age_gy = round(old_age + 30.0 / 365.25, 2)
        from ..lifeclock import reset_anchor
        reset_anchor(char, char.age_gy)
    except Exception:
        pass
    _clear_expecting(char)
    await _resolve_pregnancy_causality(session, char, new_gs)
    await family_service.refresh_household_ages(session, char.household_id, new_gs, char.id)
    child = result.get("child") or {}
    if body.locale == "en" and child:
        child["nameEn"] = name_en(child.get("name", ""))
        result["message"] = "A child is born: {}. Thirty days pass in the household.".format(child["nameEn"])
    await _record_family(
        session, char, code="family.birth", gs=new_gs,
        zh="孩子{}出生了。生产之后，家中日子自动过去了三十日；再抬头，院里的光景已经换了。".format(child.get("name") or ""),
        en="Your child {} was born; thirty days pass in the household.".format(child.get("name", "")),
        severity=0.8, due_in_days=60,
        effects={"memory": "你有了孩子。", "status": "has_child"},
    )
    await session.commit()
    return {**result, "timeSkipDays": 30, "worldClock": _clock(new_gs)}


@router.get("/v1/family/estate")
async def estate(
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return {"estate": await family_service.estate_summary(session, char)}


@router.post("/v1/family/split")
async def split(
    body: FamilyActionIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.split_household(session, char, gs)
    except ValueError as exc:
        if str(exc) == "TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="年幼，尚不能分家（十八岁后可行）")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法分家：{}".format(exc))
    if body.locale == "en":
        result["message"] = "You establish a separate household with your share of the estate."
    await _record_family(session, char, code="family.split", gs=gs, zh="你另立一户，家产与亲缘关系都随之改变。", en="You established a separate household; estate and kin ties changed.", severity=0.65, due_in_days=30, effects={"memory": "你分了家。"})
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}


@router.post("/v1/family/meeting")
async def family_meeting(
    body: MeetingIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.meeting(session, char, body.topic, gs)
    except ValueError as exc:
        if str(exc) == "TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="年幼，尚不能主持族议（十六岁后可行）")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法族议：{}".format(exc))
    echo = await family_service.clan_echo(session, char)
    if body.locale == "en":
        result["verdict"] = "The clan elders have spoken."
    await _record_family(session, char, code="family.meeting", gs=gs, zh="族议：{}。你的立场被族中记住。".format(body.topic), en="Clan meeting on {}; your stance was remembered.".format(body.topic), severity=0.35, due_in_days=14)
    await session.commit()
    return {**result, "worldClock": clock_labels(gs), "clanEcho": echo}


@router.get("/v1/family/marriage_candidates")
async def marriage_candidates(
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        candidates = await family_service.list_marriage_candidates(session, char, gs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法议婚：{}".format(exc))
    echo = await family_service.marriage_echo(session, char)
    await session.commit()
    note = "里中近日风声不好，来说亲的人少了。" if echo < -0.1 else ("里中近日有人夸你家家风，媒人来得勤。" if echo > 0.1 else "")
    return {"candidates": candidates, "echoNote": note, "marriageEcho": echo}


@router.get("/v1/family/timeline")
async def family_timeline(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    from sqlalchemy import select

    members = list(
        (
            await session.execute(
                select(models.Character).where(models.Character.household_id == char.household_id)
            )
        )
        .scalars()
        .all()
    ) if char.household_id else [char]
    ids = [m.id for m in members]
    rows = list(
        (
            await session.execute(
                select(models.ChronicleEntry)
                .where(models.ChronicleEntry.character_id.in_(ids))
                .order_by(models.ChronicleEntry.created_at.desc())
                .limit(50)
            )
        )
        .scalars()
        .all()
    ) if ids else []
    return {"entries": [{"id": r.id, "characterId": r.character_id, "title": r.title, "body": r.body, "gameYear": r.game_year} for r in rows]}


@router.post("/v1/family/propose")
async def propose(
    body: ProposeIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    if not body.viaMatchmaker:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="提亲须经媒妁：请由长辈请媒说合，不可自行登门提亲。" if body.locale == "zh" else "Marriage must be arranged through a matchmaker and elders; you may not propose directly.",
        )
    from .. import protocol as social_protocol

    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canMarry"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("marriage", "尚未到议婚年龄。"))
    try:
        result = await family_service.propose_marriage(session, char, body.targetCharacterId, gs)
    except ValueError as exc:
        code = str(exc)
        mapping = {
            "SELF": "不能向自己提亲",
            "NO_TARGET": "对方不存在或已不在世",
            "NPC_TARGET": "此人不是真实玩家（NPC 由托媒处理）",
            "TARGET_MARRIED": "对方已有婚配",
            "ALREADY_MARRIED": "你已有婚配",
            "SAME_GENDER": "此世礼法不许（P2 再议）",
            "SAME_SURNAME": "同姓不婚（04 章硬禁）",
            "CLOSE_KIN": "五服之内，不可为婚",
            "PENDING": "已有待答复的提亲",
            "MY_TOO_YOUNG": "你年幼，尚不能提亲（十五岁后可行）",
            "TARGET_TOO_YOUNG": "对方年幼，尚不能议婚",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(code, "无法提亲：{}".format(code)))
    if body.locale == "en":
        result["message"] = "A proposal has been sent."
    await _record_family(session, char, code="family.propose", gs=gs, zh="你请媒向{}提亲，婚事进入两家之间。".format(body.targetCharacterId), en="A marriage proposal was sent.", severity=0.55, due_in_days=20, effects={"memory": "你请媒提亲。"})
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}


@router.get("/v1/family/proposals")
async def proposals(
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return {"proposals": await family_service.incoming_proposals(session, char)}


@router.post("/v1/family/proposals/{proposal_id}/respond")
async def respond(
    proposal_id: str,
    body: ProposalRespondIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.respond_proposal(session, char, proposal_id, body.accept, gs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法答复：{}".format(exc))
    if body.locale == "en":
        result["message"] = "The proposal is accepted." if body.accept else "The proposal is declined."
    await _record_family(session, char, code="family.proposal.respond", gs=gs, zh="你{}了一门提亲。".format("应允" if body.accept else "回绝"), en="You {} a marriage proposal.".format("accepted" if body.accept else "declined"), severity=0.6 if body.accept else 0.25, due_in_days=30 if body.accept else None, effects={"memory": "一门提亲有了答复。"})
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}


@router.get("/v1/family/alliances")
async def alliances(
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return {"alliances": await family_service.list_alliances(session, char)}


@router.post("/v1/family/alliances/{alliance_id}/break")
async def break_alliance(
    alliance_id: str,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.break_alliance(session, char, alliance_id, gs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法解盟：{}".format(exc))
    await _record_family(session, char, code="family.alliance.break", gs=gs, zh="你解除了与一族的盟约；两族关系自此改变。", en="You broke a clan alliance.", severity=0.7, due_in_days=10, effects={"memory": "盟约断了。"})
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}


@router.post("/v1/family/gift")
async def gift(
    body: GiftIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.gift_bei(session, char, body.targetCharacterId, float(body.amountBei), gs)
    except ValueError as exc:
        if str(exc) == "TARGET_REMOTE":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="对方不在当前地点，不能直接赠贝；可先写信约定。")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法赠予：{}".format(exc))
    await _record_family(session, char, code="family.gift", gs=gs, zh="你赠出{}贝。这份人情会被记住。".format(body.amountBei), en="You gave {} bei; the favor will be remembered.".format(body.amountBei), severity=0.25, due_in_days=7, effects={"memory": "你赠出过一份人情。"})
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}


@router.post("/v1/family/zong/meeting")
async def zong_meeting(
    body: MeetingIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.zong_meeting(session, char, body.topic, gs, body.decision)
    except ValueError as exc:
        code = str(exc)
        if code == "NEED_TWO_PLAYERS":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="需至少两名真实玩家同宗才能开族会")
        if code == "TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="年幼，尚不能主持族会（十八岁后可行）")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法开族会：{}".format(code))
    if body.locale == "en":
        result["verdict"] = (
            "The clan elders permit the division of the household."
            if body.decision == "split"
            else "The clan elders arrange the marriage."
            if body.decision == "arrange"
            else "The clan elders have spoken."
        )
    await _record_family(session, char, code="family.zong.meeting", gs=gs, zh="族会：{}。你在族中的位置发生了变化。".format(body.topic), en="Clan meeting on {}.".format(body.topic), severity=0.5, due_in_days=20)
    await _bump_thread(session, char, "renown", gs, 2)
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}


@router.post("/v1/family/adopt")
async def adopt(
    body: FamilyActionIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    try:
        result = await family_service.adopt_child(session, char, gs)
    except ValueError as exc:
        code = str(exc)
        if code == "HAS_CHILD":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="已有亲生子女，不可再行过继")
        if code == "TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="年幼，尚不能过继（二十岁后可行）")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法过继：{}".format(code))
    if body.locale == "en" and result.get("child"):
        result["child"]["nameEn"] = name_en(result["child"].get("name", ""))
        result["message"] = "{} is adopted into your line.".format(result["child"]["nameEn"])
    child = result.get("child") or {}
    await _record_family(session, char, code="family.adopt", gs=gs, zh="你过继了{}，香火与家产从此有了新的承继。".format(child.get("name") or ""), en="You adopted {}.".format(child.get("name") or ""), severity=0.7, due_in_days=60, effects={"memory": "你过继了子女。", "status": "has_heir"})
    await _bump_thread(session, char, "bond", gs, 2)
    await session.commit()
    return {**result, "worldClock": clock_labels(gs)}
