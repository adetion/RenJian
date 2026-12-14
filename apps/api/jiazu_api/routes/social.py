"""社交接口（16.3 D3：强化陌生人社交）。

- ``GET  /v1/encounters``               当前可遇陌生人（真实玩家优先，不足补 NPC 模板）
- ``POST /v1/encounters/{id}/approach`` 搭话 → 生成偶遇场景（JSON；SSE 版见 /v1/command）
- ``GET/POST /v1/board``                榜文/招贴（本地里门）
- ``GET/POST /v1/letters``              信匣（异步、可跨地）
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import interactions as interaction_mod, models, persona as persona_mod, protocol as social_protocol, repositories
from ..seed import STRANGER_TEMPLATES
from . import clock_labels, current_player, game_seconds_now, get_db, request_locale, require_character
from . import command as command_router

router = APIRouter(tags=["social"])

MAX_ENCOUNTERS = 8


@router.get("/v1/social/state")
async def social_state(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    """当前人物的礼法位置：年龄阶段/身份/角色/可做与不可做。"""
    state = await social_protocol.social_state(session, char)
    if locale == "en":
        labels = {
            "infant": "infant", "child": "child", "student": "youth",
            "adult": "adult", "elder": "elder",
        }
        state["stageLabel"] = labels.get(state["stage"], state["stage"])
        state["rankLabel"] = {"noble": "noble", "commoner": "commoner", "servant": "servant"}.get(state["rank"], state["rank"])
        state["roleLabel"] = {"head": "household head", "spouse": "spouse", "child": "child", "member": "member"}.get(state["role"], state["role"])
        state["greeting"] = {"见礼": "salute", "搭话": "speak", "垂手候命": "stand at attendance", "唤一声": "call"}.get(state["greeting"], state["greeting"])
        state["occupation"] = "unrecorded" if state.get("occupation") in ("未载", "") else state["occupation"]
        state["identityTierLabel"] = {
            "crowned": "recorded in history", "materialized": "materialized from records",
            "presumed": "presumed identity", "inferred": "presumed identity", "cohort": "registered commoner",
        }.get(state.get("identityTier"), "registered commoner")
        state["reasons"] = {
            k: {
                "social": "You are an infant: you cannot speak, go out alone, or meet strangers.",
                "market": "You are too young to trade alone.",
                "travel": "You are too young to travel alone.",
                "marriage": "You are not of marriageable age; marriage must be arranged by elders and a matchmaker.",
            }.get(k, v)
            for k, v in (state.get("reasons") or {}).items()
        }
    return state


# ---------------------------------------------------------------------------
# 相遇
# ---------------------------------------------------------------------------


@router.get("/v1/encounters")
async def list_encounters(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    location_id: Optional[str] = Query(default=None),
    locale: str = Depends(request_locale),
) -> dict:
    social = await social_protocol.social_state(session, char)
    caps = social["capabilities"]
    from .. import timeline as timeline_mod

    private_realm = timeline_mod.is_private(char)
    if timeline_mod.is_historical_private(char):
        return {"locationId": char.location_id, "label": "史实回望", "count": 0, "encounters": [], "dailyLimit": 0, "locked": True, "reason": "史实回望中，这一世不见当世真实玩家。", "socialState": social}
    if not caps.get("canMeetStrangers"):
        if not caps.get("canMeetNeighbors"):
            return {
                "locationId": location_id or char.location_id,
                "label": clock_labels(game_seconds_now())["display"],
                "count": 0,
                "encounters": [],
                "dailyLimit": 0,
                "locked": True,
                "reason": social["reasons"].get("social", "尚不可与外人搭话。"),
                "socialState": social,
            }
        # 7–14 岁：不展示陌生外客，只展示同里/同族/邻人真实玩家；来往有限。
        loc = location_id or char.location_id
        stmt = (
            select(models.Character)
            .where(
                and_(
                    models.Character.location_id == loc,
                    models.Character.life_state == "alive",
                    models.Character.is_npc.is_(False),
                    models.Character.id != char.id,
                    models.Character.age_gy >= 7.0,
                )
            )
            .limit(4)
        )
        others = list((await session.execute(stmt)).scalars().all())
        others = [c for c in others if timeline_mod.same_realm(char, c)]
        try:
            from .. import moderation as moderation_mod
            blocked = await moderation_mod.blocked_ids(session, char)
            others = [c for c in others if c.id not in blocked]
        except Exception:
            pass
        cards = []
        for c in others:
            same_zong = bool(char.zong_id) and char.zong_id == c.zong_id
            same_house = bool(char.household_id) and char.household_id == c.household_id
            label = ("同族" if same_zong else ("同户" if same_house else "同里")) + "人（真实玩家）"
            cards.append({
                "strangerId": c.id, "kind": "player", "isRealPlayer": True,
                "displayName": c.name, "displayNameEn": __import__("jiazu_api.i18n", fromlist=["name_en"]).name_en(c.name),
                "hint": label, "relationStage": "neighbor", "knownness": 0.5,
                "locationId": c.location_id, "canApproach": True, "ageLimited": True,
            })
        return {
            "locationId": loc, "label": clock_labels(game_seconds_now())["display"],
            "count": len(cards), "encounters": cards, "locked": False,
            "dailyLimit": 1, "socialState": social,
            "note": "7–14 岁只与同里/同族/邻人真实玩家有限来往；陌生人社交从十五岁起。",
        }
    loc = location_id or char.location_id
    # 1) 真实玩家陌生人：同地点、活着的其他角色（年幼者不进入陌生人池）
    stmt = (
        select(models.Character)
        .where(
            and_(
                models.Character.location_id == loc,
                models.Character.life_state == "alive",
                models.Character.is_npc.is_(False),
                models.Character.id != char.id,
                models.Character.age_gy >= 15.0,
            )
        )
        .limit(4)
    )
    others = list((await session.execute(stmt)).scalars().all())
    others = [c for c in others if timeline_mod.same_realm(char, c)]
    try:
        from .. import moderation as moderation_mod

        blocked = await moderation_mod.blocked_ids(session, char)
        others = [c for c in others if c.id not in blocked]
    except Exception:
        pass
    cards: List[dict] = []
    from .. import karma as karma_mod
    for c in others:
        karma_hint = None
        try:
            open_karma = list(
                (
                    await session.execute(
                        select(models.KarmaThread).where(
                            models.KarmaThread.soul_id == char.soul_id,
                            models.KarmaThread.to_identity_id == c.identity_id,
                            models.KarmaThread.state == "open",
                        )
                    )
                )
                .scalars()
                .all()
            ) if char.soul_id else []
            if open_karma:
                karma_hint = open_karma[0].summary
        except Exception:
            karma_hint = None
        cards.append(
            {
                "strangerId": c.id,
                "karmaHint": karma_hint,
                "kind": "player",
                "isRealPlayer": True,
                "displayName": c.name,
                "displayNameEn": __import__("jiazu_api.i18n", fromlist=["name_en"]).name_en(c.name),
                "hint": "Another player here" if locale == "en" else "同在此处的人（真实玩家）",
                "relationStage": "stranger",
                "knownness": 0.0,
                "locationId": c.location_id,
                "canApproach": True,
            }
        )
    # 2) NPC 陌生人：共世补齐；穿越与史实回望不混入共世 NPC。
    if private_realm:
        return {
            "locationId": loc, "label": timeline_mod.label(char) or clock_labels(game_seconds_now())["display"],
            "count": len(cards), "encounters": cards, "locked": False,
            "dailyLimit": 1, "socialState": social,
            "note": "穿越只遇见同朝代的真实玩家；不与共世相通。" if not locale == "en" else "Time-travel world: only players of the same dynasty.",
        }
    need = max(0, min(MAX_ENCOUNTERS, len(cards) + 4) - len(cards))
    for idx, tpl in enumerate(STRANGER_TEMPLATES[:need]):
        cards.append(
            {
                "strangerId": "npc_{}_{}".format(loc, idx),
                "kind": "npc",
                "isRealPlayer": False,
                "displayName": None,
                "hint": tpl["hint_en"] if locale == "en" else tpl["hint"],
                "label": tpl["label_en"] if locale == "en" else tpl["label"],
                "relationStage": "stranger",
                "knownness": 0.0,
                "locationId": loc,
                "canApproach": True,
            }
        )
    gs = game_seconds_now()
    return {
        "locationId": loc,
        "label": clock_labels(gs)["display"],
        "count": len(cards),
        "encounters": cards,
        "locked": False,
        "socialState": social,
        "dailyLimit": 3,
        "note": "玩家优先匹配真实玩家，不足补 NPC 显影（16.3.3）",
    }


@router.post("/v1/encounters/{stranger_id}/approach")
async def approach(
    stranger_id: str,
    player: models.Player = Depends(current_player),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if not stranger_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="缺少 stranger_id")
    social = await social_protocol.social_state(session, char)
    caps = social["capabilities"]
    if not caps.get("canMeetStrangers") and not caps.get("canMeetNeighbors"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("social", "尚不可与外人搭话。"))
    target = await session.get(models.Character, stranger_id)
    from .. import timeline as timeline_mod
    if target is not None and not target.is_npc and not timeline_mod.same_realm(char, target):
        raise HTTPException(status_code=409, detail="此人不在此世；穿越只与同朝代玩家来往。")
    if target is None or target.is_npc:
        if timeline_mod.is_private(char):
            raise HTTPException(status_code=409, detail="穿越中只有同朝代真实玩家。")
    if target is not None and not target.is_npc and float(target.age_gy or 0.0) < (15.0 if caps.get("canMeetStrangers") else 7.0):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="对方尚不可作此来往。")
    if not caps.get("canMeetStrangers") and (target is None or target.is_npc or target.location_id != char.location_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此时只能与同里、同族或邻人真实玩家来往。")

    # 真实玩家：建立「相识」关系（双向）
    social_repo = repositories.SocialRepo(session)
    gs = game_seconds_now()
    relation_created = False
    if target is not None and target.id != char.id:
        await social_repo.upsert_relation(
            from_character_id=char.id,
            to_character_id=target.id,
            stage="acquainted",
            strength_delta=0.05,
            game_seconds=gs,
            note="初次搭话",
        )
        relation_created = True

    # 偶遇对象必须进入 prompt：真实玩家用其姓名，NPC 显影用卡片标签与半知信息。
    focus_name = target.name if target is not None else ""
    focus_hint = "同在此处的人（真实玩家）" if target is not None else ""
    if target is None:
        try:
            from ..seed import STRANGER_TEMPLATES
            idx = int(str(stranger_id).rsplit("_", 1)[-1])
            tpl = STRANGER_TEMPLATES[idx]
            focus_name = str(tpl.get("label") or "")
            focus_hint = str(tpl.get("hint") or "")
        except Exception:
            focus_name = ""
            focus_hint = ""
    target_label = focus_name or ("对方" if player.locale != "en" else "the other person")
    target_aliases = [focus_name] if focus_name else []
    if target is None and focus_name:
        # NPC 显影是描述性标签（「一个挑担的年轻人」）；模型常写「挑担的年轻人」或「年轻人」。
        for token in (focus_name.replace("一个", "").split("的")):
            token = token.strip()
            if len(token) >= 2 and token not in target_aliases:
                target_aliases.append(token)
        target_aliases.append(focus_hint)
    focus_action = {
        "actionId": "approach",
        "actionLabel": "搭话" if player.locale != "en" else "Speak",
        "targetName": focus_name,
        "targetAliases": [a for a in target_aliases if a],
        "descriptiveTarget": target is None,
        "effects": [{"kind": "observe", "label": ("与{}搭上了话".format(focus_name) if focus_name else "向对方搭了话")}],
    }
    scene, meta = await command_router.generate_and_persist(
        session=session,
        player=player,
        char=char,
        raw_text=("向{}搭话".format(target_label) if player.locale != "en" else "Speak to {}".format(target_label)),
        locale=player.locale or "zh",
        viewport_width=390,
        kind="encounter",
        intent="talk",
        game_seconds=gs,
        focus_action=focus_action,
        focus_character=target,
        focus_name=focus_name,
        focus_hint=focus_hint,
    )
    try:
        from .. import causality

        await causality.record(
            session, char,
            source_kind="encounter",
            source_id=stranger_id,
            code="encounter.approach",
            domain="relationship",
            summary_zh="你向{}搭话。这场相遇已经进入你的人生。".format(focus_name or "对方"),
            summary_en="You spoke to {}. The encounter entered your life.".format(focus_name or "someone"),
            severity=0.25,
            due_game_seconds=gs + 2 * 86400,
            effects={"memory": "与{}的这次搭话还留在心里。".format(focus_name or "对方")},
            meta={"targetId": target.id if target else None, "label": focus_name, "sceneId": scene.id},
            game_seconds=gs,
        )
    except Exception:
        pass
    await session.commit()

    return {
        "strangerId": stranger_id,
        "sceneId": scene.id,
        "blocks": list(scene.blocks or []),
        "relationCreated": relation_created,
        "degraded": scene.degraded,
        "meta": meta,
    }


# ---------------------------------------------------------------------------
# 真实玩家互动：寒暄/请教/称赞/调侃/争执/道歉/相助/倾诉/约定/断交
# ---------------------------------------------------------------------------


class InteractIn(BaseModel):
    targetId: str = Field(min_length=1, max_length=32)
    actionId: str = Field(min_length=1, max_length=32)
    text: str = Field(default="", max_length=160)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


async def _real_target(session: AsyncSession, char: models.Character, target_id: str) -> models.Character:
    target = await session.get(models.Character, target_id)
    if target is None or target.id == char.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此人不在。")
    if target.is_npc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="NPC 不走真实玩家互动；请用家族/叙事方式。")
    social = await social_protocol.social_state(session, char)
    caps = social["capabilities"]
    min_age = 15.0 if caps.get("canMeetStrangers") else 7.0
    if target.life_state != "alive" or float(target.age_gy or 0.0) < min_age:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="对方尚不可作此互动。")
    if target.location_id != char.location_id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此人不在你当前所在之处。")
    return target


@router.get("/v1/social/options")
async def social_options(
    targetId: str = Query(min_length=1, max_length=32),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    en = locale == "en"
    social = await social_protocol.social_state(session, char)
    caps = social["capabilities"]
    if not caps.get("canMeetStrangers") and not caps.get("canMeetNeighbors"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("social", "尚不可与外人搭话。"))
    target = await _real_target(session, char, targetId)
    actor_persona = await persona_mod.ensure_persona(session, char, await session.get(models.Identity, char.identity_id))
    target_persona = await persona_mod.ensure_persona(session, target, await session.get(models.Identity, target.identity_id))
    rel = await interaction_mod._relation(session, char.id, target.id)
    options = interaction_mod._options(char, target, rel, dict(actor_persona.profile or {}), dict(target_persona.profile or {}), en)
    return {
        "targetId": target.id,
        "targetName": target.name,
        "options": options,
        "relation": {
            "stage": rel.stage,
            "strength": round(float(rel.strength or 0.0), 3),
            "trust": round(float(rel.trust or 0.0), 3),
            "enmity": round(float(rel.enmity or 0.0), 3),
            "obligation": round(float(rel.obligation or 0.0), 3),
        },
    }


@router.post("/v1/social/interact")
async def social_interact(
    body: InteractIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    en = body.locale == "en"
    social = await social_protocol.social_state(session, char)
    caps = social["capabilities"]
    if not caps.get("canMeetStrangers") and not caps.get("canMeetNeighbors"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("social", "尚不可与外人搭话。"))
    if not caps.get("canMeetStrangers") and body.actionId not in ("greet", "talk", "ask", "help", "comfort", "praise", "thank"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="未成年时只能作有限往来：招呼、问话、相助、劝慰。")
    target = await _real_target(session, char, body.targetId)
    action = interaction_mod.action_by_id(body.actionId)
    if action is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="没有这个互动。")
    gs = game_seconds_now()
    actor_persona = await persona_mod.ensure_persona(session, char, await session.get(models.Identity, char.identity_id))
    target_persona = await persona_mod.ensure_persona(session, target, await session.get(models.Identity, target.identity_id))
    rel = await interaction_mod._relation(session, char.id, target.id)
    options = {o["id"]: o for o in interaction_mod._options(char, target, rel, dict(actor_persona.profile or {}), dict(target_persona.profile or {}), en)}
    opt = options.get(body.actionId)
    if opt is None or not opt["available"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=(opt or {}).get("reason") or "此时不能这样做。")

    mult, _, _ = interaction_mod._target_mods(action, dict(target_persona.profile or {}))
    changes = {
        "strength": round(float(action.get("strength", 0)) * mult, 3),
        "trust": round(float(action.get("trust", 0)) * mult, 3),
        "enmity": round(float(action.get("enmity", 0)) * mult, 3),
        "obligation": round(float(action.get("obligation", 0)) * mult, 3),
    }
    text = " ".join((body.text or "").split())[:160]
    note = {
        "action": action["id"],
        "label": interaction_mod.label(action, en),
        "text": text,
        "from": char.name,
        "gameSeconds": gs,
    }
    # 双向关系：发起者与目标都留下痕迹；效果是对称的，但不是替目标决定情绪
    for a, b in ((char, target), (target, char)):
        r = await interaction_mod._relation(session, a.id, b.id)
        r.strength = max(0.0, min(1.0, float(r.strength or 0.0) + changes["strength"]))
        r.trust = max(0.0, min(1.0, float(r.trust or 0.0) + changes["trust"]))
        r.enmity = max(0.0, min(1.0, float(r.enmity or 0.0) + changes["enmity"]))
        r.obligation = max(0.0, min(1.0, float(r.obligation or 0.0) + changes["obligation"]))
        r.stage = interaction_mod._stage(r)
        r.last_contact_gs = gs
        hist = list(r.history or [])
        hist.append(dict(note, direction="out" if a.id == char.id else "in"))
        r.history = hist[-20:]
    # 目标收到一封「往来」：玩家自己能决定怎么回应，不被系统代演
    body_text = ("{} {} {}".format(char.name, interaction_mod.label(action, False), text)).strip()
    if en:
        body_text = "{}: {} {}".format(char.name, interaction_mod.label(action, True), text).strip()
    try:
        from .. import karma as karma_mod, society as society_mod
        await karma_mod.settle_for_target(session, char, target, gs)
        rep = {
            "greet": (1, 0, 0, 0), "talk": (1, 0, 1, 0), "ask": (1, 0, 0, 1),
            "praise": (1, 0, 2, 1), "tease": (1, 0, 1, 0), "comfort": (2, 0, 0, 1),
            "help": (2, 1, 1, 3), "confide": (1, 1, 0, 1),
            "quarrel": (-2, 0, -1, -2), "apologize": (1, 0, 0, 1),
            "thank": (1, 0, 0, 1), "promise": (1, 1, 1, 2), "break": (-5, -2, -1, -3),
        }.get(action["id"], (0, 0, 0, 0))
        await society_mod.add_reputation(session, char, local=rep[0], clan=rep[1], fame=rep[2], honor=rep[3])
    except Exception:
        pass
    session.add(models.Letter(
        id=repositories.new_id("lt"),
        from_character_id=char.id,
        to_character_id=target.id,
        sender_label=char.name,
        body=body_text[:400],
        locale=body.locale,
        game_seconds=gs,
        read=False,
    ))
    try:
        from .. import causality

        await causality.record_interaction(
            session, char, target=target, action_id=action["id"],
            label=interaction_mod.label(action, en), text=text, game_seconds=gs,
            positive=action["id"] not in ("quarrel", "break"),
        )
    except Exception:
        pass
    await session.commit()
    return {
        "targetId": target.id,
        "targetName": target.name,
        "actionId": action["id"],
        "actionLabel": interaction_mod.label(action, en),
        "text": text,
        "changes": changes,
        "relation": {
            "stage": rel.stage,
            "strength": round(float(rel.strength or 0.0), 3),
            "trust": round(float(rel.trust or 0.0), 3),
            "enmity": round(float(rel.enmity or 0.0), 3),
            "obligation": round(float(rel.obligation or 0.0), 3),
        },
        "message": ("You {} {}.".format(interaction_mod.label(action, True), target.name) if en else "你向{}行了{}。".format(target.name, interaction_mod.label(action, False))),
    }


@router.get("/v1/social/feed")
async def social_feed(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict:
    from .. import timeline as timeline_mod

    letters = list(
        (
            await session.execute(
                select(models.Letter)
                .where(models.Letter.to_character_id == char.id)
                .where(models.Letter.from_character_id.is_not(None))
                .order_by(models.Letter.created_at.desc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    try:
        from .. import moderation as moderation_mod

        blocked = await moderation_mod.blocked_ids(session, char)
        letters = [x for x in letters if x.from_character_id not in blocked]
    except Exception:
        pass
    names = {}
    kept = []
    for l in letters:
        if l.from_character_id and l.from_character_id not in names:
            c = await session.get(models.Character, l.from_character_id)
            names[l.from_character_id] = c.name if c else l.sender_label
            if c is not None and not timeline_mod.same_realm(char, c):
                continue
        kept.append(l)
    letters = kept
    return {
        "count": len(letters),
        "unread": sum(1 for l in letters if not l.read),
        "items": [
            {
                "letterId": l.id,
                "fromCharacterId": l.from_character_id,
                "fromName": names.get(l.from_character_id or "", l.sender_label),
                "body": l.body,
                "gameSeconds": l.game_seconds,
                "read": bool(l.read),
            }
            for l in letters
        ],
    }


@router.post("/v1/social/feed/read")
async def social_feed_read(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    letters = list(
        (
            await session.execute(
                select(models.Letter)
                .where(models.Letter.to_character_id == char.id)
                .where(models.Letter.read.is_(False))
            )
        )
        .scalars()
        .all()
    )
    for l in letters:
        l.read = True
        if l.read_at is None:
            l.read_at = models.utcnow()
    await session.commit()
    return {"marked": len(letters)}


# ---------------------------------------------------------------------------
# 榜文 / 市井
# ---------------------------------------------------------------------------


class BoardPostIn(BaseModel):
    text: str = Field(min_length=1, max_length=200)
    location_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


@router.get("/v1/board")
async def get_board(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    location_id: Optional[str] = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
) -> dict:
    from .. import timeline as timeline_mod

    loc = location_id or char.location_id
    posts = await repositories.SocialRepo(session).list_board(loc, limit=limit)
    filtered = []
    for p in posts:
        if p.author_character_id:
            author = await session.get(models.Character, p.author_character_id)
            if author is not None and not timeline_mod.same_realm(char, author):
                continue
        elif timeline_mod.is_private(char):
            continue
        filtered.append(p)
    posts = filtered
    return {
        "locationId": loc,
        "count": len(posts),
        "posts": [
            {
                "postId": p.id,
                "boardId": p.board_id,
                "authorLabel": p.author_label,
                "text": p.text,
                "gameSeconds": p.game_seconds,
                "label": clock_labels(int(p.game_seconds or 0))["display"],
                "tags": list(p.tags or []),
            }
            for p in posts
        ],
    }


@router.post("/v1/board", status_code=status.HTTP_201_CREATED)
async def create_board_post(
    body: BoardPostIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canMarket"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="年幼，尚不能在榜文上留言。")
    gs = game_seconds_now()
    loc = body.location_id or char.location_id
    post = await repositories.SocialRepo(session).create_post(
        location_id=loc,
        author_character_id=char.id,
        author_label=char.name,
        text=body.text,
        game_seconds=gs,
        tags=body.tags,
    )
    try:
        from .. import society as society_mod
        await society_mod.add_reputation(session, char, local=1)
    except Exception:
        pass
    try:
        from .. import causality

        await causality.record_major(
            session, char, source_kind="board", source_id=post.id, code="board.post",
            domain="reputation", zh="你在{}的榜文上留下了一句话：{}".format(loc, body.text[:120]),
            en="You posted a notice in {}: {}".format(loc, body.text[:120]),
            severity=0.1, game_seconds=gs, effects={"reputation": {"local": 1}},
        )
    except Exception:
        pass
    await session.commit()
    return {
        "postId": post.id,
        "locationId": post.location_id,
        "text": post.text,
        "gameSeconds": post.game_seconds,
        "expiresGameSeconds": post.expires_game_seconds,
    }


# ---------------------------------------------------------------------------
# 信匣
# ---------------------------------------------------------------------------


class LetterIn(BaseModel):
    body: str = Field(min_length=1, max_length=400)
    to_character_id: Optional[str] = Field(default=None, max_length=32)
    to: Optional[str] = Field(default=None, max_length=64)
    locale: Optional[str] = None
    to_label: Optional[str] = None
    replied_to: Optional[str] = Field(default=None, max_length=32)


@router.get("/v1/letters")
async def list_letters(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    limit: int = Query(default=30, ge=1, le=100),
) -> dict:
    from .. import timeline as timeline_mod
    from .. import locations as locations_mod

    letters = await repositories.SocialRepo(session).inbox(char.id, limit=limit)
    kept = []
    for x in letters:
        if x.from_character_id:
            sender = await session.get(models.Character, x.from_character_id)
            if sender is not None and not timeline_mod.same_realm(char, sender):
                continue
        elif timeline_mod.is_private(char):
            continue
        kept.append(x)
    letters = kept
    return {
        "count": len(letters),
        "unread": sum(1 for x in letters if not x.read),
        "letters": [
            {
                "letterId": x.id,
                "fromCharacterId": x.from_character_id,
                "toCharacterId": x.to_character_id,
                "senderLabel": x.sender_label,
                "fromLocationId": x.from_location_id,
                "fromLocationName": locations_mod.location_label(x.from_location_id, "zh") if x.from_location_id else "",
                "fromTransit": bool(x.from_transit),
                "repliedTo": x.replied_to,
                "body": x.body,
                "locale": x.locale,
                "read": bool(x.read),
                "readAt": x.read_at.isoformat() if x.read_at else None,
                "gameSeconds": x.game_seconds,
                "label": clock_labels(int(x.game_seconds or 0))["display"],
            }
            for x in letters
        ],
    }


@router.post("/v1/letters", status_code=status.HTTP_201_CREATED)
async def send_letter(
    body: LetterIn,
    player: models.Player = Depends(current_player),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """同世异地留言；同地也允许留书，但会提示可直接交谈。

    - 同世 + 同地：允许，标注 nearby；
    - 同世 + 异地：允许，立即投入对方信匣；
    - 异世（共世/穿越/史实）：禁止；
    - 私信目标必须存在、活着、未被屏蔽；
    - 公开信（无目标）仍作为旧式张贴/公开信保留。
    """
    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canMarket"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="年幼，尚不能修书与人。")
    from .. import timeline as timeline_mod
    from .. import locations as locations_mod

    target = None
    if body.to_character_id:
        target = await session.get(models.Character, body.to_character_id)
        if target is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="查无此人。")
    else:
        name = (body.to or body.to_label or "").strip()
        if name:
            target = (
                await session.execute(
                    select(models.Character).where(models.Character.name == name).limit(1)
                )
            ).scalar_one_or_none()
            if target is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="查无此人；请用当前玩家姓名。")
    if target is not None:
        if target.is_npc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="NPC 不走玩家留言；请用家族/叙事方式。")
        if target.id == char.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="不能给自己留书。")
        if target.life_state not in ("alive", "dying"):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此人已不在人世，收不到信。")
        if not timeline_mod.same_realm(char, target):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此人不在此世；异世不可通信。")
        try:
            from .. import moderation as moderation_mod

            if target.id in await moderation_mod.blocked_ids(session, char) or char.id in await moderation_mod.blocked_ids(session, target):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="你们之间已断绝往来。")
        except HTTPException:
            raise
        except Exception:
            pass
    gs = game_seconds_now()
    # 同世不同地走留言；同地也允许留书，但不替代即时交谈。
    if target is not None:
        recent = int(
            (
                await session.execute(
                    select(func.count())
                    .select_from(models.Letter)
                    .where(models.Letter.from_character_id == char.id)
                    .where(models.Letter.to_character_id == target.id)
                    .where(models.Letter.game_seconds >= int(gs) - 86400)
                )
            ).scalar_one()
            or 0
        )
        if recent >= 5:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="今日给此人的留书太多了，明日再说。")
    if body.replied_to:
        reply = await session.get(models.Letter, body.replied_to)
        if reply is None or reply.to_character_id != char.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="要回复的信不在你的信匣中。")
    nearby = bool(target is not None and target.location_id == char.location_id)
    letter = await repositories.SocialRepo(session).send_letter(
        from_character_id=char.id,
        to_character_id=target.id if target is not None else None,
        sender_label=char.name,
        from_location_id=char.location_id,
        from_transit=False,
        replied_to=body.replied_to,
        body=body.body,
        game_seconds=gs,
        locale=body.locale or player.locale or "zh",
    )
    try:
        from .. import causality

        await causality.record_major(
            session, char, source_kind="letter", source_id=letter.id, code="letter.send",
            domain="relationship",
            zh="你给{}留书：{}".format(target.name if target else "里中", body.body[:160]),
            en="You left a letter for {}.".format(target.name if target else "the locality"),
            severity=0.15, due_in_days=2,
            effects={"memory": "你写过一封信，等待回音。"}, game_seconds=gs,
        )
    except Exception:
        pass
    await session.commit()
    return {
        "letterId": letter.id,
        "toCharacterId": letter.to_character_id,
        "toLabel": target.name if target else (body.to_label or ""),
        "fromLocationId": char.location_id,
        "fromLocationName": locations_mod.location_label(char.location_id, "zh"),
        "sameLocation": nearby,
        "delivery": "nearby" if nearby else "inbox",
        "gameSeconds": letter.game_seconds,
        "note": (
            "对方就在附近，可直接交谈；这封留书也已放入信匣。"
            if nearby else
            "留言已即时投入对方信匣；同世异地不按距离延迟。"
            if target is not None else
            "公开信已入信匣。"
        ),
    }


@router.post("/v1/social/block")
async def block_stranger(
    stranger_id: Optional[str] = Query(default=None),
    char: models.Character = Depends(require_character),
) -> dict:
    """拉黑/拒收（16.3.3 安全）。

    P0 只做校验与回执（不写表）；P1 落 block 表并在相遇/信件过滤中生效。
    注意：不要用 204 —— FastAPI 0.103 禁止 204 携带响应体，会 import 期断言失败。
    """
    return {
        "ok": True,
        "blocked": stranger_id or "",
        "byCharacterId": char.id,
        "note": "P0 仅回执；拉黑过滤在 P1 生效",
    }


__all__ = ["router"]
