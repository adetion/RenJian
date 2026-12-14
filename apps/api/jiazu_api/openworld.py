"""开放世界在线服务：地图上下文、在线存在、本地聊天、同行、区域状态。

只负责共享在线层；人生/家族/因果/赛季仍走既有服务。
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, openworld_map, stages, timeline
from .repositories import new_id

GS_YEAR = 31_556_952
ONLINE_WINDOW_SECONDS = 120
MAX_CHAT = 240


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def era_context(char: models.Character, game_seconds: int) -> Dict[str, Any]:
    """按角色所处时间线取朝代模块；穿越/史实回望用其私人世界年。"""
    scene_gs = int(timeline.scene_gs(char, int(game_seconds)))
    year = int(scene_gs // GS_YEAR)
    module = stages.module_for(year)
    return {
        "year": year,
        "gameSeconds": scene_gs,
        "moduleId": str(module.get("moduleId") or "western_zhou"),
        "dynasty": str(module.get("dynasty") or ""),
        "stage": str(module.get("stage") or ""),
        "startYear": int(module.get("startYear") or 0),
        "endYear": int(module.get("endYear") or 0),
        "eraTag": str(module.get("eraTag") or ""),
        "provisional": bool(module.get("provisional")),
    }


def current_region(char: models.Character, game_seconds: int) -> openworld_map.Node:
    era = era_context(char, game_seconds)
    rows = openworld_map.module_regions(era["moduleId"])
    by_id = {r["regionId"]: r for r in rows}
    if char.location_id in by_id:
        return by_id[char.location_id]
    # 兼容旧角色/旧 location：不静默改 char.location_id，只把当前地图落在模块首邑。
    return rows[0]


def _module_rows(module_id: str) -> List[openworld_map.Node]:
    return openworld_map.module_regions(module_id)


KIND_LABELS = {
    "capital": ("都城", "capital"), "hamlet": ("里", "hamlet"),
    "commandery": ("郡", "commandery"), "county": ("县", "county"),
    "kingdom": ("国", "kingdom"), "city": ("城", "city"),
    "port": ("港", "port"), "pass": ("关", "pass"),
}


def _region_payload(region: openworld_map.Node, locale: str = "zh") -> Dict[str, Any]:
    kind = str(region.get("kind") or "")
    kind_zh, kind_en = KIND_LABELS.get(kind, (kind, kind))
    try:
        from . import sublocations as _subloc
        district_count = len(_subloc.for_region(region))
    except Exception:
        district_count = 0
    return {
        "regionId": region["regionId"],
        "moduleId": region["moduleId"],
        "name": region["nameEn"] if locale == "en" else region["nameZh"],
        "nameZh": region["nameZh"],
        "nameEn": region["nameEn"],
        "kind": kind,
        "kindLabel": kind_en if locale == "en" else kind_zh,
        "districtCount": district_count,
        "x": int(region["x"]),
        "y": int(region["y"]),
        "neighbors": list(region["neighbors"]),
        "sourceNote": region["sourceNote"],
        "note": region["noteEn"] if locale == "en" else region["noteZh"],
        **openworld_map.region_profile(region),
        "startYear": int(region["startYear"]),
        "endYear": int(region["endYear"]),
    }


async def prewarm_region_states(season_id: Optional[str] = None) -> int:
    """生产启动时预建当前赛季的区域状态，避免多 worker 首次访问同地时抢插入。

    每个区域单独事务提交；重复插入交给唯一约束拒绝，不阻塞启动。
    """
    from . import db as db_module

    factory = db_module.get_session_factory()
    async with factory() as seed_session:
        sid = season_id or await active_season_id(seed_session)
    if sid is None:
        return 0
    made = 0
    for region in openworld_map.REGIONS.values():
        seed = int(hashlib.sha256((str(region["moduleId"]) + ":" + region["regionId"]).encode("utf-8")).hexdigest()[:8], 16)
        async with factory() as session:
            exists = (
                await session.execute(
                    select(models.WorldRegionState).where(
                        models.WorldRegionState.season_id == sid,
                        models.WorldRegionState.region_id == region["regionId"],
                    )
                )
            ).scalar_one_or_none()
            if exists is not None:
                continue
            session.add(models.WorldRegionState(
                id=new_id("wrs"), season_id=sid, module_id=str(region["moduleId"]),
                region_id=region["regionId"], era_tag=stages.era_tag_for_year(int(region["startYear"])),
                prosperity=round(0.35 + (seed % 400) / 1000.0, 3),
                security=round(0.35 + ((seed >> 8) % 400) / 1000.0, 3),
                mood=round(0.4 + ((seed >> 16) % 300) / 1000.0, 3),
                population=80 + (seed % 900), resources={"grain": 0.5 + (seed % 100) / 200.0},
            ))
            try:
                await session.commit(); made += 1
            except IntegrityError:
                await session.rollback()
    return made


async def _region_state(session: AsyncSession, season_id: Optional[str], era: Dict[str, Any], region_id: str) -> models.WorldRegionState:
    row = (
        await session.execute(
            select(models.WorldRegionState).where(
                models.WorldRegionState.season_id == season_id,
                models.WorldRegionState.region_id == region_id,
            )
        )
    ).scalar_one_or_none()
    if row is not None:
        return row
    # 确定性初始值：不同地点不同，不调用随机数（便于回放/测试）。
    seed = int(hashlib.sha256((str(era["moduleId"]) + ":" + region_id).encode("utf-8")).hexdigest()[:8], 16)
    row = models.WorldRegionState(
        id=new_id("wrs"), season_id=season_id, module_id=str(era["moduleId"]), region_id=region_id,
        era_tag=str((era.get("eraTag") or "pre_qin")), prosperity=round(0.35 + (seed % 400) / 1000.0, 3),
        security=round(0.35 + ((seed >> 8) % 400) / 1000.0, 3), mood=round(0.4 + ((seed >> 16) % 300) / 1000.0, 3),
        population=80 + (seed % 900), resources={"grain": 0.5 + (seed % 100) / 200.0},
    )
    try:
        async with session.begin_nested():
            session.add(row)
            await session.flush()
    except IntegrityError:
        # 多 worker 同时首次访问同一地区：另一进程已插入，重查即可。
        row = (
            await session.execute(
                select(models.WorldRegionState).where(
                    models.WorldRegionState.season_id == season_id,
                    models.WorldRegionState.region_id == region_id,
                )
            )
        ).scalar_one()
    return row


def _state_payload(row: models.WorldRegionState) -> Dict[str, Any]:
    return {
        "prosperity": round(float(row.prosperity or 0), 2),
        "security": round(float(row.security or 0), 2),
        "mood": round(float(row.mood or 0), 2),
        "population": int(row.population or 0),
        "resources": dict(row.resources or {}),
        "updatedAt": _aware(row.updated_at).isoformat() if _aware(row.updated_at) else None,
    }


async def local_history(session: AsyncSession, char: models.Character, game_seconds: int, limit: int = 8) -> List[Dict[str, Any]]:
    """当前地区/天下最近发生的事；只读地方志，不暴露私人事件。"""
    era = era_context(char, game_seconds)
    current = current_region(char, game_seconds)
    rows = list(
        (
            await session.execute(
                select(models.ChronicleEntry).where(
                    (models.ChronicleEntry.scope == "world")
                    | ((models.ChronicleEntry.scope == "locality") & (models.ChronicleEntry.place_id == current["regionId"]))
                ).order_by(models.ChronicleEntry.created_at.desc()).limit(limit)
            )
        ).scalars().all()
    )
    return [
        {"title": r.title, "body": r.body[:220], "gameYear": int(r.game_year or 0),
         "scope": r.scope, "placeId": r.place_id}
        for r in rows
    ]


async def adjust_region_state(
    session: AsyncSession, *, season_id: Optional[str], era: Dict[str, Any], region_id: str,
    prosperity: float = 0.0, security: float = 0.0, mood: float = 0.0,
) -> models.WorldRegionState:
    row = await _region_state(session, season_id, era, region_id)
    row.prosperity = round(min(1.0, max(0.0, float(row.prosperity or 0.0) + float(prosperity))), 3)
    row.security = round(min(1.0, max(0.0, float(row.security or 0.0) + float(security))), 3)
    row.mood = round(min(1.0, max(0.0, float(row.mood or 0.0) + float(mood))), 3)
    row.updated_at = now_utc()
    await session.flush()
    return row


async def discover_region(
    session: AsyncSession, char: models.Character, *, module_id: str, region_id: str
) -> bool:
    row = (
        await session.execute(
            select(models.WorldDiscovery).where(
                models.WorldDiscovery.character_id == char.id,
                models.WorldDiscovery.region_id == region_id,
            )
        )
    ).scalar_one_or_none()
    if row is not None:
        return False
    try:
        async with session.begin_nested():
            session.add(models.WorldDiscovery(
                id=new_id("wd"), character_id=char.id, module_id=module_id, region_id=region_id,
            ))
            await session.flush()
    except IntegrityError:
        return False
    return True


async def discovered_ids(session: AsyncSession, char: models.Character) -> set:
    rows = (await session.execute(
        select(models.WorldDiscovery.region_id).where(models.WorldDiscovery.character_id == char.id)
    )).scalars().all()
    return {str(x) for x in rows if x}


async def active_season_id(session: AsyncSession) -> Optional[str]:
    try:
        from . import season
        row = await season.active_or_none(session)
        return row.id if row is not None else None
    except Exception:
        return None


async def invalidate_map_cache(char: models.Character) -> None:
    try:
        from . import realtime

        for locale in ("zh", "en"):
            for line in (1, 2, 3):
                await realtime.cache_delete("world:map:{}:{}:{}".format(char.id, locale, line))
    except Exception:
        pass


def line_of(char: models.Character) -> int:
    try:
        value = int((char.attributes or {}).get("worldLine") or 1)
    except Exception:
        value = 1
    return max(1, min(3, value))


async def line_counts(session: AsyncSession, era: Dict[str, Any], region_id: str) -> Dict[int, int]:
    cutoff = now_utc() - timedelta(seconds=ONLINE_WINDOW_SECONDS)
    rows = list((await session.execute(
        select(models.WorldPresence.meta).where(
            models.WorldPresence.module_id == era["moduleId"],
            models.WorldPresence.location_id == region_id,
            models.WorldPresence.online.is_(True),
            models.WorldPresence.last_seen_at >= cutoff,
        )
    )).scalars().all())
    out = {1: 0, 2: 0, 3: 0}
    for meta in rows:
        try:
            line = max(1, min(3, int((meta or {}).get("line") or 1)))
        except Exception:
            line = 1
        out[line] = out.get(line, 0) + 1
    return out


def set_line(char: models.Character, line: int) -> int:
    line = max(1, min(3, int(line)))
    attrs = dict(char.attributes or {})
    attrs["worldLine"] = line
    char.attributes = attrs
    return line


async def touch_presence(
    session: AsyncSession,
    char: models.Character,
    player_id: str,
    *,
    game_seconds: int,
    activity: Optional[str] = None,
    party_id: Optional[str] = None,
    min_interval_seconds: int = 0,
) -> models.WorldPresence:
    era = era_context(char, game_seconds)
    region = current_region(char, game_seconds)
    row = (
        await session.execute(
            select(models.WorldPresence).where(models.WorldPresence.character_id == char.id)
        )
    ).scalar_one_or_none()
    now = now_utc()
    line = line_of(char)
    if row is None:
        row = models.WorldPresence(
            id=new_id("wp"), character_id=char.id, player_id=player_id,
            location_id=region["regionId"], module_id=era["moduleId"],
            activity=(activity or "行路")[:32], online=True, party_id=party_id,
            last_seen_at=now, entered_at=now, meta={"line": line},
        )
        try:
            async with session.begin_nested():
                session.add(row)
                await session.flush()
        except IntegrityError:
            row = (
                await session.execute(
                    select(models.WorldPresence).where(models.WorldPresence.character_id == char.id)
                )
            ).scalar_one()
            row.last_seen_at = now
            row.online = True
    else:
        desired_activity = (activity or row.activity or "行路")[:32]
        if (
            min_interval_seconds > 0
            and row.online
            and row.location_id == region["regionId"]
            and row.module_id == era["moduleId"]
            and row.activity == desired_activity
            and row.party_id == party_id
            and int((row.meta or {}).get("line") or 1) == line
            and _aware(row.last_seen_at) is not None
            and (now - _aware(row.last_seen_at)).total_seconds() < int(min_interval_seconds)
        ):
            return row
        row.player_id = player_id
        row.location_id = region["regionId"]
        row.module_id = era["moduleId"]
        row.activity = (activity or row.activity or "行路")[:32]
        row.online = True
        row.party_id = party_id
        row.last_seen_at = now
        row.meta = {**(row.meta or {}), "line": line}
    await session.flush()
    return row


async def online_players(session: AsyncSession, era: Dict[str, Any], region_id: str, *, limit: int = 60, line: int = 1) -> List[Dict[str, Any]]:
    cutoff = now_utc() - timedelta(seconds=ONLINE_WINDOW_SECONDS)
    rows = list(
        (
            await session.execute(
                select(models.WorldPresence, models.Character)
                .join(models.Character, models.Character.id == models.WorldPresence.character_id)
                .where(models.WorldPresence.module_id == era["moduleId"])
                .where(models.WorldPresence.location_id == region_id)
                .where(models.WorldPresence.online.is_(True))
                .where(models.WorldPresence.last_seen_at >= cutoff)
                .order_by(models.WorldPresence.last_seen_at.desc())
                .limit(limit)
            )
        ).all()
    )
    out = []
    for presence, char in rows:
        if int((presence.meta or {}).get("line") or 1) != int(line):
            continue
        last = _aware(presence.last_seen_at) or now_utc()
        out.append({
            "characterId": char.id,
            "name": char.name,
            "gender": char.gender,
            "ageGy": round(float(char.age_gy or 0), 1),
            "activity": presence.activity,
            "partyId": presence.party_id,
            "lastSeenSeconds": max(0, int((now_utc() - last).total_seconds())),
            "isNpc": bool(char.is_npc),
        })
    return out


def _party_members_payload(rows: List[Tuple[models.PartyMember, models.Character]]) -> List[Dict[str, Any]]:
    return [
        {
            "characterId": c.id, "name": c.name, "gender": c.gender,
            "ageGy": round(float(c.age_gy or 0), 1), "role": m.role,
        }
        for m, c in rows
    ]


async def party_rows(session: AsyncSession, party_id: str) -> List[Tuple[models.PartyMember, models.Character]]:
    return list(
        (
            await session.execute(
                select(models.PartyMember, models.Character)
                .join(models.Character, models.Character.id == models.PartyMember.character_id)
                .where(models.PartyMember.party_id == party_id, models.PartyMember.state == "active")
                .order_by(models.PartyMember.joined_at)
            )
        ).all()
    )


async def party_payload(session: AsyncSession, party: models.Party) -> Dict[str, Any]:
    members = await party_rows(session, party.id)
    return {
        "partyId": party.id,
        "name": party.name,
        "purpose": party.purpose,
        "leaderCharacterId": party.leader_character_id,
        "locationId": party.location_id,
        "maxMembers": int(party.max_members),
        "state": party.state,
        "members": _party_members_payload(members),
        "createdAt": _aware(party.created_at).isoformat() if _aware(party.created_at) else None,
    }


async def my_party(session: AsyncSession, char: models.Character) -> Optional[models.Party]:
    member = (
        await session.execute(
            select(models.PartyMember).where(
                models.PartyMember.character_id == char.id,
                models.PartyMember.state == "active",
            )
        )
    ).scalar_one_or_none()
    if member is None:
        return None
    party = await session.get(models.Party, member.party_id)
    if party is None or party.state == "disbanded":
        return None
    return party


async def recent_chat(
    session: AsyncSession,
    *,
    module_id: str,
    location_id: str,
    party_id: Optional[str] = None,
    channel: str = "local",
    limit: int = 50,
    line: int = 1,
) -> List[Dict[str, Any]]:
    q = select(models.WorldChatMessage).where(models.WorldChatMessage.channel == channel)
    if channel == "party":
        if not party_id:
            return []
        q = q.where(models.WorldChatMessage.party_id == party_id)
    else:
        q = q.where(
            models.WorldChatMessage.module_id == module_id,
            models.WorldChatMessage.location_id == location_id,
        )
    rows = list((await session.execute(q.order_by(models.WorldChatMessage.created_at.desc()).limit(limit * 3))).scalars().all())
    if channel != "party":
        rows = [m for m in rows if int((m.meta or {}).get("line") or 1) == int(line)]
    rows = rows[:limit]
    rows.reverse()
    return [
        {
            "messageId": m.id,
            "channel": m.channel,
            "characterId": m.character_id,
            "name": m.speaker_name,
            "text": m.text,
            "gameSeconds": int(m.game_seconds or 0),
            "createdAt": _aware(m.created_at).isoformat() if _aware(m.created_at) else None,
        }
        for m in rows
    ]


async def append_chat(
    session: AsyncSession,
    *,
    char: models.Character,
    era: Dict[str, Any],
    region_id: str,
    channel: str,
    party_id: Optional[str],
    text: str,
    game_seconds: int,
) -> models.WorldChatMessage:
    text = " ".join(str(text or "").split())[:MAX_CHAT]
    if not text:
        raise ValueError("EMPTY_TEXT")
    row = models.WorldChatMessage(
        id=new_id("wc"), channel=channel, module_id=str(era["moduleId"]),
        location_id=region_id, party_id=party_id, character_id=char.id,
        speaker_name=char.name, text=text, game_seconds=int(game_seconds),
        meta={"line": line_of(char)},
    )
    session.add(row)
    await session.flush()
    return row


async def world_map_payload(
    session: AsyncSession, char: models.Character, player_id: str, game_seconds: int, locale: str = "zh"
) -> Dict[str, Any]:
    era = era_context(char, game_seconds)
    rows = _module_rows(era["moduleId"])
    current = current_region(char, game_seconds)
    try:
        from . import sublocations as subloc_mod
        current_district = subloc_mod.current(char, current)
        current_districts = subloc_mod.for_region(current)
        visited_ids = set(str(x) for x in ((char.attributes or {}).get("visitedDistricts") or []))
        for _d in current_districts:
            _d["visited"] = _d["districtId"] in visited_ids
        if current_district:
            current_district = dict(current_district)
            current_district["ambient"] = subloc_mod.ambient(current, current_district, game_seconds, locale)
            current_district["affair"] = subloc_mod.affair(current, current_district, locale)
    except Exception:
        current_district = {}
        current_districts = []
    season_id = await active_season_id(session)
    states: Dict[str, Dict[str, Any]] = {}
    online_counts: Dict[str, int] = {}
    cutoff = now_utc() - timedelta(seconds=ONLINE_WINDOW_SECONDS)
    line = line_of(char)
    presence_rows = list(
        (
            await session.execute(
                select(models.WorldPresence).where(
                    models.WorldPresence.module_id == era["moduleId"],
                    models.WorldPresence.online.is_(True),
                    models.WorldPresence.last_seen_at >= cutoff,
                )
            )
        ).scalars().all()
    )
    line_counts_map: Dict[int, int] = {1: 0, 2: 0, 3: 0}
    for p in presence_rows:
        try:
            ln = max(1, min(3, int((p.meta or {}).get("line") or 1)))
        except Exception:
            ln = 1
        line_counts_map[ln] = line_counts_map.get(ln, 0) + 1
        if ln != line:
            continue
        online_counts[p.location_id] = online_counts.get(p.location_id, 0) + 1
    for r in rows:
        state = await _region_state(session, season_id, era, r["regionId"])
        states[r["regionId"]] = _state_payload(state)
    discovered = await discovered_ids(session, char)
    payload_rows = []
    for r in rows:
        item = _region_payload(r, locale)
        item["state"] = states.get(r["regionId"], {})
        item["onlineCount"] = int(online_counts.get(r["regionId"], 0))
        item["current"] = r["regionId"] == current["regionId"]
        item["discovered"] = r["regionId"] in discovered
        payload_rows.append(item)
    my_party_row = await my_party(session, char)
    party_rows_ = list(
        (
            await session.execute(
                select(models.Party).where(
                    models.Party.module_id == era["moduleId"],
                    models.Party.location_id == current["regionId"],
                    models.Party.state == "open",
                ).order_by(models.Party.updated_at.desc()).limit(12)
            )
        ).scalars().all()
    )
    nearby_parties = [await party_payload(session, p) for p in party_rows_ if my_party_row is None or p.id != my_party_row.id]
    association = None
    association_payload = None
    nearby_associations = []
    try:
        from . import associations as assoc_mod
        association = await assoc_mod.my_association(session, char)
        assoc_rows = list(
            (
                await session.execute(
                    select(models.WorldAssociation).where(
                        models.WorldAssociation.module_id == era["moduleId"],
                        models.WorldAssociation.region_id == current["regionId"],
                        models.WorldAssociation.state == "open",
                    ).order_by(models.WorldAssociation.updated_at.desc()).limit(12)
                )
            ).scalars().all()
        )
        association_payload = await assoc_mod.payload(session, association, locale) if association else None
        if association is not None:
            association_payload["projects"] = [assoc_mod.project_payload(x) for x in await assoc_mod.list_projects(session, association.id)]
        nearby_associations = [
            await assoc_mod.payload(session, a, locale) for a in assoc_rows
            if association is None or a.id != association.id
        ]
    except Exception:
        association_payload = None
        nearby_associations = []
    livelihood = {}
    try:
        from . import protocol as _protocol, society as _society, worldwork as _worldwork
        _social = await _protocol.social_state(session, char)
        _occ = _society.current_occupation(char, _social.get("rank") or "commoner")
        _action = _worldwork.WORK_BY_OCCUPATION.get(_occ)
        livelihood = {
            "occupation": _occ,
            "label": _society.OCCUPATIONS.get(_occ, {}).get("zh", _occ),
            "action": _action,
            "actionLabel": _worldwork.ACTION_META.get(_action, ("营生", "Work"))[0] if _action else "",
        }
    except Exception:
        livelihood = {}
    season_event = None
    try:
        from . import season_events as season_event_mod
        season_event_row = await season_event_mod.ensure_event(session, char, game_seconds)
        season_event = season_event_mod.payload(season_event_row, locale) if season_event_row else None
    except Exception:
        season_event = None
    contacts = []
    try:
        from . import worldcontacts as contact_mod
        contacts = await contact_mod.list_contacts(session, char, game_seconds)
    except Exception:
        contacts = []
    feed = []
    try:
        feed = await local_history(session, char, game_seconds)
    except Exception:
        feed = []
    tasks = []
    try:
        from . import worldtasks as task_mod
        tasks = [task_mod.payload(t, locale) for t in await task_mod.ensure_tasks(session, char, game_seconds)]
    except Exception:
        tasks = []
    market_listings = []
    my_listings = []
    try:
        from . import worldtrade as trade_mod
        market_listings = [trade_mod.payload(r, locale) for r in await trade_mod.listings(session, char, game_seconds)]
        my_listings = [trade_mod.payload(r, locale) for r in await trade_mod.my_listings(session, char)]
    except Exception:
        market_listings = []
        my_listings = []
    community_event = None
    try:
        from . import community as community_mod
        community_event = community_mod.state(await community_mod.ensure(session, char, game_seconds))
    except Exception:
        community_event = None
    public_event = None
    try:
        from . import publicevents as public_event_mod
        public_event = await public_event_mod.current(session, char, game_seconds, locale)
    except Exception:
        public_event = None
    notice_rows = list(
        (
            await session.execute(
                select(models.BoardPost).where(models.BoardPost.location_id == current["regionId"])
                .order_by(models.BoardPost.game_seconds.desc()).limit(6)
            )
        ).scalars().all()
    )
    inv = await list_party_invites(session, char)
    return {
        "era": era,
        "module": {
            "moduleId": era["moduleId"], "dynasty": era["dynasty"], "stage": era["stage"],
            "startYear": era["startYear"], "endYear": era["endYear"],
        },
        "current": {**_region_payload(current, locale), "state": states.get(current["regionId"], {})},
        "regions": payload_rows,
        "onlineCount": len(presence_rows), "line": line, "maxLines": 3, "lineCounts": line_counts_map,
        "district": current_district, "districts": current_districts,
        "visitedCount": sum(1 for _d in current_districts if _d.get("visited")),
        "exploredCount": len(discovered),
        "regionCount": len(rows),
        "party": await party_payload(session, my_party_row) if my_party_row is not None else None,
        "partyInvites": inv,
        "parties": nearby_parties,
        "community": community_event,
        "publicEvent": public_event,
        "association": association_payload,
        "associations": nearby_associations,
        "tasks": tasks,
        "feed": feed,
        "contacts": contacts,
        "seasonEvent": season_event,
        "livelihood": livelihood,
        "marketListings": market_listings,
        "myListings": my_listings,
        "notices": [
            {"postId": n.id, "author": n.author_label, "text": n.text[:160], "gameSeconds": int(n.game_seconds or 0)}
            for n in notice_rows
        ],
        "rules": {
            "sharedRealm": timeline.realm_key(char),
            "travel": "只能走相邻都邑；同行由队长带领。",
            "chat": "本地频道仅同地可见；跨地请用信件。",
        },
    }


async def invite_to_party(
    session: AsyncSession, char: models.Character, party_id: str, target_id: str, game_seconds: int
) -> models.PartyInvite:
    party = await session.get(models.Party, party_id)
    if party is None or party.state != "open":
        raise ValueError("NO_PARTY")
    if party.leader_character_id != char.id:
        raise ValueError("NOT_LEADER")
    target = await session.get(models.Character, target_id)
    if target is None or target.is_npc or target.life_state not in ("alive", "dying"):
        raise ValueError("NO_TARGET")
    if target.id == char.id:
        raise ValueError("SELF")
    current = current_region(char, game_seconds)
    target_region = current_region(target, game_seconds)
    if current["regionId"] != target_region["regionId"]:
        raise ValueError("REMOTE")
    if await my_party(session, target) is not None:
        raise ValueError("TARGET_IN_PARTY")
    existing = (
        await session.execute(
            select(models.PartyInvite).where(
                models.PartyInvite.party_id == party.id,
                models.PartyInvite.invitee_character_id == target.id,
                models.PartyInvite.status == "pending",
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ValueError("ALREADY_INVITED")
    row = models.PartyInvite(
        id=new_id("pinv"), party_id=party.id, inviter_character_id=char.id,
        invitee_character_id=target.id, status="pending",
    )
    session.add(row)
    await session.flush()
    return row


async def list_party_invites(session: AsyncSession, char: models.Character) -> List[Dict[str, Any]]:
    rows = list(
        (
            await session.execute(
                select(models.PartyInvite).where(
                    models.PartyInvite.invitee_character_id == char.id,
                    models.PartyInvite.status == "pending",
                ).order_by(models.PartyInvite.created_at.desc())
            )
        ).scalars().all()
    )
    out = []
    for row in rows:
        party = await session.get(models.Party, row.party_id)
        inviter = await session.get(models.Character, row.inviter_character_id)
        out.append({
            "inviteId": row.id, "partyId": row.party_id,
            "partyName": party.name if party else "同行",
            "inviterName": inviter.name if inviter else "",
        })
    return out


async def respond_party_invite(
    session: AsyncSession, char: models.Character, invite_id: str, accept: bool, game_seconds: int
) -> Dict[str, Any]:
    row = await session.get(models.PartyInvite, invite_id)
    if row is None or row.status != "pending" or row.invitee_character_id != char.id:
        raise ValueError("NO_INVITE")
    if not accept:
        row.status = "declined"
        row.responded_at = models.utcnow()
        await session.flush()
        return {"accepted": False, "inviteId": row.id}
    if await my_party(session, char) is not None:
        raise ValueError("ALREADY_IN_PARTY")
    party = await session.get(models.Party, row.party_id)
    if party is None or party.state != "open":
        raise ValueError("NO_PARTY")
    members = await party_rows(session, party.id)
    if len(members) >= int(party.max_members):
        raise ValueError("FULL")
    current = current_region(char, game_seconds)
    if party.location_id != current["regionId"]:
        raise ValueError("REMOTE")
    row.status = "accepted"
    row.responded_at = models.utcnow()
    session.add(models.PartyMember(id=new_id("pm"), party_id=party.id, character_id=char.id, role="member", state="active"))
    await touch_presence(session, char, char.player_id or "", game_seconds=game_seconds, activity="入队", party_id=party.id)
    await session.flush()
    return {"accepted": True, "inviteId": row.id, "partyId": party.id}


async def cancel_party_invite(session: AsyncSession, char: models.Character, invite_id: str) -> bool:
    row = await session.get(models.PartyInvite, invite_id)
    if row is None or row.status != "pending":
        raise ValueError("NO_INVITE")
    party = await session.get(models.Party, row.party_id)
    if party is None or party.leader_character_id != char.id:
        raise ValueError("NOT_LEADER")
    row.status = "cancelled"
    await session.flush()
    return True
