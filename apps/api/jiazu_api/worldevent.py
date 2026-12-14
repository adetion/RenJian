"""天下大事：跨地域的赛季级公共事件，用赛季 config JSON 存状态。

同一赛季窗口可并发两件大事（如大河工役 + 边警）；全部使用同一套
阶段/份子/结算逻辑，不新增表。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from . import announcements, models, season as season_mod
from .repositories import new_id

GS_DAY = 86_400
GS_YEAR = 31_556_952
PERIOD_DAYS = 30
COST_BEI = 3.0

# 乡绅垫资的占位键：与角色 ID（new_id 前缀）不可能冲突，避免玩家恰好叫「乡绅」串账。
GENTRY_KEY = "__gentry__"

TEMPLATES = [
    {"id": "riverworks", "zh": "大河工役", "en": "Great river works", "target": 45.0, "effectZh": "沿河州县丰歉", "effectEn": "river provinces", "field": "prosperity"},
    {"id": "locust", "zh": "蝗灾", "en": "Locust plague", "target": 36.0, "effectZh": "各州丰歉", "effectEn": "regional harvests", "field": "prosperity"},
    {"id": "border_alert", "zh": "边警", "en": "Border alarm", "target": 42.0, "effectZh": "边防治安", "effectEn": "frontier security", "field": "security"},
    {"id": "plague", "zh": "疫病", "en": "Epidemic", "target": 48.0, "effectZh": "各地民心", "effectEn": "public morale", "field": "mood"},
]


def _module_id_for(gs: int) -> str:
    try:
        from . import stages

        return str(stages.module_for(int(gs) // GS_YEAR).get("moduleId") or "")
    except Exception:
        return ""


# 朝代风味：只改「天下大事」的叫法，不改目标/份子/结算机制。
_MODULE_EVENT_FLAVOR: Dict[str, Dict[str, Tuple[str, str]]] = {
    "western_han": {"border_alert": ("匈奴边警", "Xiongnu frontier alarm")},
    "eastern_han": {"locust": ("蝗蝻蔽野", "locusts darkening the fields"), "plague": ("大疫", "a great epidemic")},
    "tang": {"border_alert": ("河朔边警", "frontier alarm in Hebei"), "riverworks": ("疏浚漕渠", "dredging the grain canals")},
    "northern_song": {"border_alert": ("北境边警", "northern frontier alarm"), "riverworks": ("修治河防", "repairing the river dikes")},
    "southern_song": {"border_alert": ("江淮边警", "alarm along the Huai"), "riverworks": ("修筑圩岸", "building polder banks")},
    "ming": {"riverworks": ("修治黄河", "taming the Yellow River"), "border_alert": ("九边烽燧", "beacon fires on the Nine Garrisons"), "plague": ("大疫", "a great epidemic")},
    "qing": {"riverworks": ("南河大工", "the great southern river works"), "border_alert": ("西北边警", "northwest frontier alarm")},
}


def _flavor(tpl: Dict[str, Any], module_id: str) -> Dict[str, Any]:
    out = dict(tpl)
    ov = _MODULE_EVENT_FLAVOR.get(module_id, {}).get(str(tpl.get("id") or ""))
    if ov:
        out["zh"], out["en"] = ov
        out["flavorModule"] = module_id
    return out


def _period(gs: int) -> int:
    return int(int(gs) // (PERIOD_DAYS * GS_DAY))


async def _season(session: AsyncSession) -> Optional[models.Season]:
    return await season_mod.active_or_none(session)


def _make(tpl: Dict[str, Any], period: int, slot: int) -> Dict[str, Any]:
    return {"period": period, "slot": slot, **tpl, "fund": 0.0, "resolved": False}


def _ensure_events(season: models.Season, gs: int) -> List[Dict[str, Any]]:
    config = dict(season.config or {})
    events = config.get("world_events")
    if not isinstance(events, list) or not events:
        old = config.get("world_event")
        events = [old] if isinstance(old, dict) and old.get("period") == _period(gs) else []
    events = [dict(e) for e in events if isinstance(e, dict)]
    period = _period(gs)
    if not events or int(events[0].get("period") or -1) != period:
        history = list(config.get("world_event_history") or [])
        history.extend(dict(e) for e in events if isinstance(e, dict))
        config["world_event_history"] = history[-8:]
        module_id = _module_id_for(gs)
        events = [
            _make(_flavor(TEMPLATES[period % len(TEMPLATES)], module_id), period, 0),
            _make(_flavor(TEMPLATES[(period + 2) % len(TEMPLATES)], module_id), period, 1),
        ]
    elif len(events) < 2:
        # 旧版赛季只存了一件大事：保留其进度，补第二件并发大事。
        events.append(_make(_flavor(TEMPLATES[(period + 2) % len(TEMPLATES)], _module_id_for(gs)), period, 1))
    config["world_events"] = events
    config.pop("world_event", None)
    season.config = config
    flag_modified(season, "config")
    return events


def _phase(ev: Dict[str, Any]) -> Dict[str, str]:
    if ev.get("resolved"):
        return {"id": "resolved", "zh": "结算", "en": "Resolved"}
    fund = float(ev.get("fund") or 0)
    target = max(1.0, float(ev.get("target") or 1))
    ratio = fund / target
    if ratio < 0.25:
        return {"id": "omen", "zh": "征兆", "en": "Omen"}
    if ratio < 0.60:
        return {"id": "outbreak", "zh": "爆发", "en": "Outbreak"}
    return {"id": "response", "zh": "应对", "en": "Response"}


def _payload(ev: Dict[str, Any], en: bool, my_id: str = "") -> Dict[str, Any]:
    phase = _phase(ev)
    target = float(ev.get("target") or 0)
    fund = round(float(ev.get("fund") or 0), 2)
    names = ev.get("contributor_names") or {}
    contributors = ev.get("contributors") or {}

    def _name(key: str) -> str:
        return str(names.get(key) or ("乡绅" if key == GENTRY_KEY else key))

    return {
        "active": not bool(ev.get("resolved")),
        "id": ev.get("id"),
        "label": ev.get("en") if en else ev.get("zh"),
        "phase": phase["en"] if en else phase["zh"],
        "phaseId": phase["id"],
        "target": target,
        "fund": fund,
        "progress": round(min(1.0, fund / target), 3) if target else 0.0,
        "costBei": COST_BEI,
        "effect": ev.get("effectEn") if en else ev.get("effectZh"),
        "resolved": bool(ev.get("resolved")),
        "period": ev.get("period"),
        "slot": ev.get("slot", 0),
        "contributors": len(contributors),
        "topContributors": [
            {"name": _name(k), "amount": round(float(v), 2)}
            for k, v in sorted(contributors.items(), key=lambda kv: -float(kv[1]))[:3]
        ],
        "myContribution": round(float(contributors.get(my_id) or 0), 2),
    }


async def tick(session: AsyncSession, char: models.Character, gs: int) -> bool:
    """乡绅缓慢垫资，最多推进到目标 60%，避免单人赛季大事永远卡住；不自动结算。"""
    season = await _season(session)
    if season is None:
        return False
    events = _ensure_events(season, gs)
    changed = False
    for ev in events:
        if ev.get("resolved"):
            continue
        target = float(ev.get("target") or 0)
        fund = float(ev.get("fund") or 0)
        cap = target * 0.6
        if target <= 0 or fund >= cap:
            continue
        last = int(ev.get("lastNpcGs") or ev.get("period") or 0)
        if gs - last < 12 * 3600:
            continue
        steps = min(4, max(1, (gs - last) // (12 * 3600)))
        amount = min(cap - fund, steps * 0.5)
        if amount <= 0:
            continue
        old_phase = _phase(ev)["id"]
        ev["fund"] = round(fund + amount, 2)
        contributors = dict(ev.get("contributors") or {})
        names = dict(ev.get("contributor_names") or {})
        contributors[GENTRY_KEY] = round(float(contributors.get(GENTRY_KEY) or 0) + amount, 2)
        names[GENTRY_KEY] = "乡绅"
        ev["contributors"] = contributors
        ev["contributor_names"] = names
        ev["lastNpcGs"] = int(gs)
        new_phase = _phase(ev)["id"]
        if new_phase != old_phase:
            try:
                phase_zh = {"omen": "征兆", "outbreak": "爆发", "response": "应对", "resolved": "结算"}.get(new_phase, new_phase)
                await announcements.announce(session, module_id=str(season.era_tag or ""), text="乡绅垫资，天下大事「{}」进入{}。".format(ev.get("zh") or ev.get("id") or "", phase_zh), game_seconds=int(gs))
            except Exception:
                pass
        changed = True
    if changed:
        config = dict(season.config or {})
        config["world_events"] = events
        season.config = config
        flag_modified(season, "config")
        await session.flush()
    return changed


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    season = await _season(session)
    if season is None:
        return {"active": False, "reason": "no season", "events": []}
    events = _ensure_events(season, gs)
    en = locale == "en"
    items = [_payload(ev, en, char.id) for ev in events]
    first = items[0] if items else {"active": False}
    history = [
        _payload(dict(e), en, char.id) for e in (season.config or {}).get("world_event_history", [])
        if isinstance(e, dict) and e.get("period") != _period(gs)
    ][-6:]
    return {
        **first,
        "active": any(x["active"] for x in items),
        "events": items,
        "history": history,
        "maxConcurrent": len(items),
        "locale": locale,
    }


async def contribute(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh", event_id: str = "", kind: str = "money") -> Dict[str, Any]:
    season = await _season(session)
    if season is None:
        raise ValueError("NO_SEASON")
    events = _ensure_events(season, gs)
    target = None
    for ev in events:
        if ev.get("resolved"):
            continue
        if event_id and ev.get("id") != event_id:
            continue
        target = ev
        break
    if target is None:
        raise ValueError("RESOLVED")
    old_phase = _phase(target)["id"]
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    kind = kind if kind in ("money", "grain", "labor") else "money"
    cost = COST_BEI if kind == "money" else 2.0
    if kind == "money":
        if float(household.wealth_bei or 0) < cost:
            raise ValueError("NOT_ENOUGH")
        household.wealth_bei = round(float(household.wealth_bei or 0) - cost, 2)
    elif kind == "grain":
        if float(household.grain_dou or 0) < cost:
            raise ValueError("NOT_ENOUGH_GRAIN")
        household.grain_dou = round(float(household.grain_dou or 0) - cost, 2)
    else:
        act = dict((char.attributes or {}).get("activity") or {})
        fatigue = int(act.get("fatigue") or 0)
        if fatigue >= 99:
            raise ValueError("TOO_TIRED")
        act["fatigue"] = min(100, fatigue + 8)
        act["sceneSeconds"] = int(act.get("sceneSeconds") or int(gs)) + 3600
        attrs0 = dict(char.attributes or {})
        attrs0["activity"] = act
        char.attributes = attrs0
    target["fund"] = round(float(target.get("fund") or 0) + cost, 2)
    contributors = dict(target.get("contributors") or {})
    names = dict(target.get("contributor_names") or {})
    contributors[str(char.id)] = round(float(contributors.get(str(char.id)) or 0) + cost, 2)
    names[str(char.id)] = str(char.name)
    target["contributors"] = contributors
    target["contributor_names"] = names
    resolved = float(target["fund"]) >= float(target.get("target") or 0)
    target["resolved"] = resolved
    if resolved and not target.get("chronicleWritten"):
        try:
            session.add(models.ChronicleEntry(
                id=new_id("ce"), scope="realm", place_id=None, character_id=None,
                title="天下大事·{}".format(target.get("zh") or target.get("id") or ""),
                body="份子 {} / {}；{} 人出力；{}。".format(
                    target.get("fund"), target.get("target"),
                    len(target.get("contributors") or {}), target.get("effectZh") or "",
                ),
                game_year=int(int(gs) // 31_556_952),
            ))
            target["chronicleWritten"] = True
        except Exception:
            pass
    if resolved and not target.get("effectsApplied"):
        try:
            field = str(target.get("field") or "prosperity")
            rows = list((await session.execute(select(models.WorldRegionState).where(models.WorldRegionState.season_id == season.id))).scalars().all())
            for row in rows:
                setattr(row, field, min(1.0, float(getattr(row, field, 0.5) or 0.5) + 0.02))
        except Exception:
            pass
        try:
            from . import society as _society
            names = target.get("contributor_names") or {}
            ranked = sorted((target.get("contributors") or {}).items(), key=lambda kv: -float(kv[1]))
            for rank, (cid, amount) in enumerate(ranked[:40]):
                if cid == GENTRY_KEY:
                    continue
                row = await session.get(models.Character, cid)
                if row is not None:
                    honor = 2 if rank < 3 else 1
                    await _society.add_reputation(session, row, honor=honor)
                    try:
                        session.add(models.Letter(
                            id=new_id("le"), from_character_id=None, to_character_id=row.id,
                            sender_label="官府", from_location_id=None, body="天下大事「{}」已了。你出力 {}，名望 +{}。".format(target.get("zh") or target.get("id") or "", amount, honor),
                            locale="zh", game_seconds=int(gs), read=False,
                        ))
                    except Exception:
                        pass
        except Exception:
            pass
        target["effectsApplied"] = True
    new_phase = _phase(target)["id"]
    if new_phase != old_phase:
        label = target.get("zh") or target.get("id") or "天下大事"
        phase_zh = {"omen": "征兆", "outbreak": "爆发", "response": "应对", "resolved": "结算"}.get(new_phase, new_phase)
        try:
            await announcements.announce(session, module_id=str(season.era_tag or ""), text="天下大事「{}」进入{}。".format(label, phase_zh), game_seconds=int(gs))
        except Exception:
            pass
    config = dict(season.config or {})
    config["world_events"] = events
    season.config = config
    flag_modified(season, "config")
    await session.flush()
    attrs = dict(char.attributes or {})
    soc = dict(attrs.get("society") or {})
    rep = dict(soc.get("reputation") or {})
    rep["local"] = min(100, int(rep.get("local", 50) or 50) + 1)
    rep["honor"] = min(100, int(rep.get("honor", 50) or 50) + (2 if resolved else 0))
    soc["reputation"] = rep
    attrs["society"] = soc
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="world_event.contribute", payload={"id": target.get("id"), "fund": target.get("fund"), "resolved": resolved, "kind": kind, "cost": cost}, game_seconds=int(gs)))
    en = locale == "en"
    text = ("The realm's great work is done." if resolved else "You gave to the realm's great work.") if en else ("天下大事凑齐了；这一回，史册上会记一笔。" if resolved else ("你为天下大事出了一份粮；还差一些。" if kind == "grain" else ("你为天下大事出了一工；还差一些。" if kind == "labor" else "你为天下大事出了一份；还差一些。")))
    return {"text": text, "resolved": resolved, "state": await current(session, char, gs, locale)}


async def leaderboard(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh", limit: int = 10) -> Dict[str, Any]:
    season = await _season(session)
    if season is None:
        return {"active": False, "rows": []}
    events = _ensure_events(season, gs)
    config = dict(season.config or {})
    history = list(config.get("world_event_history") or [])
    all_events = [e for e in events if isinstance(e, dict)] + [e for e in history if isinstance(e, dict)]
    agg: Dict[str, Dict[str, Any]] = {}
    for ev in all_events:
        names = ev.get("contributor_names") or {}
        for cid, amount in (ev.get("contributors") or {}).items():
            disp = str(names.get(cid) or ("乡绅" if cid == GENTRY_KEY else cid))
            row = agg.setdefault(str(cid), {"name": disp, "amount": 0.0, "events": 0})
            row["amount"] = round(float(row["amount"]) + float(amount or 0), 2)
            row["events"] += 1
    rows = sorted(agg.values(), key=lambda x: (-float(x["amount"]), str(x["name"])))[: max(1, min(30, int(limit)))]
    return {"active": bool(rows), "rows": rows, "locale": locale}
