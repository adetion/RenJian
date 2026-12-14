"""P2.1 世界同步帧：多人在同地同时进入同一个场景（最小实现）。

- 创建/加入/说话/拉取/关闭；同一地点才能加入；有截止的游戏时间窗口。
- 消息按游戏秒排序，客户端用 since 轮询；P2.2 再换成 WebSocket 广播。
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, protocol as social_protocol, realtime, repositories
from ..repositories import new_id
from . import (
    character_summary,
    clock_labels,
    current_player,
    current_player_id,
    game_seconds_now,
    get_db,
    require_character,
)

router = APIRouter(tags=["sync"])

WINDOW_GAME_SECONDS = 6 * 3600  # 6 游戏小时（≈2.5 现实分钟）
MAX_MESSAGE_HANZI = 120


class FrameCreateIn(BaseModel):
    kind: str = Field(default="meet", max_length=24)
    title: str = Field(default="同席", max_length=64)
    max_participants: int = Field(default=6, ge=2, le=12)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class SayIn(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_MESSAGE_HANZI)
    locale: str = Field(default="zh", pattern="^(zh|en)$")
    action: Optional[str] = Field(default=None, max_length=16)
    targetCharacterId: Optional[str] = Field(default=None, max_length=32)


async def _frame(session: AsyncSession, frame_id: str) -> models.SyncFrame:
    frame = await session.get(models.SyncFrame, frame_id)
    if frame is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="同席不存在")
    return frame


async def _is_participant(session: AsyncSession, frame_id: str, char_id: str) -> bool:
    row = (
        await session.execute(
            select(models.SyncParticipant).where(
                models.SyncParticipant.frame_id == frame_id,
                models.SyncParticipant.character_id == char_id,
            )
        )
    ).scalar_one_or_none()
    return row is not None


def _scene_text(blocks: List[dict]) -> str:
    parts: List[str] = []
    for b in blocks[:4]:
        time_label = b.get("time_label")
        place_label = b.get("place_label")
        if time_label or place_label:
            parts.append("〔{}·{}〕".format(time_label or "", place_label or ""))
        for p in b.get("body") or []:
            if p.get("text"):
                parts.append(str(p["text"]))
        for d in b.get("dialogue") or []:
            if d.get("text"):
                parts.append("〔{}〕「{}」".format(d.get("speaker", ""), d["text"]))
    return "\n".join(parts)


def _frame_payload(frame: models.SyncFrame, participants: List[models.SyncParticipant], gs: int) -> dict:
    return {
        "frameId": frame.id,
        "kind": frame.kind,
        "title": frame.title,
        "state": frame.state,
        "locationId": frame.location_id,
        "createdByCharacterId": frame.created_by_character_id,
        "createdGameSeconds": frame.created_game_seconds,
        "deadlineGameSeconds": frame.deadline_game_seconds,
        "remainingGameSeconds": max(0, int(frame.deadline_game_seconds) - int(gs)),
        "participants": [
            {"characterId": p.character_id, "name": p.name, "joinedGameSeconds": p.joined_game_seconds}
            for p in participants
        ],
        "sceneText": frame.scene_text,
        "sceneFactHash": frame.scene_fact_hash,
    }


@router.post("/v1/scene/sync")
async def create_frame(
    body: FrameCreateIn,
    player: models.Player = Depends(current_player),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if char.life_state not in ("alive", "dying"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此生已终，不能入席")
    from .. import timeline as timeline_mod

    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canMeetStrangers"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("social", "年幼，不能与外人同席。"))
    gs = game_seconds_now()
    frame = models.SyncFrame(
        id=new_id("sf"),
        location_id=char.location_id,
        kind=body.kind,
        state="open",
        created_by_character_id=char.id,
        created_game_seconds=gs,
        deadline_game_seconds=gs + WINDOW_GAME_SECONDS,
        max_participants=body.max_participants,
        title=body.title,
    )
    session.add(frame)
    creator_participant = models.SyncParticipant(
        id=new_id("sp"),
        frame_id=frame.id,
        character_id=char.id,
        name=char.name,
        joined_game_seconds=gs,
    )
    session.add(creator_participant)
    session.add(
        models.SyncMessage(
            id=new_id("sm"),
            frame_id=frame.id,
            character_id=char.id,
            name="",
            text="{}在此设席：「{}」。".format(char.name, body.title),
            game_seconds=gs,
        )
    )
    try:
        from .. import causality
        await causality.record_major(
            session, char, source_kind="sync", source_id=frame.id, code="sync.create",
            domain="relationship", zh="你在{}设下同席「{}」，等来客入席。".format(char.location_id, body.title),
            en="You set a table: {}.".format(body.title), severity=0.3,
            due_in_days=2, effects={"memory": "你设过一席。"}, game_seconds=gs,
        )
    except Exception:
        pass
    # P2.2：同席开场由 Narrator 生成（MOCK 时用模板，同样过六道闸门）
    try:
        from . import command as command_router

        scene, meta = await command_router.generate_and_persist(
            session=session,
            player=player,
            char=char,
            raw_text=("设席「{}」，与来客同席".format(body.title) if body.locale != "en" else "Set a table: {}".format(body.title)),
            locale=body.locale,
            viewport_width=390,
            kind="encounter",
            intent="talk",
            game_seconds=gs,
            focus_action={
                "actionId": "sync_open",
                "actionLabel": "设席" if body.locale != "en" else "set a table",
                "selectedText": body.title,
                "targetName": "",
                "effects": [{"kind": "observe", "label": body.title}],
            },
        )
        frame.scene_text = _scene_text(scene.blocks or [])
        frame.scene_fact_hash = (scene.blocks or [{}])[0].get("fact_pack_hash") if scene.blocks else None
    except Exception:  # 叙事失败不得影响设席
        frame.scene_text = "众人各怀心事，席上安静下来。"
    await session.commit()
    await session.refresh(frame)
    return {
        "frame": _frame_payload(frame, [creator_participant], gs),
        "worldClock": clock_labels(gs),
    }


@router.get("/v1/scene/sync")
async def list_frames(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    location_id: Optional[str] = Query(default=None),
) -> dict:
    from .. import timeline as timeline_mod

    gs = game_seconds_now()
    loc = location_id or char.location_id
    rows = list(
        (
            await session.execute(
                select(models.SyncFrame)
                .where(models.SyncFrame.location_id == loc)
                .where(models.SyncFrame.state == "open")
                .where(models.SyncFrame.deadline_game_seconds >= gs)
                .order_by(models.SyncFrame.created_game_seconds.desc())
                .limit(10)
            )
        )
        .scalars()
        .all()
    )
    out = []
    for f in rows:
        creator = await session.get(models.Character, f.created_by_character_id) if f.created_by_character_id else None
        if creator is not None and not timeline_mod.same_realm(char, creator):
            continue
        parts = list(
            (
                await session.execute(
                    select(models.SyncParticipant).where(models.SyncParticipant.frame_id == f.id)
                )
            )
            .scalars()
            .all()
        )
        out.append(_frame_payload(f, parts, gs))
    return {"locationId": loc, "frames": out}


@router.get("/v1/scene/sync/{frame_id}")
async def frame_detail(
    frame_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    from .. import timeline as timeline_mod

    frame = await _frame(session, frame_id)
    creator = await session.get(models.Character, frame.created_by_character_id) if frame.created_by_character_id else None
    if creator is not None and not timeline_mod.same_realm(char, creator):
        raise HTTPException(status_code=403, detail="此席不在此世。")
    if frame.location_id != char.location_id and not await _is_participant(session, frame.id, char.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="不在此地")
    parts = list(
        (
            await session.execute(
                select(models.SyncParticipant).where(models.SyncParticipant.frame_id == frame.id)
            )
        )
        .scalars()
        .all()
    )
    gs = game_seconds_now()
    return {"frame": _frame_payload(frame, parts, gs)}


@router.post("/v1/scene/sync/{frame_id}/join")
async def join_frame(
    frame_id: str,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    from .. import timeline as timeline_mod

    frame = await _frame(session, frame_id)
    creator = await session.get(models.Character, frame.created_by_character_id) if frame.created_by_character_id else None
    if creator is not None and not timeline_mod.same_realm(char, creator):
        raise HTTPException(status_code=403, detail="此席不在此世。")
    gs = game_seconds_now()
    if bool(getattr(char, "is_npc", False)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="NPC 不能作为真实玩家入席")
    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canMeetStrangers"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("social", "年幼，不能与外人同席。"))
    if frame.state != "open" or int(frame.deadline_game_seconds) < gs:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="同席已散")
    if frame.location_id != char.location_id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="不在此地，不能入席")
    if await _is_participant(session, frame.id, char.id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="已在席中")
    count = len(
        list(
            (
                await session.execute(
                    select(models.SyncParticipant).where(models.SyncParticipant.frame_id == frame.id)
                )
            )
            .scalars()
            .all()
        )
    )
    if count >= int(frame.max_participants):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="席已满")
    session.add(
        models.SyncParticipant(
            id=new_id("sp"),
            frame_id=frame.id,
            character_id=char.id,
            name=char.name,
            joined_game_seconds=gs,
        )
    )
    session.add(
        models.SyncMessage(
            id=new_id("sm"),
            frame_id=frame.id,
            character_id=char.id,
            name="",
            text="{}入席。".format(char.name),
            game_seconds=gs,
        )
    )
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="sync", source_id=frame.id, code="sync.join", domain="relationship", zh="你入了{}的同席。席上的人与话会进入你的人生。".format(frame.title), en="You joined a gathering.", severity=0.25, due_in_days=2, effects={"memory": "你入过一席。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {"frameId": frame.id, "joined": True, "worldClock": clock_labels(gs)}


@router.post("/v1/scene/sync/{frame_id}/say")
async def say(
    frame_id: str,
    body: SayIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    frame = await _frame(session, frame_id)
    gs = game_seconds_now()
    if frame.state != "open":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="同席已散")
    if not await _is_participant(session, frame.id, char.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="不在席中，不能说话")
    if body.action:
        try:
            act = await apply_sync_action(
                session,
                frame=frame,
                actor=char,
                action=body.action,
                target_character_id=body.targetCharacterId,
                game_seconds=gs,
                locale=body.locale,
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="无法行此动作：{}".format(exc))
        await session.commit()
        await realtime.publish_room(frame.id, act)
        return {**act, "worldClock": clock_labels(gs)}
    msg = models.SyncMessage(
        id=new_id("sm"),
        frame_id=frame.id,
        character_id=char.id,
        name=char.name,
        text=body.text[:MAX_MESSAGE_HANZI],
        game_seconds=gs,
    )
    session.add(msg)
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="sync", source_id=msg.id, code="sync.say", domain="relationship", zh="你在同席上说了：{}".format(msg.text[:120]), en="You spoke at a gathering.", severity=0.15, due_in_days=1, effects={"memory": "你在席上说过一句话。"}, game_seconds=gs)
    except Exception: pass
    await session.commit()
    return {
        "messageId": msg.id,
        "frameId": frame.id,
        "gameSeconds": gs,
        "text": msg.text,
        "worldClock": clock_labels(gs),
    }


@router.get("/v1/scene/sync/{frame_id}/messages")
async def messages(
    frame_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    since: int = Query(default=0, ge=0),
) -> dict:
    frame = await _frame(session, frame_id)
    if not await _is_participant(session, frame.id, char.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="不在席中，不能查看")
    rows = list(
        (
            await session.execute(
                select(models.SyncMessage)
                .where(models.SyncMessage.frame_id == frame.id)
                .order_by(models.SyncMessage.game_seconds, models.SyncMessage.created_at)
                .limit(200)
            )
        )
        .scalars()
        .all()
    )
    return {
        "frameId": frame.id,
        "state": frame.state,
        "messages": [
            {
                "messageId": m.id,
                "characterId": m.character_id,
                "name": m.name,
                "text": m.text,
                "kind": m.kind,
                "action": m.action,
                "gameSeconds": m.game_seconds,
            }
            for m in rows
        ],
    }


@router.post("/v1/scene/sync/{frame_id}/close")
async def close_frame(
    frame_id: str,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    frame = await _frame(session, frame_id)
    gs = game_seconds_now()
    if frame.state != "open":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="同席已散")
    if frame.created_by_character_id != char.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="只有设席者可以散席")
    frame.state = "closed"
    session.add(
        models.SyncMessage(
            id=new_id("sm"),
            frame_id=frame.id,
            character_id=char.id,
            name="",
            text="席散。",
            game_seconds=gs,
        )
    )
    # 同席散后：非设席者欠设席者一份“同席之谊”，进入人情账。
    try:
        participants = list((await session.execute(select(models.SyncParticipant).where(models.SyncParticipant.frame_id == frame.id))).scalars().all())
        host = await session.get(models.Character, frame.created_by_character_id)
        for p in participants:
            if p.character_id == char.id or host is None:
                continue
            session.add(models.RelationshipLedger(id=new_id("rl"), character_id=p.character_id, counterparty_name=host.name, counterparty_character_id=host.id, direction="owed", kind="favor", amount=1.0, note="同席之谊：{}".format(frame.title)[:240]))
    except Exception:
        pass
    # 同席散后留一段共同记忆；这不是群聊记录，是这一席在各自人生里的痕迹。
    try:
        participants = list((await session.execute(select(models.SyncParticipant).where(models.SyncParticipant.frame_id == frame.id))).scalars().all())
        names = [p.name for p in participants if p.character_id != char.id and p.name]
        if names:
            summary = "你与{}在「{}」同席。席散时，有人先起身，有人还坐着。".format("、".join(names[:3]), frame.title)
            repo = repositories.CharacterRepo(session)
            for p in participants:
                if p.character_id == char.id:
                    continue
                other = await session.get(models.Character, p.character_id)
                if other is None or other.soul_id is None:
                    continue
                await repo.add_memory(character_id=other.id, soul_id=other.soul_id, summary=summary, kind="this_life", game_seconds=gs, clarity=0.8)
        # 同席之后，参与者彼此留下一点关系痕迹（不是债务，是相识）。
        for p in participants:
            if p.character_id == char.id:
                continue
            for a, b in ((char.id, p.character_id), (p.character_id, char.id)):
                rel = (
                    await session.execute(
                        select(models.Relation).where(
                            models.Relation.from_character_id == a,
                            models.Relation.to_character_id == b,
                        )
                    )
                ).scalar_one_or_none()
                if rel is None:
                    session.add(models.Relation(id=new_id("rel"), from_character_id=a, to_character_id=b, stage="acquainted", strength=0.1, trust=0.1, enmity=0.0, obligation=0.0, last_contact_gs=gs, history=[]))
                else:
                    rel.strength = round(min(1.0, float(rel.strength or 0) + 0.03), 3)
                    rel.trust = round(min(1.0, float(rel.trust or 0) + 0.02), 3)
                    rel.last_contact_gs = gs
        session.add(models.Event(id=new_id("ev"), character_id=char.id, type="social.table.closed", payload={"frameId": frame.id, "participants": len(participants)}, game_seconds=gs))
    except Exception:
        pass
    await session.commit()
    return {"frameId": frame.id, "state": frame.state, "worldClock": clock_labels(gs)}


# ---------------------------------------------------------------------------
# P2.3 WebSocket 实时同席
# ---------------------------------------------------------------------------

from typing import Dict, Set  # noqa: E402

from fastapi import WebSocket, WebSocketDisconnect  # noqa: E402

from .. import db as db_module  # noqa: E402
from ..config import settings  # noqa: E402


class SyncHub:
    """进程内房间（P2 单 worker；多 worker 时换 Redis pub/sub，见 docs/17 N-04）。"""

    def __init__(self) -> None:
        self.rooms: Dict[str, Set[WebSocket]] = {}

    def join(self, frame_id: str, ws: WebSocket) -> None:
        self.rooms.setdefault(frame_id, set()).add(ws)

    def leave(self, frame_id: str, ws: WebSocket) -> None:
        room = self.rooms.get(frame_id)
        if room is None:
            return
        room.discard(ws)
        if not room:
            self.rooms.pop(frame_id, None)

    def count(self, frame_id: str) -> int:
        return len(self.rooms.get(frame_id, set()))

    async def broadcast(self, frame_id: str, payload: dict) -> None:
        dead = []
        for ws in list(self.rooms.get(frame_id, set())):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.leave(frame_id, ws)


HUB = SyncHub()


async def _resolve_player_id(session: AsyncSession, token: str) -> Optional[str]:
    """统一鉴权：dev- 前缀（受 legacy_dev_auth 开关约束）或随机会话 token。"""
    prefix = settings.dev_auth_prefix
    if token.startswith(prefix):
        if not settings.legacy_dev_auth:
            return None
        player_id = token[len(prefix):].strip()
        if not player_id:
            return None
        player = await session.get(models.Player, player_id)
        return player.id if player is not None else None
    from .. import auth as auth_mod

    player = await auth_mod.resolve(session, token)
    return player.id if player is not None else None


@router.websocket("/ws/scene/sync/{frame_id}")
async def ws_sync(websocket: WebSocket, frame_id: str, token: str = Query(default="")) -> None:
    """实时同席：连接后收开场+历史消息；发 {"type":"say","text":"..."} 广播给全席。"""
    factory = db_module.get_session_factory()
    async with factory() as session:
        player_id = await _resolve_player_id(session, token)
        if player_id is None:
            await websocket.close(code=4401, reason="unauthorized")
            return
        frame = await session.get(models.SyncFrame, frame_id)
        char = await repositories.CharacterRepo(session).get_by_player(player_id)
        if frame is None or char is None:
            await websocket.close(code=4404, reason="no frame/character")
            return
        if frame.location_id != char.location_id:
            await websocket.close(code=4403, reason="not here")
            return
        participant = await _is_participant(session, frame_id, char.id)
        gs = game_seconds_now()
        if frame.state != "open" or int(frame.deadline_game_seconds) < gs:
            await websocket.close(code=4409, reason="closed")
            return
        if not participant:
            await websocket.close(code=4403, reason="not joined")
            return
        parts = list(
            (
                await session.execute(
                    select(models.SyncParticipant).where(models.SyncParticipant.frame_id == frame_id)
                )
            )
            .scalars()
            .all()
        )
        history = list(
            (
                await session.execute(
                    select(models.SyncMessage)
                    .where(models.SyncMessage.frame_id == frame_id)
                    .order_by(models.SyncMessage.game_seconds, models.SyncMessage.created_at)
                    .limit(100)
                )
            )
            .scalars()
            .all()
        )
        frame_payload = _frame_payload(frame, parts, gs)
        char_id = char.id
        char_name = char.name

    await websocket.accept()
    HUB.join(frame_id, websocket)
    await websocket.send_json(
        {
            "type": "hello",
            "workerPid": __import__("os").getpid(),
            "frame": frame_payload,
            "messages": [
                {"messageId": m.id, "characterId": m.character_id, "name": m.name, "text": m.text, "gameSeconds": m.game_seconds}
                for m in history
            ],
        }
    )

    try:
        while True:
            raw = await websocket.receive_json()
            if not isinstance(raw, dict):
                continue
            if raw.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
                continue
            if raw.get("type") == "act":
                action = str(raw.get("action", ""))
                target = raw.get("targetCharacterId")
                gs = game_seconds_now()
                async with factory() as session:
                    frame = await session.get(models.SyncFrame, frame_id)
                    if frame is None or frame.state != "open":
                        await websocket.send_json({"type": "error", "detail": "同席已散"})
                        continue
                    me = await session.get(models.Character, char_id)
                    if me is None:
                        continue
                    try:
                        act = await apply_sync_action(
                            session,
                            frame=frame,
                            actor=me,
                            action=action,
                            target_character_id=str(target) if target else None,
                            game_seconds=gs,
                            locale=str(raw.get("locale") or "zh"),
                        )
                    except ValueError as exc:
                        await websocket.send_json({"type": "error", "detail": "无法行此动作：{}".format(exc)})
                        continue
                    await session.commit()
                await realtime.publish_room(frame_id, act)
                continue
            if raw.get("type") != "say":
                continue
            text = str(raw.get("text", "")).strip()[:MAX_MESSAGE_HANZI]
            if not text:
                continue
            gs = game_seconds_now()
            async with factory() as session:
                frame = await session.get(models.SyncFrame, frame_id)
                if frame is None or frame.state != "open":
                    await websocket.send_json({"type": "error", "detail": "同席已散"})
                    continue
                msg = models.SyncMessage(
                    id=new_id("sm"),
                    frame_id=frame_id,
                    character_id=char_id,
                    name=char_name,
                    text=text,
                    game_seconds=gs,
                )
                session.add(msg)
                await session.commit()
                payload = {
                    "type": "message",
                    "message": {
                        "messageId": msg.id,
                        "characterId": char_id,
                        "name": char_name,
                        "text": text,
                        "gameSeconds": gs,
                    },
                }
            await realtime.publish_room(frame_id, payload)
    except WebSocketDisconnect:
        pass
    finally:
        HUB.leave(frame_id, websocket)


# ---------------------------------------------------------------------------
# P2.4 同席动作：敬酒 / 争执 / 结盟 → 关系变化 + 旁白
# ---------------------------------------------------------------------------

ACTION_EFFECTS = {
    "toast": {"strength": 0.05, "trust": 0.03, "enmity": 0.0, "obligation": 0.0},
    "quarrel": {"strength": -0.05, "trust": -0.10, "enmity": 0.15, "obligation": 0.0},
    "ally": {"strength": 0.10, "trust": 0.20, "enmity": 0.0, "obligation": 0.15},
}


def _action_narration(action: str, actor: str, others: List[str], locale: str) -> str:
    names = "、".join(others[:3]) if others else "席上诸人"
    if locale == "en":
        return {
            "toast": "{} raises a cup to {}. The talk loosens.".format(actor, names),
            "quarrel": "{} strikes the mat and quarrels with {}.".format(actor, names),
            "ally": "{} and {} clasp hands over the mat. An oath is made.".format(actor, names),
        }[action]
    return {
        "toast": "{}举杯，向{}示意。酒过一巡，席上松下来。".format(actor, names),
        "quarrel": "{}忽然拍案，与{}争执起来。席上一静。".format(actor, names),
        "ally": "{}与{}击掌为誓。从今往后，两家相帮。".format(actor, names),
    }[action]


async def _narrate_action(
    session: AsyncSession,
    *,
    actor: models.Character,
    narration: str,
    game_seconds: int,
    locale: str,
    action_contract: Optional[dict] = None,
    present_names: Optional[List[str]] = None,
) -> str:
    """动作后让 Narrator 生成一段场景更新（失败时回退为固定旁白）。"""
    try:
        from . import command as cmd
        from ..repositories import VolumeRepo

        if not actor.player_id:
            return ""
        player = await session.get(models.Player, actor.player_id)
        if player is None:
            return ""
        identity = await session.get(models.Identity, actor.identity_id)
        volume = await VolumeRepo(session).current()
        from .. import locations as locations_mod

        try:
            from .. import causality
            causal_ctx = await causality.context(session, actor, int(game_seconds))
        except Exception:
            causal_ctx = {}
        continuity = {
            "location": locations_mod.location_label(actor.location_id, locale),
            "time": "",
            "causal": causal_ctx,
            "present": [{"characterId": actor.id, "name": actor.name, "kind": "self", "relation": "self"}]
            + [{"characterId": "", "name": n, "kind": "player", "relation": "participant"} for n in (present_names or []) if n],
            "action_contract": action_contract or {"selectedText": narration, "actionLabel": "", "targetName": ""},
        }
        fusion_facts = []
        try:
            fusion_facts = await cmd._fusion_facts(session, actor, int(game_seconds), locale)
        except Exception:
            fusion_facts = []
        season_info = {}
        try:
            from .. import season as season_mod

            season_row = await season_mod.active_or_none(session)
            if season_row is not None:
                season_info = season_mod.label_of(season_row, locale)
        except Exception:
            season_info = {}
        req, _pack, _rid = cmd.build_scene_request(
            player=player,
            char=actor,
            identity=identity,
            volume=volume,
            raw_text=narration,
            locale=locale,
            viewport_width=390,
            game_seconds=int(game_seconds),
            intent="talk",
            kind="encounter",
            continuity=continuity,
            season=season_info,
            extra_facts=fusion_facts,
        )
        result = await cmd.get_narrator().generate(req)
        raw_blocks = [cmd.block_to_dict(b) for b in (getattr(result, "blocks", ()) or ())]
        if action_contract:
            from .. import action_effects as ae

            if not ae.model_mentions_action(raw_blocks, action_contract):
                if raw_blocks:
                    # 保留模型正文，只前置动作/对象句，不覆盖。
                    raw_blocks = ae.ensure_action_presence(raw_blocks, action_contract, locale)
                else:
                    raw_blocks = ae.fallback_action_blocks(
                        action=action_contract,
                        locale=locale,
                        time_label="",
                        place_label=locations_mod.location_label(actor.location_id, locale),
                        kind="encounter",
                        hint="",
                        fact_pack_hash=getattr(_pack, "hash", ""),
                    )
            else:
                raw_blocks = ae.ensure_action_presence(raw_blocks, action_contract, locale)
        try:
            from .. import causality as causality_mod

            raw_blocks = causality_mod.ensure_scene_presence(raw_blocks, causal_ctx, locale)
        except Exception:
            pass
        parts: List[str] = []
        for blk in raw_blocks[:3]:
            for p in blk.get("body") or []:
                if isinstance(p, dict) and p.get("text"):
                    parts.append(str(p["text"]))
        return " ".join(parts)[:600]
    except Exception:
        return ""


async def apply_sync_action(
    session: AsyncSession,
    *,
    frame: models.SyncFrame,
    actor: models.Character,
    action: str,
    target_character_id: Optional[str],
    game_seconds: int,
    locale: str = "zh",
) -> dict:
    if action not in ACTION_EFFECTS:
        raise ValueError("BAD_ACTION")
    parts = list(
        (
            await session.execute(
                select(models.SyncParticipant).where(models.SyncParticipant.frame_id == frame.id)
            )
        )
        .scalars()
        .all()
    )
    others = [p for p in parts if p.character_id != actor.id]
    if target_character_id:
        others = [p for p in others if p.character_id == target_character_id]
    if not others:
        raise ValueError("NO_TARGET")

    effect = ACTION_EFFECTS[action]
    changed = []
    for p in others:
        rel = (
            await session.execute(
                select(models.Relation).where(
                    models.Relation.from_character_id == actor.id,
                    models.Relation.to_character_id == p.character_id,
                )
            )
        ).scalar_one_or_none()
        if rel is None:
            rel = models.Relation(
                id=new_id("rl"),
                from_character_id=actor.id,
                to_character_id=p.character_id,
                stage="acquainted",
                strength=0.1,
                trust=0.1,
                enmity=0.0,
                obligation=0.0,
                last_contact_gs=int(game_seconds),
                history=[],
            )
            session.add(rel)
        rel.last_contact_gs = int(game_seconds)
        rel.strength = round(min(1.0, max(0.0, float(rel.strength or 0) + effect["strength"])), 3)
        rel.trust = round(min(1.0, max(0.0, float(rel.trust or 0) + effect["trust"])), 3)
        rel.enmity = round(min(1.0, max(0.0, float(rel.enmity or 0) + effect["enmity"])), 3)
        rel.obligation = round(min(1.0, max(0.0, float(rel.obligation or 0) + effect["obligation"])), 3)
        if action == "quarrel" and rel.enmity >= 0.4:
            rel.stage = "enemy"
        elif action == "ally" and rel.trust >= 0.3:
            rel.stage = "friend"
        elif action == "toast" and rel.stage == "stranger":
            rel.stage = "acquainted"
        history = list(rel.history or [])
        history.append({"action": action, "gs": int(game_seconds)})
        rel.history = history[-20:]
        changed.append(
            {
                "characterId": p.character_id,
                "name": p.name,
                "stage": rel.stage,
                "strength": rel.strength,
                "trust": rel.trust,
                "enmity": rel.enmity,
            }
        )

    alliances = []
    if action == "ally":
        from ..family import get_or_create_alliance

        for p in others:
            other_char = await session.get(models.Character, p.character_id)
            if other_char is None:
                continue
            al = await get_or_create_alliance(session, actor, other_char, game_seconds)
            if al is not None:
                a_zong = await session.get(models.Zong, al.zong_id_a)
                b_zong = await session.get(models.Zong, al.zong_id_b)
                alliances.append(
                    {
                        "allianceId": al.id,
                        "a": a_zong.name_zh if a_zong else al.zong_id_a,
                        "b": b_zong.name_zh if b_zong else al.zong_id_b,
                    }
                )

    narration = _action_narration(action, actor.name, [c["name"] for c in changed], locale)
    if alliances:
        narration += " 两族自此结盟。" if locale != "en" else " The two clans are now allied."
    msg = models.SyncMessage(
        id=new_id("sm"),
        frame_id=frame.id,
        character_id=actor.id,
        name=actor.name,
        text=narration,
        kind="action",
        action=action,
        game_seconds=int(game_seconds),
    )
    session.add(msg)
    action_label = {"toast": "举杯" if locale != "en" else "toast", "quarrel": "争执" if locale != "en" else "quarrel", "ally": "结盟" if locale != "en" else "ally"}.get(action, action)
    target_label = "、".join(str(c["name"]) for c in changed)
    scene_text = await _narrate_action(
        session,
        actor=actor,
        narration=narration,
        game_seconds=int(game_seconds),
        locale=locale,
        action_contract={
            "actionId": action,
            "selectedText": narration,
            "actionLabel": action_label,
            "targetName": target_label if target_character_id else "",
            "effects": [{"kind": "relation", "label": narration}],
        },
        present_names=[str(c["name"]) for c in changed],
    )
    if scene_text:
        session.add(
            models.SyncMessage(
                id=new_id("sm"),
                frame_id=frame.id,
                character_id="",
                name="",
                text=scene_text,
                kind="system",
                action=action,
                game_seconds=int(game_seconds),
            )
        )
    try:
        from .. import causality
        await causality.record_major(
            session, actor, source_kind="sync", source_id=action, code="sync.{}".format(action),
            domain="relationship", zh="同席之上，你{}：{}。席上的人都看见了。".format(action_label, narration),
            en="At the table you {}: {}".format(action, narration), severity=0.35,
            due_in_days=3,
            effects={
                "memory": "同席上的这一幕留在心里。",
                **({"relation": {"targetId": changed[0]["characterId"], "strength": 0.01, "trust": 0.01, "note": action_label}} if changed else {}),
            },
            game_seconds=int(game_seconds),
        )
    except Exception:
        pass
    return {
        "type": "action",
        "sceneText": scene_text,
        "action": action,
        "narration": narration,
        "messageId": msg.id,
        "effects": changed,
        "alliances": alliances,
    }
