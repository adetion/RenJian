"""地方信仰/教派：传说与宗教层的长期归属。"""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society
from .repositories import new_id

CULTS = [
    {"id": "ancestor", "name": "祖灵社", "doctrine": "祖先仍在看着这一户；祭则佑，弃则责。", "domain": "religion", "places": None},
    {"id": "river", "name": "河伯祠", "doctrine": "水有主，取水先问；旱年更不可独占。", "domain": "legend", "places": ["li_feng", "hao_jing", "luo_yi"]},
    {"id": "east", "name": "东社", "doctrine": "东方主生，春祭求子、求雨、求一年收成。", "domain": "religion", "places": None},
]


async def state(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    rows = list((await session.execute(select(models.CultMembership).where(models.CultMembership.character_id == char.id))).scalars().all())
    joined = {r.cult_id: r for r in rows if r.status == "member"}
    visible = [c for c in CULTS if not c.get("places") or char.location_id in c["places"]]
    return {"cults": [{**c, "joined": c["id"] in joined, "rank": joined.get(c["id"], models.CultMembership()).rank, "offers": int(joined.get(c["id"], models.CultMembership()).offer_count or 0), "favor": int(joined.get(c["id"], models.CultMembership()).favor or 0)} for c in visible], "joinedCount": len(joined)}


async def join(session: AsyncSession, char: models.Character, cult_id: str, game_seconds: int = 0) -> Dict[str, Any]:
    cult = next((c for c in CULTS if c["id"] == cult_id), None)
    if cult is None:
        raise ValueError("NO_CULT")
    if cult.get("places") and char.location_id not in cult["places"]:
        raise ValueError("NOT_HERE")
    existing = (await session.execute(select(models.CultMembership).where(models.CultMembership.character_id == char.id, models.CultMembership.cult_id == cult_id))).scalar_one_or_none()
    if existing is not None and existing.status == "member":
        return {"message": "你已在此社中。", "cult": cult}
    if existing is not None and existing.status == "expelled":
        existing.status = "member"
        existing.favor = 0
        existing.rank = "lay"
        await session.flush()
        return {"message": "社里重新收了你，但香火要从头再烧。", "cult": cult}
    session.add(models.CultMembership(id=new_id("cm"), character_id=char.id, cult_id=cult_id, rank="lay"))
    attrs = dict(char.attributes or {})
    attrs["insight"] = float(attrs.get("insight") or 0) + 1
    char.attributes = attrs
    # 入社之后，异兆会多一层解释。
    try:
        existing_omen = (await session.execute(select(models.Omen).where(models.Omen.character_id == char.id).limit(1))).scalar_one_or_none()
        if existing_omen is None:
            text = {
                "ancestor": "入社那夜，祖灵社的香火向你这边偏了一下。",
                "river": "入社那夜，你梦见河水漫到门槛，却没有进屋。",
                "east": "入社那夜，东边的天先亮了。",
            }.get(cult_id, "入社那夜，你梦见一个没有脸的人朝你点了点头。")
            session.add(models.Omen(id=new_id("om"), character_id=char.id, text=text, source=cult["name"]))
    except Exception:
        pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="religion.joined", payload={"cult": cult_id}, game_seconds=int(game_seconds or 0)))
    await session.flush()
    return {"message": "你入了{}。{}".format(cult["name"], cult["doctrine"]), "cult": cult}


async def offer(session: AsyncSession, char: models.Character, cult_id: str, amount: float, game_seconds: int = 0) -> Dict[str, Any]:
    cult = next((c for c in CULTS if c["id"] == cult_id), None)
    if cult is None:
        raise ValueError("NO_CULT")
    member = (await session.execute(select(models.CultMembership).where(models.CultMembership.character_id == char.id, models.CultMembership.cult_id == cult_id))).scalar_one_or_none()
    if member is None or member.status != "member":
        raise ValueError("NOT_MEMBER")
    member.offer_count = int(member.offer_count or 0) + 1
    member.favor = int(member.favor or 0) + 1
    if member.offer_count >= 3 and member.rank == "lay":
        member.rank = "devotee"
        # 显灵：信众第一次被社看见
        try:
            omen = (await session.execute(select(models.Omen).where(models.Omen.character_id == char.id).limit(1))).scalar_one_or_none()
            if omen is None:
                session.add(models.Omen(id=new_id("om"), character_id=char.id, text="香火忽然无风自动，社里的人都说你被看见了。", source=cult["name"] + "·显灵"))
        except Exception:
            pass
    if member.rank == "devotee":
        try:
            from . import honor as honor_mod

            await honor_mod.inscribe(
                session, char, code="religion.devotee", title="信众·" + str(cult["name"]),
                text="你三献香火，社里的人开始记得你的名字。",
                source_kind="religion", source_id=str(cult_id), witness=str(cult["name"]), game_seconds=int(game_seconds or 0),
            )
        except Exception:
            pass
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    amount = max(0.5, min(20.0, round(float(amount), 2)))
    if float(household.wealth_bei or 0) < amount:
        raise ValueError("NO_MONEY")
    household.wealth_bei = round(float(household.wealth_bei or 0) - amount, 2)
    try:
        await society.add_reputation(session, char, local=1, honor=1)
    except Exception:
        pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="religion.offer", payload={"cult": cult_id, "amount": amount, "rank": member.rank, "offers": member.offer_count}, game_seconds=int(game_seconds or 0)))
    await session.flush()
    suffix = " 你的名字被记在社里。" if member.rank == "devotee" else ""
    return {"message": "你把{}贝供入{}。香火亮了一下。{}".format(amount, cult["name"], suffix), "cult": cult, "rank": member.rank, "offers": member.offer_count, "favor": member.favor}


async def taboo(session: AsyncSession, char: models.Character, cult_id: str, observe: bool, game_seconds: int = 0) -> Dict[str, Any]:
    cult = next((c for c in CULTS if c["id"] == cult_id), None)
    member = (await session.execute(select(models.CultMembership).where(models.CultMembership.character_id == char.id, models.CultMembership.cult_id == cult_id))).scalar_one_or_none() if cult else None
    if cult is None or member is None:
        raise ValueError("NOT_MEMBER")
    if member.status != "member":
        raise ValueError("NOT_MEMBER")
    member.favor = int(member.favor or 0) + (2 if observe else -2)
    try:
        await society.add_reputation(session, char, local=1 if observe else -1, honor=1 if observe else 0)
    except Exception:
        pass
    if not observe:
        try:
            existing = (await session.execute(select(models.Omen).where(models.Omen.character_id == char.id, models.Omen.status == "unread").limit(1))).scalar_one_or_none()
            if existing is None:
                session.add(models.Omen(id=new_id("om"), character_id=char.id, text="社里有人开始怀疑你；香火照常亮着，人的眼神却变了。", source=cult["name"] + "·疑"))
        except Exception:
            pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="religion.taboo", payload={"cult": cult_id, "observe": observe, "favor": member.favor}, game_seconds=int(game_seconds or 0)))
    await session.flush()
    if not observe and int(member.favor or 0) <= -6:
        member.status = "expelled"
        try:
            session.add(models.Omen(id=new_id("om"), character_id=char.id, text="社里将你逐出。香火还亮着，你却不能再到社树下去了。", source=cult["name"] + "·逐出"))
        except Exception:
            pass
    text = "你守了{}的戒。社里的人看你的眼神近了一点。".format(cult["name"]) if observe else "你破了{}的戒。没有人当场说什么，但你听见了沉默。".format(cult["name"])
    if member.status == "expelled":
        text = "社里将你逐出。{}的香火从此与你无关。".format(cult["name"])
    return {"message": text, "favor": member.favor, "status": member.status}
