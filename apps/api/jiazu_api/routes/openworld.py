"""开放世界在线 API：地图、在线存在、本地聊天、同行、行路、实时频道。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import auth as auth_mod
from .. import db as db_module
from .. import models, moderation, openworld, openworld_map, realtime, repositories, timeline
from ..config import settings
from ..repositories import new_id
from . import clock_labels, current_player_id, game_seconds_now, get_db, require_character, require_character_fast

router = APIRouter(tags=["openworld"])
MAX_CHAT = openworld.MAX_CHAT


class HistoryReviewIn(BaseModel):
    reviewerName: str = Field(min_length=1, max_length=80)
    reviewerOrg: str = Field(default="", max_length=120)
    notes: str = Field(default="", max_length=4000)
    caveatsAck: bool = False


class PresenceIn(BaseModel):
    activity: str = Field(default="行路", max_length=32)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_CHAT)
    channel: str = Field(default="local", pattern="^(local|party)$")
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class TravelIn(BaseModel):
    regionId: str = Field(max_length=32)
    withParty: bool = Field(default=True)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class InviteIn(BaseModel):
    targetCharacterId: str = Field(min_length=1, max_length=32)


class InviteRespondIn(BaseModel):
    accept: bool = True


class PartyIn(BaseModel):
    name: str = Field(default="同行", max_length=24)
    purpose: str = Field(default="结伴行路", max_length=80)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


def _region_of(char: models.Character, gs: int) -> openworld_map.Node:
    return openworld.current_region(char, gs)


def _region_payload(region: openworld_map.Node, locale: str = "zh") -> dict:
    return openworld._region_payload(region, locale)


async def _party_or_404(session: AsyncSession, party_id: str) -> models.Party:
    party = await session.get(models.Party, party_id)
    if party is None or party.state == "disbanded":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="同行队伍不存在")
    return party


async def _broadcast_chat(row: models.WorldChatMessage) -> None:
    room = "world:" + row.location_id
    await realtime.publish_room(room, {
        "type": "chat",
        "channel": row.channel,
        "messageId": row.id,
        "characterId": row.character_id,
        "name": row.speaker_name,
        "text": row.text,
        "gameSeconds": int(row.game_seconds or 0),
    })


@router.get("/v1/world/scars")
async def world_scars(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
) -> dict:
    """已发生赛季事件留下的地景痕迹；只读、按地域返回，不修改世界状态。"""
    try:
        from .. import season as season_mod

        season = await season_mod.active_or_none(session)
        if season is None:
            return {"items": [], "locale": locale}
        rows = list(
            (
                await session.execute(
                    select(models.SeasonWorldEvent)
                    .where(models.SeasonWorldEvent.season_id == season.id)
                    .order_by(models.SeasonWorldEvent.window_index.desc())
                    .limit(8)
                )
            )
            .scalars()
            .all()
        )
        items = []
        for row in rows:
            items.append({
                "id": row.id,
                "regionId": row.region_id,
                "kind": row.kind,
                "title": row.title,
                "body": row.body,
                "status": row.status,
                "windowIndex": int(row.window_index or 0),
                "result": row.result or "",
            })
        return {"items": items, "locale": locale}
    except Exception:
        return {"items": [], "locale": locale}


@router.get("/v1/world/infra")
async def infra(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """只读运行指标：在线/队伍/社团/市帖/委托/实时总线；不含隐私与密钥。"""
    import os
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import func as _func
    from .. import realtime, season as season_mod
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=120)
    season = await season_mod.active_or_none(session)
    async def count(model, *where):
        q = select(_func.count()).select_from(model)
        for clause in where:
            q = q.where(clause)
        return int((await session.execute(q)).scalar_one() or 0)
    return {
        "workerPid": os.getpid(),
        "realtime": await realtime.live_status(),
        "seasonId": season.id if season else None,
        "onlinePresence": await count(models.WorldPresence, models.WorldPresence.online.is_(True), models.WorldPresence.last_seen_at >= cutoff),
        "openParties": await count(models.Party, models.Party.state == "open"),
        "openAssociations": await count(models.WorldAssociation, models.WorldAssociation.state == "open"),
        "openListings": await count(models.WorldTradeListing, models.WorldTradeListing.state == "open"),
        "openTasks": await count(models.WorldTask, models.WorldTask.status.in_(("open", "claimed"))),
        "openSeasonEvents": await count(models.SeasonWorldEvent, models.SeasonWorldEvent.status == "open"),
        "chatMessages": await count(models.WorldChatMessage),
    }


@router.get("/v1/world/institutions")
async def institutions(
    module: Optional[str] = Query(default=None),
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character_fast),
) -> dict:
    """当前朝代制度总览；可按 module 覆盖查询。"""
    from .. import era_institutions, stages

    labels = clock_labels(game_seconds_now())
    stage = stages.current(int(labels.get("gameYear") or 0), labels.get("yearLabel", ""), labels.get("eraTag", ""))
    module_id = module or stage.get("moduleId") or ""
    data = era_institutions.module_institutions(module_id)
    return {"stage": stage, "locale": locale, **data}


@router.get("/v1/world/economy")
async def economy(
    module: Optional[str] = Query(default=None),
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character_fast),
) -> dict:
    from .. import era_economy, stages
    labels = clock_labels(game_seconds_now())
    stage = stages.current(int(labels.get("gameYear") or 0), labels.get("yearLabel", ""), labels.get("eraTag", ""))
    module_id = module or stage.get("moduleId") or ""
    return {"stage": stage, "locale": locale, **era_economy.for_module(module_id)}


@router.get("/v1/world/economy-audit")
async def economy_audit() -> dict:
    from .. import era_economy
    return era_economy.audit()


@router.get("/v1/world/institutions-audit")
async def institutions_audit() -> dict:
    from .. import era_institutions
    return era_institutions.audit()


@router.get("/v1/codex")
async def codex(
    module: Optional[str] = Query(default=None),
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character_fast),
) -> dict:
    from .. import codex as codex_mod
    return codex_mod.overview(locale, module or "")


@router.get("/v1/codex/{region_id}")
async def codex_detail(
    region_id: str,
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character_fast),
) -> dict:
    from .. import codex as codex_mod
    data = codex_mod.detail(region_id, locale)
    if not data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="no such region")
    return data


@router.get("/v1/world/history-review")
async def history_review() -> dict:
    """外部史学编辑用：151 节点完整台账，可另存 CSV。"""
    from .. import openworld_map
    rows = openworld_map.review_ledger()
    return {"count": len(rows), "reviewedAt": openworld_map.REVIEW_AT, "rows": rows}


@router.get("/v1/world/history-review.csv")
async def history_review_csv() -> Response:
    import csv
    import io
    from .. import openworld_map

    rows = openworld_map.review_ledger()
    fields = ["moduleId", "regionId", "nameZh", "nameEn", "kind", "startYear", "endYear", "sourceNote", "noteZh", "noteEn", "reviewStatus", "reviewedAt", "caveat", "districtCount", "districtCaveat"]
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return Response(content=buf.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="renjian_history_review.csv"'})


async def _latest_history_review(session: AsyncSession) -> Optional[models.HistoryReview]:
    return (await session.execute(select(models.HistoryReview).order_by(models.HistoryReview.signed_at.desc()).limit(1))).scalar_one_or_none()


@router.get("/v1/world/history-review/packet")
async def history_review_packet(session: AsyncSession = Depends(get_db)) -> dict:
    from .. import openworld_map
    audit = openworld_map.review_audit()
    latest = await _latest_history_review(session)
    return {
        "externalSigned": latest is not None,
        "signoffEnabled": bool(settings.history_review_token),
        "signedBy": latest.reviewer_name if latest is not None else "",
        "signedOrg": latest.reviewer_org if latest is not None else "",
        "signedNotes": latest.notes if latest is not None else "",
        "signedAt": latest.signed_at.isoformat() if latest is not None and latest.signed_at else "",
        "title": "《人间》开放世界史学审校包",
        "version": "1.0",
        "reviewedAt": openworld_map.REVIEW_AT,
        "status": openworld_map.REVIEW_STATUS,
        "instructions": [
            "逐条审阅 151 个节点：地名、起讫年、史源、说明、caveat。",
            "有异说处请写“存疑/有异说”，不要强行定论。",
            "确认无真实墓葬、未公开文物、盗掘、现代政治映射。",
            "修改意见写入 Review Note，并在签字栏署名与日期。",
        ],
        "counts": audit,
        "caveats": [{"regionId": rid, "note": note} for rid, note in openworld_map.REVIEW_CAVEATS.items()],
        "columns": ["moduleId", "regionId", "nameZh", "nameEn", "kind", "startYear", "endYear", "sourceNote", "noteZh", "noteEn", "reviewStatus", "reviewedAt", "caveat"],
    }


@router.get("/v1/world/history-review/status")
async def history_review_status(session: AsyncSession = Depends(get_db)) -> dict:
    from .. import openworld_map
    audit = openworld_map.review_audit()
    latest = await _latest_history_review(session)
    return {
        "reviewed": audit.get("reviewedRegions") or audit.get("reviewed"),
        "total": audit.get("totalRegions") or len(openworld_map.REGIONS),
        "status": openworld_map.REVIEW_STATUS,
        "externalSigned": latest is not None,
        "signoffEnabled": bool(settings.history_review_token),
        "signedBy": latest.reviewer_name if latest is not None else "",
        "signedOrg": latest.reviewer_org if latest is not None else "",
        "signedNotes": latest.notes if latest is not None else "",
        "signedAt": latest.signed_at.isoformat() if latest is not None and latest.signed_at else "",
        "signoffNote": "内部逐条复核完成；外部独立史学编辑签字尚未完成。" if latest is None else "外部史学编辑已签字；记录见 signedBy/signedAt。",
        "signoffNoteEn": "Internal line-by-line review complete; external independent historian sign-off is not yet complete." if latest is None else "External historian sign-off recorded.",
        "reviewedAt": openworld_map.REVIEW_AT,
        "caveats": audit.get("caveatIds") or [],
    }


@router.post("/v1/world/history-review/signoff")
async def history_review_signoff(
    body: HistoryReviewIn,
    x_review_token: str = Header(default="", alias="X-History-Review-Token"),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if not settings.history_review_token:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="外部审校签字未启用：未配置 HISTORY_REVIEW_TOKEN。")
    if x_review_token != settings.history_review_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="审校令牌不正确。")
    if not body.caveatsAck:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="请先确认 6 条已知 caveat。")
    row = models.HistoryReview(
        id=new_id("hr"), reviewer_name=body.reviewerName[:80], reviewer_org=body.reviewerOrg[:120],
        scope="openworld_151", status="signed", notes=body.notes[:4000], caveats_ack=True,
    )
    session.add(row)
    await session.commit()
    return {"signed": True, "reviewId": row.id, "reviewer": row.reviewer_name, "signedAt": row.signed_at.isoformat() if row.signed_at else ""}


@router.get("/v1/world/content-audit")
async def content_audit() -> dict:
    """按朝代的制度内容覆盖审计；只读、无玩家数据。"""
    from .. import era_audit
    return era_audit.audit()


@router.get("/v1/world/history-audit")
async def history_audit() -> dict:
    """史源结构审计：只读、无隐私、无玩家数据。"""
    return openworld_map.audit()


class LineIn(BaseModel):
    line: int = Field(ge=0, le=3)


@router.post("/v1/world/line")
async def switch_line(
    body: LineIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character_fast),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs_line = game_seconds_now()
    era_line = openworld.era_context(char, gs_line)
    region_line = openworld.current_region(char, gs_line)
    counts = await openworld.line_counts(session, era_line, region_line["regionId"])
    target_line = int(body.line)
    if target_line == 0:
        target_line = min((1, 2, 3), key=lambda n: counts.get(n, 0))
    if counts.get(target_line, 0) >= 40 and target_line != openworld.line_of(char):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此线已满，请换一条线。")
    line = openworld.set_line(char, target_line)
    await openworld.touch_presence(session, char, player_id, game_seconds=gs_line, activity="换线")
    await session.commit()
    return {"line": line, "maxLines": 3, "lineCounts": counts}


@router.get("/v1/world/map")
async def world_map(
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character_fast),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = game_seconds_now()
    # 命中短缓存时不再写 presence/发现记录：重负载下避免同一角色并发 commit 锁表。
    district_key = str((char.attributes or {}).get("worldDistrict") or "")
    cache_key = "world:map:{}:{}:{}:{}".format(char.id, locale, openworld.line_of(char), district_key)
    cached = await realtime.cache_get(cache_key)
    if cached:
        try:
            import json as _json
            return _json.loads(cached)
        except Exception:
            pass
    presence = await openworld.touch_presence(session, char, player_id, game_seconds=gs, activity="四望", min_interval_seconds=15)
    era0 = openworld.era_context(char, gs)
    current0 = openworld.current_region(char, gs)
    await openworld.discover_region(session, char, module_id=era0["moduleId"], region_id=current0["regionId"])
    payload = await openworld.world_map_payload(session, char, player_id, gs, locale)
    era = payload["era"]
    current = payload["current"]
    payload["presence"] = await openworld.online_players(session, era, current["regionId"], line=openworld.line_of(char))
    payload["line"] = openworld.line_of(char)
    payload["maxLines"] = 3
    payload["chat"] = await openworld.recent_chat(
        session, module_id=era["moduleId"], location_id=current["regionId"], channel="local", limit=25, line=openworld.line_of(char)
    )
    try:
        import json as _json
        await realtime.cache_set(cache_key, _json.dumps(payload, ensure_ascii=False, default=str), ttl=3)
    except Exception:
        pass
    await session.commit()
    return payload


@router.post("/v1/world/presence")
async def heartbeat(
    body: PresenceIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = game_seconds_now()
    presence = await openworld.touch_presence(session, char, player_id, game_seconds=gs, activity=body.activity)
    await session.commit()
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    return {
        "presence": {
            "characterId": char.id, "name": char.name, "activity": presence.activity,
            "locationId": region["regionId"], "moduleId": era["moduleId"],
        },
        "online": await openworld.online_players(session, era, region["regionId"], line=openworld.line_of(char)),
        "worldClock": clock_labels(gs),
    }


@router.get("/v1/world/presence")
async def nearby(
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = game_seconds_now()
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    return {
        "era": era,
        "current": _region_payload(region, locale),
        "online": await openworld.online_players(session, era, region["regionId"], line=openworld.line_of(char)),
    }


@router.get("/v1/world/chat")
async def get_chat(
    channel: str = Query(default="local", pattern="^(local|party)$"),
    limit: int = Query(default=50, ge=1, le=100),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = game_seconds_now()
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    party = await openworld.my_party(session, char)
    if channel == "party" and party is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚未结伴")
    rows = await openworld.recent_chat(
        session, module_id=era["moduleId"], location_id=region["regionId"],
        party_id=(party.id if party else None), channel=channel, limit=limit,
        line=openworld.line_of(char),
    )
    return {"channel": channel, "locationId": region["regionId"], "messages": rows}


@router.post("/v1/world/chat")
async def say(
    body: ChatIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = game_seconds_now()
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    if moderation.scan_text(body.text):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="此言不宜")
    party = await openworld.my_party(session, char)
    if body.channel == "party" and party is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚未结伴")
    row = await openworld.append_chat(
        session, char=char, era=era, region_id=region["regionId"],
        channel=body.channel, party_id=(party.id if party else None),
        text=body.text, game_seconds=gs,
    )
    await openworld.touch_presence(session, char, player_id, game_seconds=gs, activity="交谈", party_id=(party.id if party else None))
    await session.commit()
    await _broadcast_chat(row)
    return {
        "message": {
            "messageId": row.id, "channel": row.channel, "characterId": row.character_id,
            "name": row.speaker_name, "text": row.text, "gameSeconds": int(row.game_seconds),
        },
        "worldClock": clock_labels(gs),
    }


def _travel_journey(current: dict, target: dict, gs: int, locale: str) -> dict:
    """最近邻都邑之间的一次真实行路：返回可逐步播放的状态，不修改状态本身。"""
    try:
        dx = float(target.get("x") or 0) - float(current.get("x") or 0)
        dy = float(target.get("y") or 0) - float(current.get("y") or 0)
        distance = round((dx * dx + dy * dy) ** 0.5, 2)
    except Exception:
        distance = 1.0
    duration = int(max(1600, min(3600, 1500 + distance * 120)))
    zh = ["收起行装，出城。", "上了官道。", "过野，望见下一座城。", "入城，街声渐起。"]
    en = ["You pack and leave the gate.", "You take the highway.", "Open country; the next city comes into view.", "You enter the city; its streets rise around you."]
    labels = zh if locale != "en" else en
    events_zh = ["路边的野店飘出热羹气，你歇了一脚。", "一队运粮车从身旁过去，车辙很深。", "渡口等了一会儿，船夫才把缆绳解开。", "同乡问了路，又各走各的。", "风把尘土卷起来，你按了按衣襟。"]
    events_en = ["A roadside inn smells of hot broth; you rest a moment.", "A grain cart rolls past, its ruts deep in the road.", "You wait at the ford until the ferryman casts off.", "A fellow traveler asks the way, then goes on.", "Wind lifts the dust; you hold your collar."]
    events = events_zh if locale != "en" else events_en
    pick = (sum(ord(c) for c in str(current.get("regionId") or "") + str(target.get("regionId") or "")) + int(gs)) % len(events)
    ats = [0, int(duration * .28), int(duration * .62), duration]
    steps = [{"key": k, "label": labels[i], "atMs": ats[i]} for i, k in enumerate(("depart", "road", "approach", "arrive"))]
    return {
        "id": "journey_%s_%s_%s" % (current.get("regionId") or "", target.get("regionId") or "", gs),
        "from": {"regionId": current.get("regionId"), "name": current.get("nameZh")},
        "to": {"regionId": target.get("regionId"), "name": target.get("nameZh")},
        "distance": distance,
        "durationMs": duration,
        "steps": steps,
        "encounter": {"atMs": int(duration * .5), "text": events[pick]},
        "arrivalText": ("你从%s走到%s；城门、道路与人声都在眼前。" % (current.get("nameZh"), target.get("nameZh"))) if locale != "en" else ("You travel from %s to %s; the gate, the road and the voices are now before you." % (current.get("nameEn"), target.get("nameEn"))),
        "gameTimeLabel": clock_labels(gs)["display"],
    }


@router.post("/v1/world/travel")
async def travel(
    body: TravelIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if char.life_state not in ("alive", "dying"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此生已终，不能行路")
    gs = game_seconds_now()
    era = openworld.era_context(char, gs)
    current = openworld.current_region(char, gs)
    target = openworld_map.get_region(body.regionId)
    if target is None or target["moduleId"] != era["moduleId"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此地不在本朝地图中")
    if body.regionId not in current["neighbors"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="不相邻，不能一日可达")
    from .. import protocol as social_protocol
    social = await social_protocol.social_state(session, char)
    if not social["capabilities"]["canTravel"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=social["reasons"].get("travel", "年幼，不能独自远行。"))
    party = await openworld.my_party(session, char)
    if party is not None and body.withParty:
        if party.leader_character_id != char.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="只有队长能带领同行")
        members = await openworld.party_rows(session, party.id)
        for member, member_char in members:
            if member_char.life_state in ("alive", "dying") and member_char.location_id in (char.location_id, current["regionId"]):
                member_char.location_id = body.regionId
                if member_char.player_id:
                    await openworld.touch_presence(
                        session, member_char, member_char.player_id, game_seconds=gs,
                        activity="随队行路", party_id=party.id,
                    )
        party.location_id = body.regionId
        party.module_id = era["moduleId"]
    old = char.location_id
    journey = _travel_journey(current, target, gs, body.locale)
    attrs = dict(char.attributes or {})
    _stats = dict(attrs.get("equipmentStats") or {})
    _defense = min(6.0, float(_stats.get("defense") or 0.0) * 1.1)
    _travel_fatigue = max(1.0, min(18.0, 4.0 + float(journey["distance"]) * 2.0) - _defense)
    attrs["fatigue"] = min(100.0, float(attrs.get("fatigue") or 0.0) + _travel_fatigue)
    attrs["travelCount"] = int(attrs.get("travelCount") or 0) + 1
    attrs["lastTravel"] = {"from": current["regionId"], "to": body.regionId}
    char.attributes = attrs
    char.location_id = body.regionId
    new_discovery = await openworld.discover_region(session, char, module_id=era["moduleId"], region_id=body.regionId)
    if new_discovery:
        session.add(models.Event(
            id=new_id("ev"), character_id=char.id, type="world.discovered",
            payload={"regionId": body.regionId, "nameZh": target["nameZh"], "moduleId": era["moduleId"]},
            game_seconds=gs,
        ))
    for _loc in ("zh", "en"):
        await realtime.cache_delete("world:map:{}:{}".format(char.id, _loc))
    await openworld.touch_presence(
        session, char, player_id, game_seconds=gs, activity="行路",
        party_id=(party.id if party else None),
    )
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="world.travel",
        payload={"from": current["regionId"], "to": body.regionId, "toName": target["nameZh"], "partyId": (party.id if party else None)},
        game_seconds=gs,
    ))
    try:
        from .. import causality
        await causality.record_major(
            session, char, source_kind="travel", source_id=body.regionId, code="world.travel",
            domain="travel", zh="你从{}走到{}。".format(current["nameZh"], target["nameZh"]),
            en="You traveled to {}.".format(target["nameEn"]),
            severity=0.2, due_in_days=2, effects={"memory": "你走过一段路。"}, game_seconds=gs,
        )
    except Exception:
        pass
    await session.commit()
    await realtime.publish_room("world:" + current["regionId"], {"type": "departed", "characterId": char.id, "name": char.name})
    await realtime.publish_room("world:" + body.regionId, {"type": "arrived", "characterId": char.id, "name": char.name})
    stage: dict = {}
    try:
        from .. import stage_directive

        stage = stage_directive.build_stage(char, gs, action_id="travel", locale=body.locale, focus_label="行路")
    except Exception:
        stage = {}
    return {
        "from": old,
        "to": body.regionId,
        "region": _region_payload(target, body.locale),
        "partyId": (party.id if party else None),
        "message": "你收拾行装，往{}去。".format(target["nameZh"]),
        "arrivalText": journey["arrivalText"],
        "journey": journey,
        "fatigue": attrs.get("fatigue"),
        "worldClock": clock_labels(gs),
        "stage": stage,
    }


@router.post("/v1/world/parties/{party_id}/invite")
async def invite_party(
    party_id: str,
    body: InviteIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        row = await openworld.invite_to_party(session, char, party_id, body.targetCharacterId, game_seconds_now())
    except ValueError as exc:
        mapping = {
            "NO_PARTY": "队伍已散", "NOT_LEADER": "只有队长能邀请", "NO_TARGET": "此人不在世",
            "SELF": "不能邀自己", "REMOTE": "此人不在同地", "TARGET_IN_PARTY": "此人已有同行",
            "ALREADY_INVITED": "已邀过此人",
        }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法邀请"))
    await session.commit()
    return {"inviteId": row.id, "message": "已递出同行之邀。"}


@router.get("/v1/world/parties/invites")
async def party_invites(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return {"invites": await openworld.list_party_invites(session, char)}


@router.post("/v1/world/parties/invites/{invite_id}/respond")
async def respond_party_invite(
    invite_id: str,
    body: InviteRespondIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await openworld.respond_party_invite(session, char, invite_id, body.accept, game_seconds_now())
    except ValueError as exc:
        mapping = {"NO_INVITE": "此邀已失", "ALREADY_IN_PARTY": "你已有同行", "NO_PARTY": "队伍已散",
                   "FULL": "同行已满", "REMOTE": "队伍不在同地"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法应邀请"))
    await session.commit()
    return data


@router.delete("/v1/world/parties/invites/{invite_id}")
async def cancel_party_invite(
    invite_id: str,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        await openworld.cancel_party_invite(session, char, invite_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此邀已失")
    await session.commit()
    return {"cancelled": True, "inviteId": invite_id}


async def _party_state(session: AsyncSession, char: models.Character) -> dict:
    party = await openworld.my_party(session, char)
    return {"party": await openworld.party_payload(session, party) if party else None}


@router.get("/v1/world/parties")
async def parties(
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = game_seconds_now()
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    mine = await openworld.my_party(session, char)
    rows = list(
        (
            await session.execute(
                select(models.Party).where(
                    models.Party.module_id == era["moduleId"],
                    models.Party.location_id == region["regionId"],
                    models.Party.state == "open",
                ).order_by(models.Party.updated_at.desc()).limit(20)
            )
        ).scalars().all()
    )
    return {
        "mine": await openworld.party_payload(session, mine) if mine else None,
        "parties": [await openworld.party_payload(session, p) for p in rows],
        "current": _region_payload(region, locale),
    }


@router.get("/v1/world/parties/mine")
async def my_party_state(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return await _party_state(session, char)


@router.post("/v1/world/parties")
async def create_party(
    body: PartyIn,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if await openworld.my_party(session, char) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="已在同行中")
    gs = game_seconds_now()
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    party = models.Party(
        id=new_id("pt"), season_id=await openworld.active_season_id(session),
        leader_character_id=char.id, name=body.name.strip()[:24] or "同行",
        purpose=body.purpose.strip()[:80] or "结伴行路",
        location_id=region["regionId"], module_id=era["moduleId"], state="open",
    )
    session.add(party)
    await session.flush()
    session.add(models.PartyMember(id=new_id("pm"), party_id=party.id, character_id=char.id, role="leader", state="active"))
    await openworld.touch_presence(session, char, player_id, game_seconds=gs, activity="结伴", party_id=party.id)
    await session.commit()
    return {"party": await openworld.party_payload(session, party), "message": "你们结为同行。"}


@router.post("/v1/world/parties/{party_id}/join")
async def join_party(
    party_id: str,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if await openworld.my_party(session, char) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="已在同行中")
    party = await _party_or_404(session, party_id)
    gs = game_seconds_now()
    era = openworld.era_context(char, gs)
    region = openworld.current_region(char, gs)
    if party.state != "open" or party.module_id != era["moduleId"] or party.location_id != region["regionId"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此队不在同地，不能入队")
    members = await openworld.party_rows(session, party.id)
    if len(members) >= int(party.max_members):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="同行已满")
    session.add(models.PartyMember(id=new_id("pm"), party_id=party.id, character_id=char.id, role="member", state="active"))
    await openworld.touch_presence(session, char, player_id, game_seconds=gs, activity="结伴", party_id=party.id)
    await session.commit()
    return {"party": await openworld.party_payload(session, party), "message": "你入了同行。"}


@router.post("/v1/world/parties/{party_id}/leave")
async def leave_party(
    party_id: str,
    player_id: str = Depends(current_player_id),
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    party = await _party_or_404(session, party_id)
    row = (
        await session.execute(
            select(models.PartyMember).where(
                models.PartyMember.party_id == party.id,
                models.PartyMember.character_id == char.id,
                models.PartyMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="不在同行中")
    others = [m for m in await openworld.party_rows(session, party.id) if m[0].character_id != char.id]
    # 成员关系删除，允许同一角色日后另结同行；事件保留在事件流中即可。
    await session.delete(row)
    if party.leader_character_id == char.id:
        if others:
            party.leader_character_id = others[0][0].character_id
            others[0][0].role = "leader"
        else:
            party.state = "disbanded"
            for member, _member_char in await openworld.party_rows(session, party.id):
                await session.delete(member)
    await openworld.touch_presence(session, char, player_id, game_seconds=game_seconds_now(), activity="独行", party_id=None)
    await session.commit()
    return {"left": True, "partyId": party.id}


@router.websocket("/ws/world/{region_id}")
async def ws_world(websocket: WebSocket, region_id: str, token: str = Query(default="")) -> None:
    """区域实时频道：聊天 + 到达/离开 + 在线心跳。"""
    factory = db_module.get_session_factory()
    async with factory() as session:
        player = await auth_mod.resolve(session, token) if token else None
        char = await repositories.CharacterRepo(session).get_by_player(player.id) if player else None
        if player is None or char is None:
            await websocket.close(code=4401, reason="unauthorized")
            return
        gs = game_seconds_now()
        current = openworld.current_region(char, gs)
        era = openworld.era_context(char, gs)
        if current["regionId"] != region_id:
            await websocket.close(code=4403, reason="not here")
            return
        await websocket.accept()
        room = "world:" + region_id
        from .sync import HUB
        HUB.join(room, websocket)
        HUB.join("world:all", websocket)
        import os as _os
        await websocket.send_json({
            "type": "hello",
            "workerPid": _os.getpid(),
            "regionId": region_id,
            "era": era,
            "online": await openworld.online_players(session, era, region_id, line=openworld.line_of(char)),
            "chat": await openworld.recent_chat(session, module_id=era["moduleId"], location_id=region_id, channel="local", limit=50, line=openworld.line_of(char)),
        })
    try:
        while True:
            raw = await websocket.receive_json()
            if not isinstance(raw, dict):
                continue
            kind = str(raw.get("type") or "")
            if kind == "ping":
                await websocket.send_json({"type": "pong"})
                continue
            if kind not in ("say", "heartbeat"):
                continue
            text = str(raw.get("text") or "").strip()[:MAX_CHAT]
            if kind == "say" and text:
                if moderation.scan_text(text):
                    await websocket.send_json({"type": "error", "message": "此言不宜"})
                    continue
                async with factory() as session:
                    char2 = await repositories.CharacterRepo(session).get_by_player(player.id)
                    if char2 is None:
                        break
                    era2 = openworld.era_context(char2, game_seconds_now())
                    current2 = openworld.current_region(char2, game_seconds_now())
                    if current2["regionId"] != region_id:
                        await websocket.send_json({"type": "error", "message": "已离开此地"})
                        continue
                    party = await openworld.my_party(session, char2)
                    row = await openworld.append_chat(
                        session, char=char2, era=era2, region_id=region_id,
                        channel="local", party_id=(party.id if party else None), text=text,
                        game_seconds=game_seconds_now(),
                    )
                    await openworld.touch_presence(session, char2, player.id, game_seconds=game_seconds_now(), activity="交谈", party_id=(party.id if party else None))
                    await session.commit()
                    await realtime.publish_room(room, {
                        "type": "chat", "channel": "local", "messageId": row.id,
                        "characterId": row.character_id, "name": row.speaker_name,
                        "text": row.text, "gameSeconds": int(row.game_seconds),
                    })
            elif kind == "heartbeat":
                async with factory() as session:
                    char2 = await repositories.CharacterRepo(session).get_by_player(player.id)
                    if char2 is not None:
                        await openworld.touch_presence(session, char2, player.id, game_seconds=game_seconds_now(), activity=str(raw.get("activity") or "行路")[:32])
                        await session.commit()
    except WebSocketDisconnect:
        pass
    finally:
        from .sync import HUB
        HUB.leave(room, websocket)
        HUB.leave("world:all", websocket)
