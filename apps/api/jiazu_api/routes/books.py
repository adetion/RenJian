"""阅读类接口：/v1/character 与六本册子中的四本（家族/关系/年表/记忆）。

对应 06.5「六本册子」；P0 先实现 family / relations / chronicle / memory。
所有返回都是 JSON（SSE 仅用于场景流）。
"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, repositories
from ..seed import STRANGER_TEMPLATES
from . import (
    character_summary,
    clock_labels,
    current_player,
    game_seconds_now,
    get_db,
    request_locale,
    require_any_character,
)

router = APIRouter(tags=["books"])

BOOK_NAMES = ("family", "relations", "chronicle", "memory", "bag")


async def _bag_equipment_stats(session, char) -> dict:
    """旧角色可能只有 equipment、没有 equipmentStats；读包时补算，不写库。"""
    try:
        from .. import equipment as equipment_mod

        equipment = dict((char.attributes or {}).get("equipment") or {})
        return await equipment_mod.stats_for(session, equipment) if equipment else {}
    except Exception:
        return {}


@router.get("/v1/character")
async def get_character(
    player: models.Player = Depends(current_player),
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = game_seconds_now()
    identity = await session.get(models.Identity, char.identity_id)
    soul = await session.get(models.Soul, char.soul_id)
    volume = await repositories.VolumeRepo(session).current()
    from .. import persona as persona_mod

    persona_obj = await persona_mod.ensure_persona(session, char, identity)
    return {
        "player": {"playerId": player.id, "name": player.name, "locale": player.locale},
        "character": character_summary(char),
        "persona": {
            "fingerprint": persona_obj.fingerprint,
            "seed": persona_obj.seed,
            "profile": dict(persona_obj.profile or {}),
        },
        "identity": (
            {
                "identityId": identity.id,
                "tier": identity.tier,
                "fullName": identity.full_name,
                "surname": identity.surname,
                "clanName": identity.clan_name,
                "givenName": identity.given_name,
                "gender": identity.gender,
                "birthGy": identity.birth_gy,
                "homeTown": identity.home_town,
                "fatherName": identity.father_name,
                "eraTag": identity.era_tag,
                "sourceKind": identity.source_kind,
                "sourceRef": identity.source_ref,
            }
            if identity
            else None
        ),
        "soul": (
            {
                "soulId": soul.id,
                "incarnationIndex": soul.incarnation_count,
                "innateWisdom": bool(soul.innate_wisdom),
                "memoryRetention": float(soul.memory_retention),
            }
            if soul
            else None
        ),
        "worldClock": {"gameSeconds": gs, **clock_labels(gs)},
        "volume": (
            {
                "volumeId": volume.id,
                "seq": volume.seq,
                "titleZh": volume.title_zh,
                "state": volume.state,
            }
            if volume
            else None
        ),
        "books": list(BOOK_NAMES),
    }


def _event_text(e: models.Event, locale: str = "zh") -> str:
    """编年册事件的可读摘要（P1 事件类型 → 一行）。"""
    payload = dict(e.payload or {})
    kind = e.type or ""
    if kind == "history.impact":
        return str(payload.get("text") or payload.get("title") or "天下事")
    if kind == "action.effect":
        labels = "；".join(str(e.get("label", "")) for e in (payload.get("effects") or []))
        return ("行止：{}。{}".format(payload.get("actionLabel", ""), labels)) if locale != "en" else "Action: {}. {}".format(payload.get("actionLabel", ""), labels)
    if locale == "en":
        en = {
            "character.birth": "Born",
            "character.incarnated": "Born into this life",
            "character.reincarnated": "Reborn",
            "bubble.settled": "Scene settled (time debt)",
            "volume.turned": "A new volume: {}".format(payload.get("titleEn") or payload.get("titleZh") or payload.get("title", "")),
            "character.died": "Died",
            "character.years_passed": "Years passed: {}".format(payload.get("years", "")),
            "command.executed": "Action: {}".format({"看": "Look", "问": "Ask", "走": "Go", "等": "Wait", "说": "Speak"}.get(str(payload.get("text", "")), str(payload.get("text", "")))[:60]),
            "encounter.approached": "Encounter: {}".format(str(payload.get("name", "") or "")[:40]),
            "family.married": "Married: {}".format(payload.get("spouseName", "")),
            "family.child_born": "A child born: {}".format(payload.get("childName", "")),
            "family.child_grown": "Child grown: {}".format(payload.get("childName", "")),
            "family.split": "Household divided (share {} bei)".format(payload.get("shareBei", "")),
            "family.meeting": "Clan meeting: {}".format(payload.get("topic", "")),
            "family.zong_meeting": "Clan meeting: {}".format(payload.get("topic", "")),
            "family.gift": "Gave {} bei to {}".format(payload.get("amountBei", ""), payload.get("toName", "")),
            "family.alliance_formed": "Alliance formed",
            "family.alliance_broken": "Alliance broken",
            "family.inheritance": "Inheritance",
            "family.proposed": "Proposal to {}".format(payload.get("targetName", "")),
            "family.proposal_declined": "Proposal declined",
            "family.player_married": "Two houses joined",
        }
        return en.get(kind) or "[{}]".format(kind)
    mapping = {
        "character.birth": "降生",
        "character.incarnated": "降生",
        "character.reincarnated": "转世",
        "bubble.settled": "出戏（结算时间债）",
        "volume.turned": "卷页翻过：{}".format(payload.get("titleZh", "") or payload.get("title", "")),
        "character.died": "卒",
        "character.years_passed": "岁月如流 {} 年".format(payload.get("years", "")),
        "command.executed": "行止：{}".format(str(payload.get("text", ""))[:60]),
        "encounter.approached": "邂逅：{}".format(str(payload.get("name", "") or ""))[:40],
        "family.married": "成婚：{}".format(payload.get("spouseName", "")),
        "family.child_born": "添丁：{}".format(payload.get("childName", "")),
        "family.child_grown": "子女成年：{}".format(payload.get("childName", "")),
        "family.split": "分家（得 {} 贝）".format(payload.get("shareBei", "")),
        "family.meeting": "族会：{}".format(payload.get("topic", "")),
        "family.zong_meeting": "族会：{}".format(payload.get("topic", "")),
        "family.gift": "赠贝 {} 给 {}".format(payload.get("amountBei", ""), payload.get("toName", "")),
        "family.alliance_formed": "两族结盟",
        "family.alliance_broken": "盟约解除",
        "family.inheritance": "继承",
        "family.proposed": "提亲：{}".format(payload.get("targetName", "")),
        "family.proposal_declined": "回绝提亲",
        "family.player_married": "两家结亲",
    }
    return mapping.get(kind) or "〔{}〕".format(kind.replace("_", ".") if "." not in kind else kind)


@router.get("/v1/books/{book_name}")
async def read_book(
    book_name: str,
    player: models.Player = Depends(current_player),
    char: models.Character = Depends(require_any_character),
    session: AsyncSession = Depends(get_db),
    limit: int = Query(default=40, ge=1, le=200),
    kind: str = Query(default="", max_length=16),
    locale: str = Depends(request_locale),
) -> dict:
    if book_name not in BOOK_NAMES:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未知册子：{}（可选：{}）".format(book_name, "/".join(BOOK_NAMES)),
        )

    identity = await session.get(models.Identity, char.identity_id)
    from ..i18n import name_en

    char_repo = repositories.CharacterRepo(session)
    social_repo = repositories.SocialRepo(session)
    scene_repo = repositories.SceneRepo(session)
    gs = game_seconds_now()

    if book_name == "family":
        from .. import family as family_service

        members = await family_service.household_members(session, char)
        edges = list(
            (
                await session.execute(
                    select(models.LineageEdge).where(models.LineageEdge.child_identity_id == char.identity_id)
                )
            )
            .scalars()
            .all()
        )
        EN_REL = {
            "父": "Father", "母": "Mother", "我": "Me", "夫": "Husband", "妻": "Wife",
            "子": "Son", "女": "Daughter", "养子": "Adopted son", "养女": "Adopted daughter",
            "媳": "Daughter-in-law", "婿": "Son-in-law", "孙": "Grandson", "孙女": "Granddaughter",
            "同户": "Household",
        }
        parent_roles = {
            e.parent_identity_id: ("Father" if e.role == "father" else "Mother")
            if locale == "en"
            else ("父" if e.role == "father" else "母")
            for e in edges
        }
        child_edges = list(
            (
                await session.execute(
                    select(models.LineageEdge).where(models.LineageEdge.parent_identity_id == char.identity_id)
                )
            )
            .scalars()
            .all()
        )
        adopted_ids = {e.child_identity_id for e in child_edges if e.role == "adopt"}
        child_gender = {}
        grandchild_gender = {}
        in_law = set()
        if child_edges:
            child_ids = [e.child_identity_id for e in child_edges]
            child_rows = list(
                (await session.execute(select(models.Identity).where(models.Identity.id.in_(child_ids))))
                .scalars()
                .all()
            )
            child_gender = {i.id: i.gender for i in child_rows}
            # 孙辈：孩子的孩子
            g_edges = list(
                (
                    await session.execute(
                        select(models.LineageEdge).where(models.LineageEdge.parent_identity_id.in_(child_ids))
                    )
                )
                .scalars()
                .all()
            )
            g_ids = [e.child_identity_id for e in g_edges]
            if g_ids:
                g_rows = list(
                    (await session.execute(select(models.Identity).where(models.Identity.id.in_(g_ids))))
                    .scalars()
                    .all()
                )
                grandchild_gender = {i.id: i.gender for i in g_rows}
            # 儿媳/女婿：孩子的配偶
            child_chars = list(
                (
                    await session.execute(
                        select(models.Character).where(models.Character.identity_id.in_(child_ids))
                    )
                )
                .scalars()
                .all()
            )
            for cc in child_chars:
                if cc.spouse_character_id:
                    in_law.add(cc.spouse_character_id)
        gs_now = game_seconds_now()
        from .. import persona as persona_mod
        from ..lifeclock import ensure_current_age

        rows = []
        for m in members:
            m_ident = await session.get(models.Identity, m.identity_id)
            await persona_mod.ensure_persona(session, m, m_ident)
            if not m.is_npc:
                # 玩家角色以「人生时钟」的 age_gy 为唯一口径；不能用世界历倒算，
                # 否则童年加速后会出现顶栏 14 岁、家谱 91 岁的撕裂。
                await ensure_current_age(session, m)
                age = max(0.0, float(m.age_gy or 0.0))
            else:
                # NPC 年龄优先 household refresh 维护的 age_gy；玩家旧出生秒不能和
                # 新时代新生儿出生秒直接相减，否则赛季重置后新生儿会显示成几十岁。
                stored_age = float(m.age_gy or 0.0)
                if 0.0 <= stored_age < 100.0:
                    age = stored_age
                else:
                    player_birth_s = int(char.birth_game_seconds or int(char.birth_gy or 0) * 31_556_952)
                    if int(m.birth_game_seconds or 0) > 0:
                        age = max(0.0, float(char.age_gy or 0.0) + (player_birth_s - int(m.birth_game_seconds)) / 31_556_952)
                    else:
                        age = None
            if m.id == char.id:
                relation = "Me" if locale == "en" else "我"
            elif m.identity_id in parent_roles:
                relation = parent_roles[m.identity_id]
            elif m.id == char.spouse_character_id:
                if locale == "en":
                    relation = "Husband" if m.gender == "male" else "Wife"
                else:
                    relation = "夫" if m.gender == "male" else "妻"
            elif m.identity_id in child_gender:
                if m.identity_id in adopted_ids:
                    relation = ("Adopted son" if child_gender[m.identity_id] == "male" else "Adopted daughter") if locale == "en" else ("养子" if child_gender[m.identity_id] == "male" else "养女")
                else:
                    relation = ("Son" if child_gender[m.identity_id] == "male" else "Daughter") if locale == "en" else ("子" if child_gender[m.identity_id] == "male" else "女")
            elif m.id in in_law:
                relation = ("Daughter-in-law" if m.gender == "female" else "Son-in-law") if locale == "en" else ("媳" if m.gender == "female" else "婿")
            elif m.identity_id in grandchild_gender:
                relation = ("Grandson" if grandchild_gender[m.identity_id] == "male" else "Granddaughter") if locale == "en" else ("孙" if grandchild_gender[m.identity_id] == "male" else "孙女")
            else:
                relation = "Household" if locale == "en" else "同户"
            rows.append(
                {
                    "characterId": m.id,
                    "name": m.name,
                    "nameEn": name_en(m.name),
                    "relation": relation,
                    "gender": m.gender,
                    "ageGy": round(age, 1) if age is not None else None,
                    "ageUnknown": age is None,
                    "lifeState": m.life_state,
                    "isNpc": bool(m.is_npc),
                }
            )
        zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
        fam = await session.get(models.Family, char.family_id) if char.family_id else None
        house = await session.get(models.Household, char.household_id) if char.household_id else None
        from .. import kinship

        tree = await kinship.build_tree(session, char, locale)
        return {
            "book": "family",
            "tree": tree,
            "character": character_summary(char),
            "lineage": {
                "zongId": char.zong_id,
                "zongName": zong.name_zh if zong else None,
                "zongNameEn": ((name_en(zong.name_zh.replace("氏宗", "").replace("宗", "")) + " Clan") if zong else None),
                "familyId": char.family_id,
                "familyName": fam.name_zh if fam else None,
                "familyNameEn": ((name_en(fam.name_zh.replace("支", "")) + " Branch") if fam else None),
                "householdId": char.household_id,
                "householdLocation": house.location_id if house else None,
                "householdLocationName": (
                    __import__("jiazu_api.locations", fromlist=["location_label"]).location_label(house.location_id, locale)
                    if house is not None
                    else None
                ),
                "headCharacterId": house.head_character_id if house else None,
                "spouseCharacterId": char.spouse_character_id,
                "ageGy": round(float(char.age_gy or 0.0), 1),
                "members": rows,
                "edges": [
                    {"parentIdentityId": e.parent_identity_id, "role": e.role} for e in edges
                ],
            },
            "identity": (
                {
                    "surname": identity.surname,
                    "clanName": identity.clan_name,
                    "fullName": identity.full_name,
                    "fullNameEn": (name_en(identity.full_name) if identity else None),
                    "fatherName": identity.father_name,
                    "homeTown": identity.home_town,
                    "birthGy": identity.birth_gy,
                    "eraTag": identity.era_tag,
                }
                if identity
                else None
            ),
            "grace": {
                "isFirstLife": bool(char.is_first_life),
                "graceActive": bool(char.is_first_life and float(char.age_gy or 0.0) < 12.0),
                "note": "首世之护：0–12 游戏年不因随机疾病/饥荒/意外早夭（C4）",
            },
        }

    if book_name == "relations":
        from .. import relations as rel_mod

        data = await rel_mod.view(session, char, locale, limit=limit)
        return {
            "book": "relations",
            "count": data["count"],
            "kin": data["kin"],
            "groups": data["groups"],
            "relations": data["relations"],
            "knownStrangers": [
                {
                    "label": (t["label_en"] if locale == "en" else t["label"]),
                    "hint": (t["hint_en"] if locale == "en" else t["hint"]),
                }
                for t in STRANGER_TEMPLATES[:5]
            ],
            "note": data["note"],
        }

    if book_name == "bag":
        from jiazu_kernel.calendar import era_tag_of
        from .. import locations as loc_mod

        household = await session.get(models.Household, char.household_id) if char.household_id else None
        era = era_tag_of(gs)
        from .. import inventory

        owned = await inventory.list_items(session, char)
        item_map = {
            "pre_qin": ["麻布深衣一件", "陶罐一只", "贝若干", "竹简数片"],
            "han_wei": ["曲裾深衣一件", "五铢钱数枚", "木牍数片"],
            "tang_song": ["圆领袍一件", "开元通宝数文", "纸卷数卷"],
            "ming_qing": ["道袍一件", "碎银几钱", "书箱一只"],
            "modern": ["手机一部", "钥匙一串", "旧照片一张"],
        }
        return {
            "book": "bag",
            "generatedAt": gs,
            "eraTag": era,
            "location": {
                "locationId": char.location_id,
                "name": loc_mod.location_label(char.location_id, locale),
            },
            "household": {
                "householdId": char.household_id,
                "wealthBei": round(float(household.wealth_bei or 0.0), 2) if household else 0.0,
                "registerKind": household.register_kind if household else None,
            },
            "items": [
                (i.name_en or i.name_zh) if locale == "en" else i.name_zh for i in owned
            ] or item_map.get(era, item_map["pre_qin"]),
            "itemRows": [inventory.item_payload(i, locale) for i in owned],
            "equipment": dict((char.attributes or {}).get("equipment") or {}),
            "equipmentStats": dict((char.attributes or {}).get("equipmentStats") or {}) or await _bag_equipment_stats(session, char),
            "capacity": int((char.attributes or {}).get("bagCapacity") or 12),
            "statusFlags": list(char.status_flags or []),
            "note": "The bag holds only carried things; the estate is under Family > Estate."
            if locale == "en" else "行囊只放随身之物；家产在「家谱 → 家产」查看。",
        }

    if book_name == "chronicle":
        from .. import lifecycle as lifecycle_mod

        events = await scene_repo.list_events(char.id, limit=limit)
        scenes = await scene_repo.list_scenes(char.id, limit=min(limit, 20))
        now_gy = int(gs // 31_556_952)
        scripted_rows = await lifecycle_mod.scripted_events_after(session, char.identity_id, 0)
        scripted = [
            {
                "eventId": e.id,
                "gameYear": int(e.game_year),
                "kind": e.kind,
                "title": e.title_zh,
                "titleEn": e.title_en,
                "source": e.source_ref,
                "occurred": int(e.game_year) <= now_gy,
            }
            for e in scripted_rows
        ]
        world_rows = list(
            (
                await session.execute(
                    select(models.ScriptedEvent)
                    .where(models.ScriptedEvent.identity_id.is_(None))
                    .where(models.ScriptedEvent.game_year <= now_gy)
                    .order_by(models.ScriptedEvent.game_year.desc())
                    .limit(12)
                )
            )
            .scalars()
            .all()
        )
        personal_rows = list(
            (
                await session.execute(
                    select(models.Event)
                    .where(models.Event.character_id == char.id)
                    .where(models.Event.type == "history.impact")
                    .order_by(models.Event.game_seconds.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        personal = {str((e.payload or {}).get("eventId")): dict(e.payload or {}) for e in personal_rows}
        from jiazu_kernel.calendar import four_layer_label
        from jiazu_kernel.parallel_reigns import parallel_for_year

        annual_rows = list(
            (
                await session.execute(
                    select(models.WorldEvent)
                    .where(models.WorldEvent.game_year == now_gy)
                    .where(models.WorldEvent.scope.in_(("all", "region")))
                    .order_by(models.WorldEvent.id)
                    .limit(40)
                )
            )
            .scalars()
            .all()
        )
        labels = clock_labels(gs)
        layers = four_layer_label(gs, "zh")
        try:
            from .. import chronicle_digest
            digest = await chronicle_digest.build_digest(session, char, gs, locale)
        except Exception:
            digest = {}
        return {
            "book": "chronicle",
            "digest": digest,
            "generatedAt": gs,
            "year": now_gy,
            "yearLabel": labels.get("yearLabel", ""),
            "dateLabel": labels.get("display", ""),
            "era": layers["era"],
            "dynasty": layers["dynasty"],
            "reign": layers["reign"],
            "parallelReigns": parallel_for_year(now_gy),
            "annualEvents": [
                {"id": e.id, "kind": e.kind, "title": e.title_zh, "titleEn": e.title_en,
                 "summary": e.summary_zh, "summaryEn": e.summary_en}
                for e in annual_rows
            ],
            "scriptedEvents": scripted,
            "worldEvents": [
                {
                    "eventId": w.id,
                    "gameYear": int(w.game_year),
                    "title": w.title_zh,
                    "titleEn": w.title_en,
                    "source": w.source_ref,
                }
                for w in world_rows
            ] + [
                {
                    "eventId": w.id,
                    "gameYear": int(w.game_year),
                    "title": w.title_zh,
                    "titleEn": w.title_en,
                    "source": w.source_ref,
                    "kind": w.kind,
                    "impact": personal.get(w.id, {}).get("text", ""),
                    "deltaWealth": personal.get(w.id, {}).get("deltaWealth"),
                    "deltaHealth": personal.get(w.id, {}).get("deltaHealth"),
                }
                for w in (
                    await session.execute(
                        select(models.WorldEvent)
                        .where(models.WorldEvent.game_year <= now_gy)
                        .order_by(models.WorldEvent.game_year.desc())
                        .limit(12)
                    )
                )
                .scalars()
                .all()
            ],
            "entries": [
                {
                    "eventId": e.id,
                    "type": e.type,
                    "gameSeconds": e.game_seconds,
                    "label": (clock_labels(int(e.game_seconds or 0))["displayEn"] if locale == "en" else clock_labels(int(e.game_seconds or 0))["display"]),
                    "text": _event_text(e, locale),
                    "payload": dict(e.payload or {}),
                }
                for e in events
            ],
            "recentScenes": [
                {
                    "sceneId": s.id,
                    "kind": s.kind,
                    "gameSeconds": s.game_seconds,
                    "label": clock_labels(int(s.game_seconds or 0))["display"],
                    "placeLabel": s.place_label,
                }
                for s in scenes
            ],
            "volumeHint": "The official chronicle is produced by the historiography subsystem (P1); this is your private chronology plus fixed historical entries." if locale == "en" else "《人间纪》正史由史官子系统生成（P1）；此处为这一世的私人年表 + 刚性史实条目。",
        }

    # book_name == "memory"
    memories = await char_repo.list_memories(char.id, limit=limit)
    if kind in ("this_life", "past_life", "innate", "sealed"):
        memories = [m for m in memories if (m.seal_state == "sealed" if kind == "sealed" else m.kind == kind)]
    grouped: Dict[str, List[Dict[str, Any]]] = {"this_life": [], "past_life": [], "innate": []}
    for m in memories:
        key = m.kind if m.kind in grouped else "this_life"
        grouped[key].append(
            {
                "memoryId": m.id,
                "summary": m.summary,
                "clarity": round(float(m.clarity or 0.0), 3),
                "clarityLabel": ("清晰" if float(m.clarity or 0) >= 0.8 else ("依稀" if float(m.clarity or 0) >= 0.45 else "模糊")) if locale != "en" else ("clear" if float(m.clarity or 0) >= 0.8 else ("faint" if float(m.clarity or 0) >= 0.45 else "blurred")),
                "sealState": m.seal_state,
                "canSeal": m.kind in ("this_life", "past_life"),
                "gameSeconds": m.game_seconds,
                "year": int((m.game_seconds or 0) // 31_556_952),
            }
        )
    # 历世时间轴：按转世分组（memory 只属于 creator character）
    characters = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.soul_id == char.soul_id)
                .order_by(models.Character.incarnation_index)
            )
        )
        .scalars()
        .all()
    ) if char.soul_id else [char]
    lives = []
    for c in characters:
        own = await char_repo.list_memories(c.id, limit=200)
        lives.append({
            "characterId": c.id,
            "name": c.name,
            "incarnation": int(c.incarnation_index or 1),
            "birthYear": int((c.birth_game_seconds or 0) // 31_556_952),
            "deathYear": int((c.death_game_seconds or 0) // 31_556_952) if c.death_game_seconds else None,
            "lifeState": c.life_state,
            "memoryCount": len(own),
            "current": c.id == char.id,
        })
    from .. import karma as karma_mod
    karma_data = await karma_mod.view(session, char, locale)
    return {
        "book": "memory",
        "karma": karma_data,
        "lives": lives,
        "thisLife": grouped["this_life"],
        "pastLife": grouped["past_life"],
        "innate": grouped["innate"],
        "filter": kind,
        "note": "宿世之忆需以「梦/直觉/似曾相识」表达（C7.2），不得直说后世事物；封忆后不再装载。",
    }
