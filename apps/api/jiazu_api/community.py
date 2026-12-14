"""同地公共事件：一个玩家也可以推动；多人参与会改变结果。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import era_community, models, stages
from .repositories import new_id

TEMPLATES = [
    {"id": "spring_water", "season": "spring", "title": "春耕争水", "body": "开春下种，上游截了水，里中几户的田等不及。", "choices": [("grain", "出粮"), ("labor", "出人"), ("voice", "去说理")]},
    {"id": "spring_rite", "season": "spring", "title": "春社缺祭", "body": "社日将至，里中凑不齐祭品，族老在社树下站了很久。", "choices": [("grain", "出粮"), ("labor", "出人"), ("simple", "从简")]},
    {"id": "summer_rain", "season": "summer", "title": "暴雨冲渠", "body": "一场暴雨冲开渠口，水正往低处的田里灌。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
    {"id": "summer_fever", "season": "summer", "title": "时疫", "body": "入夏后里中病倒的人多了，药肆门口排起长队。", "choices": [("medicine", "施药"), ("close", "闭户"), ("pray", "求巫祝")]},
    {"id": "autumn_harvest", "season": "autumn", "title": "抢收", "body": "秋雨将至，里中几户的粟还在地里，人手不够。", "choices": [("labor", "帮工"), ("grain", "出粮"), ("self", "先顾自家")]},
    {"id": "autumn_tax", "season": "autumn", "title": "秋赋", "body": "秋收刚过，里正拿着新赋册挨家走。", "choices": [("grain", "出粮"), ("voice", "去说理"), ("hide", "藏一点")]},
    {"id": "winter_snow", "season": "winter", "title": "大雪封门", "body": "大雪压塌了两户的草棚，里中要凑人修。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "等雪停")]},
    {"id": "winter_fever", "season": "winter", "title": "冬疫", "body": "入冬后里中咳嗽的人多了，药不够分。", "choices": [("medicine", "施药"), ("close", "闭户"), ("pray", "求巫祝")]},
    {"id": "drought", "title": "井水浅了", "body": "连月少雨，井台分水，里中要各家出一个法子。", "choices": [("grain", "出粮"), ("labor", "出力"), ("voice", "去县里说话")]},
    {"id": "war", "title": "征丁的名单", "body": "东边起了兵事，里门贴出名单，家家都在打听。", "choices": [("serve", "应下"), ("grain", "出粮"), ("hide", "设法避")]},
    {"id": "flood", "title": "渠要修", "body": "秋雨冲坏了渠，里中要凑人凑粮，赶在下一次雨前修好。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
]


def _pick(place: str, game_seconds: int = 0, module_id: str = "") -> Dict[str, Any]:
    import hashlib

    # 按当前朝代模块选地方公事；同季节仍有不同事件。
    module = str(module_id or "western_zhou")
    month = int((int(game_seconds) % 31_556_952) // 2_629_746) if game_seconds else 0
    season = "spring" if month < 3 else ("summer" if month < 6 else ("autumn" if month < 9 else "winter"))
    rows = era_community.templates_for(module)
    pool = [t for t in rows if t.get("season") == season] or rows
    idx = int(hashlib.sha256((place + season + module).encode()).hexdigest()[:8], 16) % len(pool)
    return dict(pool[idx])


def _all_templates() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = list(TEMPLATES)
    for module_rows in era_community.ERA_COMMUNITY.values():
        rows.extend(module_rows)
    return rows


def state(row: models.CommunityEvent) -> Dict[str, Any]:
    tpl = next((t for t in _all_templates() if t["id"] == row.kind), _all_templates()[0])
    return {
        "id": row.id, "placeId": row.place_id, "kind": row.kind,
        "title": row.title, "body": row.body, "status": row.status,
        "choices": [{"id": a, "label": b} for a, b in tpl["choices"]],
        "contributions": row.contributions or {}, "result": row.result,
    }


async def ensure(session: AsyncSession, char: models.Character, game_seconds: int = 0) -> models.CommunityEvent:
    row = (
        await session.execute(
            select(models.CommunityEvent)
            .where(models.CommunityEvent.place_id == char.location_id, models.CommunityEvent.status == "open")
            .order_by(models.CommunityEvent.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if row is not None:
        created = row.created_at.replace(tzinfo=None) if row.created_at and row.created_at.tzinfo else row.created_at
        if created is not None and (datetime.now(timezone.utc).replace(tzinfo=None) - created).days >= 7:
            row.status = "closed"
            row.result = row.result or "事情拖过了时候，里中各有各的说法。"
            session.add(models.ChronicleEntry(id=new_id("ce"), scope="locality", place_id=row.place_id, title="里中公事·{}".format(row.title), body=row.result, game_year=int((game_seconds or 0) // 31_556_952)))
            await session.flush()
            row = None
    if row is None:
        module_id = "western_zhou"
        try:
            year = int(int(game_seconds) // 31_556_952)
            module_id = str(stages.module_for(year).get("moduleId") or "western_zhou")
        except Exception:
            module_id = "western_zhou"
        tpl = _pick(char.location_id, game_seconds, module_id)
        row = models.CommunityEvent(id=new_id("cme"), place_id=char.location_id, kind=tpl["id"], title=tpl["title"], body=tpl["body"])
        session.add(row)
        await session.flush()
    return row


async def contribute(session: AsyncSession, char: models.Character, choice: str, game_seconds: int = 0) -> Dict[str, Any]:
    row = await ensure(session, char, game_seconds)
    if row.status != "open":
        raise ValueError("CLOSED")
    tpl = next((t for t in _all_templates() if t["id"] == row.kind), _all_templates()[0])
    if choice not in {a for a, _ in tpl["choices"]}:
        raise ValueError("BAD_CHOICE")
    contributions = dict(row.contributions or {})
    if char.id in contributions:
        raise ValueError("ALREADY")
    # 出力要有代价：出粮扣粮，出人/施药耗身；不能空口推动里中公事。
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    attrs = dict(char.attributes or {})
    body = dict(attrs.get("body") or {})
    if choice in ("grain", "medicine"):
        cost = 1.0
        if household is None or float(household.wealth_bei or 0) < cost:
            raise ValueError("NO_MONEY")
        household.wealth_bei = round(float(household.wealth_bei or 0) - cost, 2)
    elif choice in ("labor", "serve"):
        body["health"] = round(max(1.0, float(body.get("health", 70)) - 2.0), 1)
    elif choice in ("medicine",):
        body["health"] = round(max(1.0, float(body.get("health", 70)) - 1.0), 1)
    if body:
        attrs["body"] = body
        char.attributes = attrs
    contributions[char.id] = {"choice": choice, "name": char.name}
    row.contributions = contributions
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="community.contribute",
        payload={"eventId": row.id, "choice": choice}, game_seconds=int(game_seconds or 0),
    ))
    try:
        from . import honor as honor_mod

        _cost = {"grain": "出粮一石", "labor": "出力", "serve": "应役", "medicine": "施药"}.get(choice, str(choice))
        await honor_mod.inscribe(
            session, char, code="community.contribute", title="里中公事·" + str(row.title),
            text="你为「{}」{}。".format(row.title, _cost), scope="locality", place_id=char.location_id,
            source_kind="community", source_id=str(row.id), cost=_cost, witness="里正", game_seconds=int(game_seconds or 0),
        )
    except Exception:
        pass
    if len(contributions) >= 3:
        row.status = "closed"
        labels = [x.get("choice") for x in contributions.values()]
        if labels.count("grain") >= 2:
            row.result = "粮先到了，渠/井/城防得以动工；里中记下了这几户。"
            effects = {"price": 0.03, "clan": 0.1}
        elif labels.count("labor") >= 2:
            row.result = "人手先到，活做成了大半；里中记下了出力的人。"
            effects = {"price": -0.02, "clan": 0.1}
        else:
            row.result = "事情拖了下来；里中各有各的说法。"
            effects = {"price": 0.05, "clan": -0.1}
        session.add(models.WorldRipple(id=new_id("wr"), actor_character_id=char.id, place_id=char.location_id, action=row.title, effects=effects))
        session.add(models.ChronicleEntry(id=new_id("ce"), scope="locality", place_id=char.location_id, character_id=None, title="里中公事·{}".format(row.title), body=row.result, game_year=int((game_seconds or 0) // 31_556_952)))
    await session.flush()
    return {"message": "你为「{}」出了一份力。".format(row.title), "event": state(row)}


async def list_for(session: AsyncSession, char: models.Character, game_seconds: int = 0) -> Dict[str, Any]:
    row = await ensure(session, char, game_seconds)
    return {"event": state(row)}
