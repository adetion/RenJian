"""天下大事 → 个人/家族影响。

同一件历史事件，对不同年龄、性别、身份、地域、家户的角色，后果不同。
只处理玩家角色；NPC 通过家族/世界摘要体现。事件按世界年触发，幂等。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, protocol

GS_YEAR = 31_556_952
ZHOUYUAN = {"li_feng", "hao_jing", "luo_yi"}


def _in_scope(char: models.Character, scope: str) -> bool:
    if scope == "all":
        return True
    if scope == "zhouyuan":
        return char.location_id in ZHOUYUAN
    return char.location_id == scope


def _health(char: models.Character) -> float:
    attrs = dict(char.attributes or {})
    body = dict(attrs.get("body") or {})
    try:
        return float(body.get("health", 70.0))
    except Exception:
        return 70.0


def _set_health(char: models.Character, value: float) -> None:
    attrs = dict(char.attributes or {})
    body = dict(attrs.get("body") or {})
    body["health"] = round(max(1.0, min(100.0, value)), 1)
    attrs["body"] = body
    char.attributes = attrs


def _impact_text(ev: models.WorldEvent, char: models.Character, stage: str, rank: str, exposed: bool, delta_w: float, delta_h: float) -> str:
    title = ev.title_zh
    if not exposed:
        return "你只是听说{}；它发生在别处，但天下的风声还是传到了这里。".format(title)
    if ev.kind == "war":
        if stage in ("adult",) and char.gender == "male":
            return "{}：你被里中征发，随队去守边；肩上多了一道伤，家里少了半仓粟。".format(title)
        return "{}：你随家人躲进里门内，听见兵车从道上过去；粮价涨了。".format(title)
    if ev.kind == "drought":
        if stage in ("infant", "child"):
            return "{}：母亲把粥让给你，自己喝稀的；你第一次知道水也会不够。".format(title)
        if rank == "noble":
            return "{}：你家仓廪尚有余粮，但赋税加重；你看着账上的贝串少了一截。".format(title)
        return "{}：井水减半，里中排队分水；你把最后一斗粟藏进床底。".format(title)
    if ev.kind == "tax":
        return "{}：里正挨户收粟，你家的贝串又少了一截。".format(title)
    if ev.kind == "plague":
        return "{}：巷子里有人病倒，你闭门不出，心一直悬着。".format(title)
    if ev.kind == "festival":
        return "{}：里中难得热闹，你分到一碗黍酒；这一年总算有了点甜。".format(title)
    return "{}：天下有事，你也被卷进了一点。".format(title)


async def apply_due(session: AsyncSession, char: models.Character, game_seconds: int) -> List[Dict[str, Any]]:
    if char is None or bool(getattr(char, "is_npc", False)):
        return []
    try:
        from . import lifecycle

        await lifecycle.apply_personal_due(session, char, game_seconds)
    except Exception:
        pass
    year = int(game_seconds // GS_YEAR)
    events = list(
        (
            await session.execute(
                select(models.WorldEvent)
                .where(models.WorldEvent.game_year <= year)
                .order_by(models.WorldEvent.game_year)
            )
        )
        .scalars()
        .all()
    )
    if not events:
        return []
    # 已经处理过的事件（幂等）
    existing = list(
        (
            await session.execute(
                select(models.Event).where(
                    models.Event.character_id == char.id,
                    models.Event.type == "history.impact",
                )
            )
        )
        .scalars()
        .all()
    )
    done = {str((e.payload or {}).get("eventId")) for e in existing}
    social = await protocol.social_state(session, char)
    stage = social.get("stage", "adult")
    rank = social.get("rank", "commoner")
    if char.birth_game_seconds is None:
        char.birth_game_seconds = int(char.birth_gy or 0) * GS_YEAR
    birth = int(char.birth_game_seconds or 0)
    impacts: List[Dict[str, Any]] = []
    for ev in events:
        if ev.id in done:
            continue
        if int(ev.game_year) < int(char.birth_gy or 0):
            continue  # 事件发生在此人出生前
        exposed = _in_scope(char, ev.scope or "all")
        age = float(char.age_gy or 0.0)
        # 情境不同，后果不同
        factor = 1.0
        if ev.kind == "war":
            if char.gender == "male" and 15 <= age <= 45 and exposed:
                factor = 1.2
            elif exposed:
                factor = 0.45
            else:
                factor = 0.0
        elif ev.kind in ("drought", "locust"):
            if age < 12 or age >= 50:
                factor = 1.2
            if rank == "noble":
                factor *= 0.6
            if not exposed:
                factor = 0.0
        elif ev.kind == "tax":
            factor = {"noble": 0.6, "servant": 0.7}.get(rank, 1.0) if exposed else 0.0
        elif ev.kind == "plague":
            factor = 1.3 if age < 12 or age >= 55 else 1.0
            if not exposed:
                factor = 0.0
        elif ev.kind in ("omen", "festival"):
            factor = 1.0 if exposed else 0.0
        else:
            factor = 1.0 if exposed else 0.0
        effects = dict(ev.effects or {})
        delta_w = float(effects.get("wealth", 0.0)) * factor
        delta_h = float(effects.get("health", 0.0)) * factor
        household = await session.get(models.Household, char.household_id) if char.household_id else None
        if household is not None and delta_w:
            household.wealth_bei = round(max(0.0, float(household.wealth_bei or 0.0) * (1.0 + delta_w)), 2)
        if delta_h:
            _set_health(char, _health(char) + delta_h)
        text = _impact_text(ev, char, stage, rank, bool(exposed), delta_w, delta_h)
        session.add(
            models.Event(
                id=__import__("jiazu_api.repositories", fromlist=["new_id"]).new_id("ev"),
                character_id=char.id,
                type="history.impact",
                payload={
                    "eventId": ev.id,
                    "title": ev.title_zh,
                    "titleEn": ev.title_en,
                    "kind": ev.kind,
                    "exposed": bool(exposed),
                    "deltaWealth": round(delta_w, 3),
                    "deltaHealth": round(delta_h, 2),
                    "text": text,
                },
                game_seconds=int(game_seconds),
            )
        )
        session.add(
            models.Memory(
                id=__import__("jiazu_api.repositories", fromlist=["new_id"]).new_id("me"),
                character_id=char.id,
                soul_id=char.soul_id,
                kind="this_life",
                summary=text[:400],
                clarity=1.0,
                game_seconds=int(game_seconds),
            )
        )
        if delta_h < 0 and _health(char) <= 25:
            flags = list(char.status_flags or [])
            if "history_wounded" not in flags:
                flags.append("history_wounded")
                char.status_flags = flags
        if ev.kind == "war" and exposed and stage == "adult" and char.gender == "male":
            try:
                from . import career

                await career.record_war_merit(session, char, game_seconds, 2)
            except Exception:
                pass
        impacts.append({"eventId": ev.id, "title": ev.title_zh, "titleEn": ev.title_en, "text": text, "deltaWealth": round(delta_w, 3), "deltaHealth": round(delta_h, 2)})
        try:
            from . import causality

            await causality.record_major(
                session, char,
                source_kind="world", source_id=ev.id, code="world.{}".format(ev.kind),
                domain=("wealth" if abs(delta_w) >= abs(delta_h) else "health"),
                zh="天下事「{}」落到你身上：{}".format(ev.title_zh, text),
                en="A world event reached you: {}".format(ev.title_en or ev.title_zh),
                severity=max(0.2, min(0.9, abs(delta_w) * 2 + abs(delta_h) / 40.0)),
                due_in_days=3,
                effects={"memory": text[:300]},
                game_seconds=int(game_seconds),
            )
        except Exception:
            pass
    if impacts:
        await session.flush()
    return impacts


async def world_events(session: AsyncSession, locale: str = "zh") -> List[models.WorldEvent]:
    from .routes import game_seconds_now

    year = int(game_seconds_now() // GS_YEAR)
    return list(
        (
            await session.execute(
                select(models.WorldEvent)
                .where(models.WorldEvent.game_year <= year)
                .order_by(models.WorldEvent.game_year.desc())
                .limit(20)
            )
        )
        .scalars()
        .all()
    )
