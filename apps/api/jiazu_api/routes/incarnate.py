"""POST /v1/incarnate：降生（MVP）。

流程（与 08.7.3 的认领事务同构，P0 单事务内完成）：
1. 创建 player + soul（一账号一魂）
2. 从种子身份池随机认领一个身份（available → active，写 claims）
3. 创建 character（老子/父名/籍贯/性别/生年来自身份）
4. 写入首世记忆与降生事件
返回：playerId + token（``dev-<playerId>``）+ 角色摘要 + 世界钟
"""

from __future__ import annotations

import random
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import dynasties as dynasty_mod
from .. import family as family_service, models
from .. import repositories
from ..config import settings
from . import character_summary, clock_labels, game_seconds_now, get_db

router = APIRouter(tags=["incarnate"])


class IncarnateIn(BaseModel):
    player_name: str = Field(default="无名", max_length=64)
    device: str = Field(default="web", max_length=16)
    locale: str = Field(default="zh", pattern="^(zh|en)$")
    gender: Optional[str] = Field(default=None, pattern="^(male|female)$")
    # 一句话降生：不改随机身份/时代，只把这句话记入此世，并进入初始叙事。
    premise: Optional[str] = Field(default=None, max_length=160)
    firstDynasty: Optional[str] = Field(default="current", max_length=32)
    birthOfferCode: Optional[str] = Field(default=None, max_length=64)
    birthOfferId: Optional[str] = Field(default=None, max_length=64)


class IncarnateOut(BaseModel):
    playerId: str
    token: str
    character: dict
    identity: dict
    worldClock: dict
    soul: dict
    privateTimeline: Optional[dict] = None
    identityNotice: Optional[str] = None
    historicalProfile: Optional[dict] = None
    season: Optional[dict] = None


_FAMOUS_WORDS = ("历史名人", "史实名人", "名人", "出生为", "生为", "投胎", "转世成", "我要当", "我要做", "让我做", "指定身份")
_KNOWN_FAMOUS = ("孔子", "秦始皇", "汉武帝", "唐太宗", "武则天", "曹操", "刘备", "孙权", "诸葛亮", "李白", "杜甫", "王昭君", "西施", "姜子牙", "姜尚", "周公", "姬发", "姬诵", "姬钊", "姬旦", "伯禽")

_CLAIM_ERR = {
    "NO_OFFER": "没有这项待产",
    "ALREADY_CLAIMED": "这个孩子已被别人认领",
    "EXPIRED": "这项待产已过期",
    "PARENTS_GONE": "孩子的父母已不在，不能认领",
    "PRIVATE_TIMELINE": "此户在私域时间线，不能认领",
    "NO_HOUSEHOLD": "此户已不在册",
    "HAS_LIVING_CHARACTER": "此账号已有在世角色，不能认领",
    "NO_SOUL": "魂记录缺失",
    "IDENTITY_CONFLICT": "身份冲突，请重试",
    "OFFER_REQUIRED": "缺少邀请",
}


def _requests_famous(*texts: Optional[str]) -> bool:
    text = " ".join(str(x or "") for x in texts)
    if not text:
        return False
    if any(word in text for word in _KNOWN_FAMOUS):
        return True
    if any(word in text for word in _FAMOUS_WORDS):
        return True
    try:
        from ..seed import IDENTITY_SEEDS, full_name_of

        for seed in IDENTITY_SEEDS:
            if str(seed.get("tier") or "cohort") == "cohort":
                continue
            names = {full_name_of(seed), str(seed.get("father_name") or "")}
            if any(len(name) >= 2 and name in text for name in names):
                return True
    except Exception:
        pass
    return False


@router.post("/v1/incarnate", response_model=IncarnateOut, status_code=status.HTTP_201_CREATED)
async def incarnate(body: IncarnateIn, authorization: Optional[str] = Header(default=None), session: AsyncSession = Depends(get_db)) -> IncarnateOut:
    gs = game_seconds_now()
    player_repo = repositories.PlayerRepo(session)
    ident_repo = repositories.IdentityRepo(session)
    char_repo = repositories.CharacterRepo(session)

    # 1) 已注册账号：在既有 Player 上降生；未登录则创建游客账号。
    player = None
    soul = None
    auth_raw: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        raw = authorization.split(" ", 1)[1].strip()
        if raw.startswith(settings.dev_auth_prefix):
            if not settings.legacy_dev_auth:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="旧 token 已停用，请重新登录")
            player = await session.get(models.Player, raw[len(settings.dev_auth_prefix):].strip())
        else:
            from .. import auth as auth_mod
            player = await auth_mod.resolve(session, raw)
        if player is not None:
            auth_raw = raw
            existing = await char_repo.get_by_player(player.id)
            if existing is not None:
                raise HTTPException(status_code=409, detail="此账号已有角色，不能重复降生")
            soul = await session.get(models.Soul, player.soul_id) if player.soul_id else None
    if player is None:
        player, soul = await player_repo.create_player(
            name=body.player_name, device=body.device, locale=body.locale
        )

    # 全新玩家：认领待产空位 → 直接出生为某户孩子（第一世）。须已注册账号。
    if body.birthOfferCode or body.birthOfferId:
        if player is None or soul is None or auth_raw is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="请先注册账号，再认领待产的孩子")
        try:
            from .. import birth_offer as birth_offer_mod

            claimed = await birth_offer_mod.claim(
                session, player, code=body.birthOfferCode, offer_id=body.birthOfferId,
                now=game_seconds_now(), gender=body.gender,
            )
        except ValueError as exc:
            await session.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_CLAIM_ERR.get(str(exc), "无法认领此身"))
        cchar = claimed["character"]
        cident = claimed["identity"]
        inc_index = int(cchar.incarnation_index or 1)
        ident_dict = {
            "identityId": cident.id,
            "tier": cident.tier,
            "fullName": cident.full_name,
            "fullNameEn": __import__("jiazu_api.i18n", fromlist=["name_en"]).name_en(cident.full_name),
            "surname": cident.surname,
            "clanName": cident.clan_name,
            "givenName": cident.given_name,
            "gender": cident.gender,
            "birthGy": cident.birth_gy,
            "homeTown": cident.home_town,
            "fatherName": cident.father_name,
            "eraTag": cident.era_tag,
            "sourceKind": cident.source_kind,
            "sourceRef": cident.source_ref,
        }
        soul_dict = {
            "soulId": soul.id,
            "incarnationIndex": inc_index,
            "innateWisdom": bool(soul.innate_wisdom),
            "memoryRetention": float(soul.memory_retention),
        }
        await session.commit()
        await session.refresh(cchar)
        cgs = game_seconds_now()
        labels = clock_labels(cgs)
        return IncarnateOut(
            playerId=player.id,
            token=auth_raw,
            character=character_summary(cchar),
            identity=ident_dict,
            worldClock={
                "gameSeconds": cgs,
                "gameYear": labels["gameYear"],
                "display": labels["display"],
                "rateWorldGdPerHour": round(size_hint_rate(), 4),
            },
            soul=soul_dict,
            privateTimeline=None,
            identityNotice=None,
            historicalProfile=None,
            season=None,
        )

    requested_famous = _requests_famous(body.premise, body.player_name)
    # 第一世只有两种世界：共世当前世界 / 穿越自选朝代；无效朝代回落到共世。
    chosen_dynasty = body.firstDynasty or "current"
    dynasty_row = dynasty_mod.get(chosen_dynasty)
    if chosen_dynasty == "current" or dynasty_row is None:
        chosen_dynasty = "current"
        dynasty_row = None
    dynasty_private = bool(dynasty_row)
    premise = body.premise
    identity_notice = None
    if requested_famous:
        # 玩家不能点名投生为史书名人；仍让其在本乡出生，只是成为小人物。
        premise = "你没有成为史书上的名字，只在本乡做一个寻常人。"
        identity_notice = "这一世没有让你成为史书上的名字；你只是本乡的一个小人物。"
    # 2) 认领身份。
    # 极小概率：第一世投生为有明确生平的史实名人；该世走穿越历史时间线，
    # 不把共享世界拽回过去。未命中则按当前时代正常投生。
    era_tag = "pre_qin"
    try:
        from jiazu_kernel.calendar import era_tag_of  # type: ignore

        era_tag = era_tag_of(game_seconds_now())
    except Exception:
        era_tag = "pre_qin"
    private_historical = False
    identity = None
    if not requested_famous and random.random() < float(getattr(settings, "historical_birth_rate", 0.01) or 0.0):
        # 从人物库随机取一位“出生于本朝/本时代”的真实人物；没有合适人物才回落普通身份。
        from ..historical_birth import claim_for_gy
        now_gy = int(game_seconds_now() // 31_556_952)
        pick_gy = int(dynasty_row[1]) if dynasty_row else now_gy
        try:
            identity = await claim_for_gy(
                session, player.id, gy=pick_gy, gender=body.gender,
                dynasty_wide=bool(dynasty_row),
            )
            private_historical = identity is not None
        except Exception:
            identity = None
            private_historical = False
        # 测试库/人物库为空时保留旧身份池兜底；生产有人物库时不走这里。
        if identity is None and not dynasty_private and settings.app_env == "test":
            try:
                identity = await ident_repo.claim_identity(
                    player.id, era_tag=era_tag, gender=body.gender, famous_only=True
                )
                private_historical = identity is not None
            except (LookupError, RuntimeError):
                identity = None
                private_historical = False
    if identity is None:
        try:
            if dynasty_row:
                era_tag = dynasty_row[2]
            identity = await ident_repo.claim_identity(
                player.id, era_tag=era_tag, gender=body.gender, ordinary_only=True
            )
        except LookupError:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="身份池已枯竭（IDENTITY_POOL_EMPTY），请先补种子或缩小并发",
            )
        except RuntimeError:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="身份认领冲突（重试耗尽），请重试",
            )

    # 3a) 出生年。
    # 史实名人 / 玩家选定的第一世朝代：走穿越年表，不推进共享世界。
    if private_historical:
        birth_gs = int(identity.birth_gy) * 31_556_952
    elif dynasty_private:
        birth_gs = int(dynasty_row[1]) * 31_556_952
    else:
        birth_gs = int(identity.birth_gy) * 31_556_952
    now_gs = game_seconds_now()
    if private_historical or dynasty_private:
        gs = birth_gs
    elif birth_gs > now_gs:
        from .life import _advance_world

        if not settings.season_mode:
            await _advance_world(session, birth_gs)
        gs = birth_gs

    # 史实人物资料补全：人物库字段不足时自动调用 AI（只补可玩人设，不改史实）。
    historical_profile = None
    if private_historical:
        try:
            from ..historical_profile import enrich_identity
            historical_profile = await enrich_identity(session, identity, body.locale)
        except Exception:
            historical_profile = None

    # 3) 创建角色（首世之护按 incarnation_index==1 标记）
    # 出生地点由身份籍贯决定，而不是所有人都在丰里。
    from .. import locations as locations_mod

    birth_location = locations_mod.birth_location_for_home(
        identity.home_town, settings.default_location_id
    )
    soul.incarnation_count = int(soul.incarnation_count or 0) + 1
    display_name = None
    if not private_historical:
        from .. import names as names_mod

        display_name = await names_mod.unique_name(
            session, identity.full_name, gender=identity.gender,
            clan=identity.clan_name or identity.surname,
            given=identity.given_name, home=identity.home_town,
        )
    char = await char_repo.create_character(
        player_id=player.id,
        soul_id=soul.id,
        identity=identity,
        incarnation_index=1,
        game_seconds=gs,
        location_id=birth_location,
        display_name=display_name,
    )
    player.soul_id = soul.id

    # 3a2) 共享世界：若历史生年已过去，则在此刻出生，保证年龄从 0 起算。
    # 穿越人生（史实名人 / 选定朝代）保留选定的真实生年，不重设为当前世界年。
    if private_historical:
        char.birth_game_seconds = birth_gs
        char.birth_gy = int(identity.birth_gy)
        char.age_gy = 0.0
        char.life_anchor_age_gy = 0.0
        char.life_anchor_real_ts = models.utcnow()  # type: ignore[name-defined]
        attrs = dict(char.attributes or {})
        attrs["privateTimeline"] = {
            "mode": "historical",
            "identityId": identity.id,
            "birthGs": birth_gs,
            "label": "史实回望 · {}".format(identity.full_name),
        }
        char.attributes = attrs
        if historical_profile:
            attrs["historicalProfileId"] = historical_profile.get("personId")
            char.attributes = attrs
    elif dynasty_private:
        char.birth_game_seconds = birth_gs
        char.birth_gy = int(dynasty_row[1])
        char.age_gy = 0.0
        char.life_anchor_age_gy = 0.0
        char.life_anchor_real_ts = models.utcnow()  # type: ignore[name-defined]
        attrs = dict(char.attributes or {})
        attrs["privateTimeline"] = {
            "mode": "dynasty",
            "demo": False,
            "birthGs": birth_gs,
            "worldGy": int(dynasty_row[1]),
            "startGy": int(dynasty_row[1]),
            "startDynasty": dynasty_row[0],
            "worldEndGy": models.WORLD_END_GY,
            "currentDynasty": dynasty_row[0],
            "dynasty": dynasty_row[0],
            "label": "穿越 · 第一世 · {}".format(dynasty_row[0]),
        }
        char.attributes = attrs
    elif int(char.birth_game_seconds or 0) < game_seconds_now():
        char.birth_game_seconds = game_seconds_now()
        char.birth_gy = int(char.birth_game_seconds // 31_556_952)

    premise = " ".join((premise or "").split())[:160]
    if premise:
        attrs = dict(char.attributes or {})
        attrs["birthPremise"] = premise
        char.attributes = attrs

    # 普通角色显示名已在 INSERT 前唯一化；史实名人保留史书姓名。

    # 3b) 家族四层（宗/族/家）+ 父母 NPC + 谱系边（P1 最小）
    await family_service.ensure_lineage(session, identity, char)
    from .. import inventory

    await inventory.grant_starter(session, char, identity.era_tag)

    # 千人千面：先有 DNA/命途，再让遗物长出一条旧事线
    from .. import drama as drama_mod

    await drama_mod.ensure_lore(session, char, identity)
    try:
        from .. import heirloom as heirloom_mod

        await heirloom_mod.claim(session, char, gs)
    except Exception:
        pass

    # 4) 首世记忆 + 降生事件
    grace = "此乃首世之护，非世之常。" if char.is_first_life else ""
    await char_repo.add_memory(
        character_id=char.id,
        soul_id=soul.id,
        summary="你降生于{}，父名{}。{}{}".format(
            identity.home_town,
            identity.father_name or "不详",
            ("你降生前心里有一句话：{}。".format(premise) if premise else ""),
            grace,
        ),
        kind="this_life",
        game_seconds=gs,
        clarity=1.0,
    )
    scene_repo = repositories.SceneRepo(session)
    await scene_repo.append_event(
        event_type="character.incarnated",
        payload={
            "characterId": char.id,
            "identityId": identity.id,
            "isFirstLife": bool(char.is_first_life),
            "birthGy": identity.birth_gy,
            "homeTown": identity.home_town,
            "birthPremise": premise or None,
        },
        game_seconds=gs,
        character_id=char.id,
    )

    season_payload = None
    try:
        from .. import causality

        await causality.record_major(
            session, char, source_kind="life", source_id=char.id, code="life.born", domain="inner",
            zh="你出生在{}，这一世开始了。".format(identity.home_town),
            en="You were born into an ordinary household.",
            severity=0.9, due_in_days=7,
            effects={"memory": "你出生了。", "status": "first_life"},
            game_seconds=gs,
        )
    except Exception:
        pass
    try:
        from .. import season as season_mod

        season_row = await season_mod.current(session, game_year=int(gs // 31_556_952))
        await season_mod.register_character(
            session,
            season=season_row,
            char=char,
            player=player,
            mode=("private" if (private_historical or dynasty_private) else "season"),
        )
        season_payload = season_mod.summary(season_row)
    except Exception:
        season_payload = None

    # 升级为随机服务端会话 token，不再返回可猜测的 dev-<player_id>。
    from .. import auth as auth_mod

    auth_token, _ = await auth_mod.create_session(
        session, player.id, user_agent=body.device or "web", ttl_days=settings.session_ttl_days
    )

    await session.commit()
    await session.refresh(char)

    labels = clock_labels(gs)
    private_info = dict((char.attributes or {}).get("privateTimeline") or {}) if (private_historical or dynasty_private) else None
    return IncarnateOut(
        playerId=player.id,
        token=auth_token,
        character=character_summary(char),
        identity={
            "identityId": identity.id,
            "tier": identity.tier,
            "fullName": identity.full_name,
            "fullNameEn": __import__("jiazu_api.i18n", fromlist=["name_en"]).name_en(identity.full_name),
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
        },
        worldClock={
            "gameSeconds": gs,
            "gameYear": labels["gameYear"],
            "display": labels["display"],
            "rateWorldGdPerHour": round(size_hint_rate(), 4),
        },
        soul={
            "soulId": soul.id,
            "incarnationIndex": char.incarnation_index,
            "innateWisdom": bool(soul.innate_wisdom),
            "memoryRetention": float(soul.memory_retention),
        },
        privateTimeline=private_info,
        identityNotice=identity_notice,
        historicalProfile=historical_profile,
        season=season_payload,
    )


def size_hint_rate() -> float:
    """世界历 rate（gd/h）——复用路由包的工具，避免在响应里硬编码。"""
    from . import world_rate_gd_per_second

    return world_rate_gd_per_second() * 3600.0


__all__ = ["router", "IncarnateIn", "IncarnateOut"]
