"""地方公共事件：饥荒/匪患/疫病，多人共同出资解决。

状态存在 WorldRegionState.resources['public_event']，不新增表；
贡献写入事件史，完成后提升区域丰歉/治安。
"""

from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from . import models, openworld, openworld_map
from .repositories import new_id

COST_BEI = 2.0


async def _state(session: AsyncSession, char: models.Character, gs: int):
    region = openworld.current_region(char, int(gs))
    season_id = await openworld.active_season_id(session)
    era = openworld.era_context(char, int(gs))
    state = await openworld._region_state(session, season_id, era, region["regionId"])
    return region, state


def _phase(record: Dict[str, Any]) -> Dict[str, str]:
    if record.get("resolved"):
        return {"id": "resolved", "zh": "已了", "en": "Resolved"}
    target = max(1.0, float(record.get("target") or 1))
    ratio = float(record.get("fund") or 0) / target
    if ratio < 0.25:
        return {"id": "omen", "zh": "待济", "en": "Omen"}
    if ratio < 0.6:
        return {"id": "outbreak", "zh": "急难", "en": "Outbreak"}
    return {"id": "response", "zh": "将成", "en": "Response"}


def _kind(state: Any) -> str:
    prosperity = float(getattr(state, "prosperity", 0.5) or 0.5)
    security = float(getattr(state, "security", 0.5) or 0.5)
    mood = float(getattr(state, "mood", 0.5) or 0.5)
    if prosperity < 0.55:
        return "famine"
    if security < 0.50:
        return "bandits"
    if mood < 0.45:
        return "epidemic"
    return ""


EVENT_INFO = {
    "famine": {"zh": "饥荒救济", "en": "Famine relief", "target": 10.0, "effectZh": "区域丰歉 +0.06", "effectEn": "prosperity +0.06"},
    "bandits": {"zh": "乡里剿匪", "en": "Bandit suppression", "target": 8.0, "effectZh": "区域治安 +0.06", "effectEn": "security +0.06"},
    "epidemic": {"zh": "疫病施药", "en": "Epidemic relief", "target": 12.0, "effectZh": "区域民心 +0.06", "effectEn": "mood +0.06"},
}


async def current(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    region, state = await _state(session, char, gs)
    resources = dict(getattr(state, "resources", {}) or {})
    kind = _kind(state)
    info = EVENT_INFO.get(kind)
    if not info:
        return {"active": False, "region": region.get("nameZh"), "locale": locale}
    key = "public_event"
    record = dict(resources.get(key) or {}) if isinstance(resources.get(key), dict) else {}
    if record.get("kind") != kind:
        record = {"kind": kind, "fund": 0.0, "target": info["target"], "resolved": False}
    if not record.get("resolved"):
        target = float(record.get("target") or info["target"])
        fund = float(record.get("fund") or 0)
        cap = target * 0.6
        last = int(record.get("lastNpcGs") or 0)
        if target > 0 and fund < cap and int(gs) - last >= 12 * 3600:
            steps = min(4, max(1, (int(gs) - last) // (12 * 3600)))
            amount = min(cap - fund, steps * 0.5)
            old_phase = _phase(record)["id"]
            record["fund"] = round(fund + amount, 2)
            contributors = dict(record.get("contributors") or {})
            contributors["里正"] = round(float(contributors.get("里正") or 0) + amount, 2)
            record["contributors"] = contributors
            record["lastNpcGs"] = int(gs)
            resources["public_event"] = record
            state.resources = resources
            flag_modified(state, "resources")
            if _phase(record)["id"] != old_phase:
                try:
                    from . import announcements
                    await announcements.announce(session, module_id=str(getattr(state, "module_id", "") or ""), text="里正垫资，地方事「{}」{}。".format(info["zh"], _phase(record)["zh"]), game_seconds=int(gs))
                except Exception:
                    pass
    history = []
    for h in (resources.get("public_event_history") or [])[-5:]:
        if not isinstance(h, dict):
            continue
        hi = EVENT_INFO.get(str(h.get("kind") or "")) or {}
        history.append({"kind": h.get("kind"), "label": hi.get("en") if en else hi.get("zh"), "fund": h.get("fund"), "resolvedAt": h.get("resolvedAt"), "contributors": len(h.get("contributors") or {}), "topContributors": [{"name": n, "amount": round(float(a), 2)} for n, a in sorted((h.get("contributors") or {}).items(), key=lambda kv: -float(kv[1]))[:3]]})
    return {
        "active": not bool(record.get("resolved")),
        "region": region.get("nameZh"),
        "history": history,
        "kind": kind,
        "label": info["en"] if en else info["zh"],
        "target": float(record.get("target") or info["target"]),
        "fund": round(float(record.get("fund") or 0), 2),
        "costBei": COST_BEI,
        "effect": info["effectEn"] if en else info["effectZh"],
        "phase": _phase(record)["en" if en else "zh"],
        "phaseId": _phase(record)["id"],
        "progress": round(min(1.0, float(record.get("fund") or 0) / max(1.0, float(record.get("target") or 1))), 3),
        "contributors": len(record.get("contributors") or {}),
        "topContributors": [
            {"name": name, "amount": round(float(amt), 2)}
            for name, amt in sorted((record.get("contributors") or {}).items(), key=lambda kv: -float(kv[1]))[:3]
        ],
        "myContribution": round(float((record.get("contributors") or {}).get(char.name) or 0), 2),
        "locale": locale,
    }


async def contribute(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh", kind: str = "money") -> Dict[str, Any]:
    en = locale == "en"
    region, state = await _state(session, char, gs)
    resources = dict(getattr(state, "resources", {}) or {})
    data = await current(session, char, gs, locale)
    if not data.get("active"):
        raise ValueError("NO_EVENT")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    kind = kind if kind in ("money", "grain", "labor") else "money"
    if kind == "money":
        if float(household.wealth_bei or 0) < COST_BEI:
            raise ValueError("NOT_ENOUGH")
        household.wealth_bei = round(float(household.wealth_bei or 0) - COST_BEI, 2)
    elif kind == "grain":
        if float(household.grain_dou or 0) < COST_BEI:
            raise ValueError("NOT_ENOUGH_GRAIN")
        household.grain_dou = round(float(household.grain_dou or 0) - COST_BEI, 2)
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
    record = dict(resources.get("public_event") or {})
    record["kind"] = str(data.get("kind") or "")
    record["target"] = float(data.get("target") or 0)
    record["fund"] = round(float(record.get("fund") or 0) + COST_BEI, 2)
    contributors = dict(record.get("contributors") or {})
    contributors[str(char.name)] = round(float(contributors.get(str(char.name)) or 0) + COST_BEI, 2)
    record["contributors"] = contributors
    resolved = record["fund"] >= float(record.get("target") or 0)
    record["resolved"] = resolved
    resources["public_event"] = record
    state.resources = resources
    flag_modified(state, "resources")
    if resolved:
        try:
            from . import announcements
            await announcements.announce(session, module_id=str(getattr(state, "module_id", "") or ""), text="地方公共事件「{}」已了：{}。".format(record.get("kind") or "", data.get("label") or ""), game_seconds=int(gs))
        except Exception:
            pass
    if resolved and not record.get("chronicleWritten"):
        try:
            session.add(models.ChronicleEntry(
                id=new_id("ce"), scope="locality", place_id=region.get("regionId"), character_id=None,
                title="地方事·{}".format(data.get("label") or ""),
                body="份子 {} / {}；{} 人出力；{}。".format(record.get("fund"), record.get("target"), len(record.get("contributors") or {}), data.get("effect") or ""),
                game_year=int(int(gs) // 31_556_952),
            ))
            record["chronicleWritten"] = True
        except Exception:
            pass
    if resolved:
        history = list(resources.get("public_event_history") or [])
        history.append({"kind": record.get("kind"), "fund": record.get("fund"), "resolvedAt": int(gs), "contributors": dict(record.get("contributors") or {})})
        resources["public_event_history"] = history[-5:]
        state.resources = resources
        flag_modified(state, "resources")
        try:
            from . import society as _society
            ranked = sorted((record.get("contributors") or {}).items(), key=lambda kv: -float(kv[1]))
            for rank, (name, amount) in enumerate(ranked[:30]):
                row = (await session.execute(select(models.Character).where(models.Character.name == name).limit(1))).scalar_one_or_none()
                if row is not None:
                    local = 2 if rank < 3 else 1
                    await _society.add_reputation(session, row, local=local)
                    try:
                        session.add(models.Letter(
                            id=new_id("le"), from_character_id=None, to_character_id=row.id,
                            sender_label="里正", from_location_id=region.get("regionId"), body="地方事「{}」已了。你出力 {}，乡评 +{}。".format(data.get("label") or "", amount, local),
                            locale="zh", game_seconds=int(gs), read=False,
                        ))
                    except Exception:
                        pass
        except Exception:
            pass
    if resolved:
        key = str(record.get("kind") or "")
        if key == "famine":
            state.prosperity = min(1.0, float(state.prosperity or 0.5) + 0.06)
        elif key == "bandits":
            state.security = min(1.0, float(state.security or 0.5) + 0.06)
        else:
            state.mood = min(1.0, float(state.mood or 0.5) + 0.06)
    attrs = dict(char.attributes or {})
    soc = dict(attrs.get("society") or {})
    rep = dict(soc.get("reputation") or {})
    rep["local"] = min(100, int(rep.get("local", 50) or 50) + 2)
    soc["reputation"] = rep
    attrs["society"] = soc
    char.attributes = attrs
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="public_event.contribute", payload={"kind": record.get("kind"), "fund": record["fund"], "resolved": resolved, "kind": kind}, game_seconds=int(gs)))
    text = ("You contributed; the relief fund reached its target." if resolved else "You contributed; the relief fund is still short.") if en else ("你出了钱；救济的份子终于凑齐了。" if resolved else ("你出了粮；救济的份子还差一些。" if kind == "grain" else ("你出了一工；救济的份子还差一些。" if kind == "labor" else "你出了钱；救济的份子还差一些。")))
    return {"text": text, "resolved": resolved, "state": await current(session, char, gs, locale)}
