"""生命档案与 AI 史官：死后由真实事件写成一生的列传。

原则：
- 只使用已发生的事件、关系、物品、选择与后果，不编造史实；
- 无 AI 时必须有完整、可读的确定性版本；
- 档案不可变，进入公共《纪元史》，可被后来的玩家/后代读到。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .config import settings
from .repositories import new_id

logger = logging.getLogger("jiazu_api.life_archive")

GS_YEAR = 31_556_952

EVENT_TITLES = {
    "action.effect": "行事",
    "action": "行事",
    "social.contract.proposed": "立约",
    "social.contract.responded": "履约",
    "family.married": "婚配",
    "family.child": "添丁",
    "family.inheritance": "继承",
    "character.reincarnated": "转世",
    "character.years_passed": "岁月",
    "history.impact": "世变",
    "history.personal": "史载",
    "life.consequence.resolved": "后果",
}


async def _events(session: AsyncSession, char: models.Character, limit: int = 80) -> List[models.Event]:
    return list(
        (
            await session.execute(
                select(models.Event)
                .where(models.Event.character_id == char.id)
                .where(models.Event.type.not_in(("llm.call",)))
                .order_by(models.Event.game_seconds.desc(), models.Event.id.desc())
                .limit(limit)
            )
        ).scalars().all()
    )


def _event_text(event: models.Event) -> str:
    payload = event.payload or {}
    for key in ("text", "summary", "message", "title", "name", "label", "actionLabel"):
        value = payload.get(key)
        if value:
            return str(value)[:180]
    if event.type == "action.effect":
        labels = [str(e.get("label") or "") for e in payload.get("effects") or [] if isinstance(e, dict)]
        if labels:
            return "；".join(labels[:3])[:180]
    if event.type == "family.inheritance":
        return "家产由后人继承。"
    if event.type == "character.years_passed":
        return "又过了{}年。".format(payload.get("years") or "")
    return EVENT_TITLES.get(event.type, event.type)


async def _key_events(session: AsyncSession, char: models.Character, limit: int = 28) -> List[Dict[str, Any]]:
    rows = await _events(session, char, limit=limit * 2)
    out: List[Dict[str, Any]] = []
    seen: set = set()
    for e in rows:
        text = _event_text(e)
        if not text or text in seen:
            continue
        seen.add(text)
        year = int(e.game_seconds or 0) // GS_YEAR
        out.append({
            "eventId": e.id,
            "type": e.type,
            "gameYear": year,
            "kind": EVENT_TITLES.get(e.type, e.type),
            "text": text,
        })
        if len(out) >= limit:
            break
    out.reverse()
    return out


async def _family(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    spouse = await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
    children = list(
        (
            await session.execute(
                select(models.Character)
                .join(models.LineageEdge, models.LineageEdge.child_identity_id == models.Character.identity_id)
                .where(models.LineageEdge.parent_identity_id == char.identity_id)
                .where(models.Character.life_state.in_(("alive", "dying", "dead")))
                .limit(12)
            )
        ).scalars().all()
    )
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    return {
        "spouse": spouse.name if spouse else "",
        "children": [{"characterId": c.id, "name": c.name, "lifeState": c.life_state} for c in children],
        "householdId": char.household_id,
        "wealthBei": round(float(household.wealth_bei or 0.0), 2) if household else 0.0,
        "landMu": round(float(household.land_mu or 0.0), 2) if household else 0.0,
    }


def _fallback(
    char: models.Character,
    identity: Optional[models.Identity],
    *,
    death_gy: int,
    death_cause: str,
    key_events: List[Dict[str, Any]],
    family: Dict[str, Any],
    locale: str = "zh",
    story: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    en = locale == "en"
    name = char.name
    origin = identity.home_town if identity is not None else "丰里"
    clan = (identity.clan_name or identity.surname) if identity is not None else ""
    age = max(0, int(death_gy) - int(char.birth_gy or 0))
    spouse = family.get("spouse") or ""
    child_names = [c.get("name") for c in family.get("children") or [] if c.get("name")]
    significant = [e for e in key_events if e.get("type") not in ("character.years_passed", "action.effect")][-8:]
    if not significant:
        significant = key_events[-6:]
    if en:
        title = "The Life of %s (%s)" % (name, "of " + origin if origin else "an ordinary life")
        epitaph = "%s, of %s. Lived %s years; died of %s. Few words of them remain, but the household remembers." % (
            name, origin, age, death_cause or "illness"
        )
        body = [
            "%s was born in %s%s." % (name, origin, (", of the %s clan" % clan) if clan else ""),
            "They lived %s years, and died of %s." % (age, death_cause or "illness"),
        ]
        if spouse:
            body.append("Their spouse was %s." % spouse)
        if child_names:
            body.append("Children: %s." % "、".join(child_names[:8]))
        for e in significant[-5:]:
            body.append("In year %s, %s: %s" % (e.get("gameYear", ""), e.get("kind", ""), e.get("text", "")))
        body.append("Nothing in the great history changed because of them; but this life was lived, and is remembered.")
        return {"title_zh": "列传·%s" % name, "title_en": title, "epitaph_zh": epitaph, "epitaph_en": epitaph, "biography_zh": "\n".join(body), "biography_en": "\n".join(body)}
    title = "列传·{}".format(name)
    epitaph = "{}，{}人也。生年{}，卒年{}，得年{}。{}".format(
        name, origin, int(char.birth_gy or 0), death_gy, age, "卒于{}。".format(death_cause or "病故")
    )
    body = ["{}，{}人{}。".format(name, origin, "，{}氏".format(clan) if clan else "")]
    body.append("生于{}年，卒于{}年，得年{}，{}。".format(int(char.birth_gy or 0), death_gy, age, "卒于" + (death_cause or "病故")))
    if spouse:
        body.append("娶/嫁{}。".format(spouse))
    if child_names:
        body.append("有子女：{}。".format("、".join(child_names[:8])))
    if family.get("wealthBei"):
        body.append("身后家产约{}贝，田{}亩。".format(family.get("wealthBei"), family.get("landMu")))
    for e in significant[-6:]:
        body.append("{}年，{}：{}".format(e.get("gameYear", ""), e.get("kind", ""), e.get("text", "")))
    body.append("其名不入王侯之书，然此一生，已在《人间》史册中留痕。")
    return {"title_zh": title, "title_en": "The Life of %s" % name, "epitaph_zh": epitaph, "epitaph_en": epitaph, "biography_zh": "\n".join(body), "biography_en": "\n".join(body)}


async def _ai_biography(
    char: models.Character,
    identity: Optional[models.Identity],
    *,
    death_gy: int,
    death_cause: str,
    key_events: List[Dict[str, Any]],
    family: Dict[str, Any],
    extra: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, str]]:
    if settings.use_mock_llm:
        return None
    try:
        from .llm import DeepSeekClient

        facts = {
            "name": char.name,
            "gender": char.gender,
            "birthGy": int(char.birth_gy or 0),
            "deathGy": int(death_gy),
            "deathCause": death_cause,
            "homeTown": identity.home_town if identity is not None else "",
            "clan": (identity.clan_name or identity.surname) if identity is not None else "",
            "family": family,
            "events": key_events[-24:],
        }
        if extra:
            facts.update(extra)
        prompt = (
            "你是《人间》的史官。只根据下面的已发生事实，为这个普通人写一篇中文列传、墓志铭与标题。"
            "不得新增事实、人物、官职、战争、财富或因果；不得把他写成王侯将相；不得改写生卒。"
            "输出 strict JSON：{\"title_zh\":\"\",\"epitaph_zh\":\"\",\"biography_zh\":\"\",\"title_en\":\"\",\"epitaph_en\":\"\"}。"
            "语言克制、具体、有生活质感。\n事实：\n" + json.dumps(facts, ensure_ascii=False)
        )
        client = DeepSeekClient(
            settings.deepseek_api_key, settings.deepseek_base_url, settings.deepseek_model,
            timeout_seconds=20, max_retries=1, temperature=0.55, max_tokens=900,
        )
        resp = await client.complete([{"role": "user", "content": prompt}])
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", resp.text.strip(), flags=re.S)
        obj = json.loads(raw)
        if not isinstance(obj, dict):
            return None
        out = {k: str(obj.get(k) or "").strip()[:4000] for k in ("title_zh", "epitaph_zh", "biography_zh", "title_en", "epitaph_en")}
        if not out["biography_zh"] or not out["title_zh"]:
            return None
        return out
    except Exception:
        logger.exception("ai_biography_failed")
        return None


_HONOR_TO_POSTHUMOUS = (
    ("community.", "义"),
    ("career.", "文"),
    ("religion.", "敬"),
)


def _posthumous(char: models.Character, honors: List[models.HonorRecord]) -> str:
    """由功业刻辞与礼制称号推导一个定性谥号（无分数、确定性）。"""
    codes = {str(getattr(h, "code", "") or "") for h in honors}
    for prefix, title in _HONOR_TO_POSTHUMOUS:
        if any(c.startswith(prefix) for c in codes):
            return title
    titles = [str(t) for t in (dict(char.attributes or {}).get("titles") or [])]
    if any(t in ("冠者", "束发", "及笄") for t in titles):
        return "文"
    return "隐"


async def create_on_death(
    session: AsyncSession,
    *,
    char: models.Character,
    identity: Optional[models.Identity],
    season_id: Optional[str],
    game_seconds: int,
    death_cause: str,
) -> models.LifeArchive:
    existing = (
        await session.execute(select(models.LifeArchive).where(models.LifeArchive.character_id == char.id))
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    death_gy = int(game_seconds) // GS_YEAR
    events = await _key_events(session, char)
    family = await _family(session, char)
    try:
        from . import chronicle_digest

        digest = await chronicle_digest.build_digest(session, char, int(game_seconds), "zh")
    except Exception:
        digest = {}
    story: Dict[str, Any] = {}
    try:
        from . import life_story

        story = await life_story.overview(session, char, "zh", int(game_seconds))
    except Exception:
        story = {}
    fallback = _fallback(char, identity, death_gy=death_gy, death_cause=death_cause, key_events=events, family=family, story=story)
    extra: Dict[str, Any] = {}
    if story:
        extra["story"] = {
            "theme": story.get("theme", ""),
            "mainline": story.get("mainline", {}),
            "chapters": [
                {"title": c.get("titleZh"), "beats": [b.get("text") for b in (c.get("beats") or [])]}
                for c in (story.get("chapters") or [])
            ],
        }
    try:
        from . import season as season_mod

        season_row = await season_mod.active_or_none(session)
        if season_row is not None:
            extra["season"] = season_mod.label_of(season_row, "zh").get("title", "")
    except Exception:
        pass
    try:
        if char.soul_id:
            karma_rows = list(
                (
                    await session.execute(
                        select(models.KarmaThread)
                        .where(models.KarmaThread.soul_id == char.soul_id)
                        .where(models.KarmaThread.state == "open")
                        .limit(5)
                    )
                )
                .scalars()
                .all()
            )
            karma = [str(k.summary) for k in karma_rows if k.summary]
            if karma:
                extra["karma"] = karma
    except Exception:
        pass
    try:
        heirloom_rows = list(
            (
                await session.execute(
                    select(models.Heirloom)
                    .where(models.Heirloom.from_character_id == char.id)
                    .limit(3)
                )
            )
            .scalars()
            .all()
        )
        heirlooms = [str(h.item_name) for h in heirloom_rows if h.item_name]
        if heirlooms:
            extra["heirlooms"] = heirlooms
    except Exception:
        pass
    ai = await _ai_biography(
        char, identity, death_gy=death_gy, death_cause=death_cause, key_events=events, family=family, extra=extra
    )
    data = dict(fallback)
    if ai:
        for k, v in ai.items():
            if v:
                data[k] = v
    honors: List[models.HonorRecord] = []
    try:
        honors = list(
            (await session.execute(select(models.HonorRecord).where(models.HonorRecord.character_id == char.id)))
            .scalars()
            .all()
        )
    except Exception:
        honors = []
    posthumous = _posthumous(char, honors)
    data["epitaph_zh"] = "谥曰{}。".format(posthumous) + str(data.get("epitaph_zh") or "")
    archive = models.LifeArchive(
        id=new_id("la"),
        character_id=char.id,
        player_id=char.player_id,
        season_id=season_id,
        soul_id=char.soul_id,
        name_zh=char.name,
        name_en=data.get("title_en") or char.name,
        birth_gy=int(char.birth_gy or 0),
        death_gy=death_gy,
        death_cause=death_cause[:32],
        title_zh=data.get("title_zh") or "列传·{}".format(char.name),
        title_en=data.get("title_en") or "The Life of {}".format(char.name),
        epitaph_zh=data.get("epitaph_zh") or "",
        epitaph_en=data.get("epitaph_en") or data.get("epitaph_zh") or "",
        biography_zh=data.get("biography_zh") or "",
        biography_en=data.get("biography_en") or data.get("biography_zh") or "",
        key_events=events,
        family=family,
        legacy={
            "seasonId": season_id,
            "characterId": char.id,
            "incarnation": int(char.incarnation_index or 1),
            "posthumous": posthumous,
            "digest": {
                "summary": digest.get("summary", "") if digest else "",
                "headline": digest.get("headline", "") if digest else "",
                "keyEvents": digest.get("keyEvents", [])[:12] if digest else [],
                "unresolved": digest.get("unresolved", []) if digest else [],
                "rebirth": digest.get("rebirth", "") if digest else "",
                "storyTheme": (story or {}).get("theme", ""),
                "mainline": (story or {}).get("mainline", {}),
                "chapters": (story or {}).get("chapters", []),
                "places": (story or {}).get("places", []),
            },
        },
        visibility="public",
    )
    session.add(archive)
    # 把“一生提要”作为一条宿世之忆留给转世后的自己；不是全量流水账。
    if digest.get("summary"):
        try:
            session.add(models.Memory(
                id=new_id("mem"),
                character_id=char.id,
                soul_id=char.soul_id,
                kind="past_life",
                summary=("前世提要：{}".format(digest["summary"]))[:1200],
                clarity=0.82,
                game_seconds=int(game_seconds),
            ))
        except Exception:
            pass
    session.add(models.ChronicleEntry(
        id=new_id("ce"),
        scope="world",
        place_id=char.location_id,
        character_id=char.id,
        title=archive.title_zh,
        body=archive.epitaph_zh or archive.biography_zh,
        game_year=death_gy,
    ))
    session.add(models.LifeMark(
        id=new_id("lm"), character_id=char.id, kind="archive", title=archive.title_zh,
        text=archive.epitaph_zh or archive.biography_zh[:800], game_seconds=int(game_seconds),
        meta={"archiveId": archive.id},
    ))
    await session.flush()
    return archive


async def list_public(session: AsyncSession, *, limit: int = 30, offset: int = 0) -> List[models.LifeArchive]:
    return list(
        (
            await session.execute(
                select(models.LifeArchive)
                .where(models.LifeArchive.visibility == "public")
                .order_by(models.LifeArchive.created_at.desc())
                .offset(max(0, offset)).limit(max(1, min(100, limit)))
            )
        ).scalars().all()
    )


def payload(a: models.LifeArchive) -> Dict[str, Any]:
    return {
        "archiveId": a.id,
        "characterId": a.character_id,
        "name": a.name_zh,
        "nameEn": a.name_en,
        "birthGy": int(a.birth_gy),
        "deathGy": int(a.death_gy),
        "deathCause": a.death_cause,
        "title": a.title_zh,
        "titleEn": a.title_en,
        "epitaph": a.epitaph_zh,
        "epitaphEn": a.epitaph_en,
        "biography": a.biography_zh,
        "biographyEn": a.biography_en,
        "keyEvents": list(a.key_events or []),
        "family": dict(a.family or {}),
        "seasonId": a.season_id,
        "createdAt": a.created_at.isoformat() if a.created_at else None,
    }


__all__ = ["create_on_death", "list_public", "payload"]
