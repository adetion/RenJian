"""路由包：共享依赖 + 子路由聚合。

依赖顺序很重要：本文件先定义依赖，再在末尾 import 子模块（子模块用 ``from . import xxx``），
避免循环导入（子模块 -> 包 -> 子模块）。
"""

from __future__ import annotations

import datetime as _dt
import os
from typing import AsyncIterator, Optional

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import db as db_module
from .. import models, repositories
from ..config import settings

# ---------------------------------------------------------------------------
# 世界钟（P0：进程启动为纪元；P1 移到 world_clock 表 + 卷服务）
# ---------------------------------------------------------------------------

_EPOCH_ENV = os.environ.get("WORLD_EPOCH_ISO", "").strip()
if _EPOCH_ENV:
    try:
        WORLD_EPOCH = _dt.datetime.fromisoformat(_EPOCH_ENV)
        if WORLD_EPOCH.tzinfo is None:
            WORLD_EPOCH = WORLD_EPOCH.replace(tzinfo=_dt.timezone.utc)
    except ValueError:
        WORLD_EPOCH = _dt.datetime.now(_dt.timezone.utc)
else:
    WORLD_EPOCH = _dt.datetime.now(_dt.timezone.utc)

_GAME_SECONDS_PER_YEAR = 31_556_952  # 365.2425 * 86400
_SHI_CHEN = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]


def world_rate_gd_per_second() -> float:
    """世界历：游戏日 / 现实秒（≈0.002818，见 docs/16 §2）。"""
    try:
        from jiazu_kernel import balance  # type: ignore

        return float(balance.WORLD_RATE_GD_PER_SECOND)
    except Exception:  # kernel 未就绪时用 docs/16 的公式兜底
        return 60.0 * 365.2425 / (90.0 * 24.0) / 3600.0


def scene_rate_gd_per_hour() -> float:
    try:
        from jiazu_kernel import balance  # type: ignore

        return float(balance.SCENE_RATE_GD_PER_HOUR)
    except Exception:
        return 1.0


def game_seconds_now() -> int:
    """当前世界历游戏秒（自 game_year 0 起算，单调递增）。

    P0.2 起由 ``world_state`` 表持久化基准：真实时间自然流逝，重启不归零。
    """
    from .. import worldclock

    return worldclock.now()


def clock_labels(game_seconds: int) -> dict:
    gy = int(game_seconds // _GAME_SECONDS_PER_YEAR)
    rem = game_seconds % _GAME_SECONDS_PER_YEAR
    day_of_year = rem / 86_400.0
    month = int(day_of_year // 30.44) + 1
    day = int(day_of_year - (month - 1) * 30.44) + 1
    hour = int((game_seconds % 86_400) // 3600)
    shichen = _SHI_CHEN[(hour + 1) // 2 % 12]
    m = max(1, min(12, month))
    d = max(1, min(31, day))
    # 年/朝代必须从世界历派生，不能把春秋、唐、民国都写成“西周 N 年”。
    try:
        from jiazu_kernel.calendar import dynasty_label as _dynasty_label  # type: ignore
        from jiazu_kernel.calendar import year_label as _year_label  # type: ignore

        year_label = str(_year_label(int(game_seconds), "zh"))
        year_label_en = str(_year_label(int(game_seconds), "en"))
        dynasty = str(_dynasty_label(int(game_seconds), "zh"))
        dynasty_en = str(_dynasty_label(int(game_seconds), "en"))
    except Exception:
        year_label = "元年" if gy == 0 else "{}年".format(gy)
        year_label_en = "Year {}".format(gy)
        dynasty = "西周"
        dynasty_en = "Western Zhou"
    shown_year = year_label if (dynasty and dynasty in year_label) else ("{}·{}".format(dynasty, year_label) if dynasty else year_label)
    shown_year_en = year_label_en if (dynasty_en and dynasty_en in year_label_en) else ("{} · {}".format(dynasty_en, year_label_en) if dynasty_en else year_label_en)
    try:
        from ..stages import era_tag_for_year as _era_tag_for_year

        era_tag = str(_era_tag_for_year(gy))
    except Exception:
        era_tag = "pre_qin"
    return {
        "gameYear": gy,
        "month": m,
        "day": d,
        "hour": hour,
        "shichen": shichen,
        "yearLabel": year_label,
        "yearLabelEn": year_label_en,
        "dynastyLabel": dynasty,
        "dynastyLabelEn": dynasty_en,
        "eraTag": era_tag,
        "display": "{} {}月{}日 {}时".format(shown_year, m, d, shichen),
        "displayEn": "{} · Month {} · Day {} · {:02d}:00".format(shown_year_en, m, d, hour),
    }


# ---------------------------------------------------------------------------
# 数据库 / 鉴权 依赖
# ---------------------------------------------------------------------------


def request_locale(request: Request) -> str:
    """从 Accept-Language 读取界面语言（前端所有请求都会带）。"""
    header = (request.headers.get("accept-language") or "").lower()
    if header.startswith("en") or ",en" in header.split(";")[0]:
        return "en"
    return "zh"


async def get_db() -> AsyncIterator[AsyncSession]:
    async for session in db_module.get_session():
        yield session


async def current_player_id(
    authorization: Optional[str] = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> str:
    """MVP 鉴权：``Authorization: Bearer dev-<player_id>``；缺失/无效一律 401。"""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少 Bearer token（MVP 形如 dev-p_xxx）",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization.split(" ", 1)[1].strip()
    prefix = settings.dev_auth_prefix
    if token.startswith(prefix):
        if not settings.legacy_dev_auth:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="旧 token 已停用，请重新登录")
        player_id = token[len(prefix) :].strip()
        if not player_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token 中缺少 player_id")
        player = await session.get(models.Player, player_id)
        if player is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="玩家不存在")
        return player.id
    from .. import auth as auth_mod

    player = await auth_mod.resolve(session, token)
    if player is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="会话无效或已过期")
    return player.id


async def current_player(
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> models.Player:
    player = await session.get(models.Player, player_id)
    assert player is not None  # current_player_id 已校验
    return player


async def require_character(
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> models.Character:
    repo = repositories.CharacterRepo(session)
    char = await repo.get_by_player(player_id)
    if char is None or char.life_state not in ("unborn", "alive", "dying"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚未降生，请先调用 /v1/incarnate")
    from ..lifeclock import ensure_current_age

    await ensure_current_age(session, char)
    from .. import timeline as timeline_mod
    from ..history_engine import apply_due

    gs = timeline_mod.scene_gs(char, game_seconds_now())
    await apply_due(session, char, gs)
    from .. import causality

    if await causality.apply_due(session, char, gs):
        await session.commit()
        await session.refresh(char)
    return char


async def require_any_character(
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> models.Character:
    """任意状态的角色（含已死）：用于只读档案（史册/宿忆/家谱）。"""
    repo = repositories.CharacterRepo(session)
    char = await repo.get_by_player(player_id)
    if char is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚未降生，请先调用 /v1/incarnate")
    from ..lifeclock import ensure_current_age

    await ensure_current_age(session, char)
    from .. import timeline as timeline_mod
    from ..history_engine import apply_due

    gs = timeline_mod.scene_gs(char, game_seconds_now())
    await apply_due(session, char, gs)
    from .. import causality

    if await causality.apply_due(session, char, gs):
        await session.commit()
        await session.refresh(char)
    return char


async def require_character_fast(
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> models.Character:
    """只读地图/心跳用的轻量角色依赖：跳过每次请求的年龄/世界事件结算。

    舆图是最高频的只读接口，且自身有 3 秒缓存；把 due 结算交给其他动作接口，
    避免 50 并发下每个命中缓存的请求都做一次历史/因果结算。
    """
    repo = repositories.CharacterRepo(session)
    char = await repo.get_by_player(player_id)
    if char is None or char.life_state not in ("unborn", "alive", "dying"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚未降生，请先调用 /v1/incarnate")
    return char


def character_summary(char: models.Character) -> dict:
    from ..i18n import name_en

    return {
        "characterId": char.id,
        "identityId": char.identity_id,
        "soulId": char.soul_id,
        "incarnationIndex": char.incarnation_index,
        "name": char.name,
        "nameEn": name_en(char.name),
        "gender": char.gender,
        "lifeState": char.life_state,
        "ageGy": round(float(char.age_gy or 0.0), 2),
        "birthGy": char.birth_gy,
        "locationId": char.location_id,
        "isFirstLife": bool(char.is_first_life),
        "statusFlags": list(char.status_flags or []),
        "deathCause": char.death_cause,
        "biography": char.biography,
        "birthPremise": str((char.attributes or {}).get("birthPremise") or ""),
        "privateTimeline": dict((char.attributes or {}).get("privateTimeline") or {}),
    }


# ---------------------------------------------------------------------------
# 子路由聚合（必须在依赖定义之后 import）
# ---------------------------------------------------------------------------

from fastapi import APIRouter  # noqa: E402

from . import actions, agrarian, analytics, arrival as arrival_routes, auth as auth_routes, birth_offer as birth_offer_routes, books, bootstrap, person_library as person_library_routes, preheat as preheat_routes, translate as translate_routes, bubble, career, chronicle, command, community as community_routes, contracts as contract_routes, daily as daily_routes, drama as drama_routes, era, family, family_trust, health, heirlooms as heirloom_routes, history, homecoming, honor as honor_routes, incarnate, items, karma, legacy as legacy_routes, life, locations, market, memory, moderation as moderation_routes, omens as omen_routes, persona, prologue as prologue_routes, relations, religion as religion_routes, retention as retention_routes, rituals as ritual_routes, season as season_routes, share as share_routes, shop as shop_routes, social, society, spectate, stage, sync, threads, trade, tts as tts_routes, ugc as ugc_routes, volumes, world, openworld as openworld_routes, associations as association_routes, worldtrade as worldtrade_routes, worldtasks as worldtask_routes, worldwork as worldwork_routes, season_events as season_event_routes, worldcontacts as worldcontact_routes, fiscal as fiscal_routes, law as law_routes, exam as exam_routes, military as military_routes, ritual as rites_routes, school as school_routes, banquet as banquet_routes, censor as censor_routes, frontier as frontier_routes, disaster as disaster_routes, caravan as caravan_routes, shipping as shipping_routes, achievements as achievement_routes, battle as battle_routes, festival as festival_routes, calendar as calendar_routes, publicevents as publicevent_routes, clan as clan_routes, life_story as life_story_routes, worldevent as worldevent_routes, announcements as announcement_routes, cluster as cluster_routes, review_page as review_page_routes, districts as district_routes  # noqa: E402

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(arrival_routes.router)
api_router.include_router(auth_routes.router)
api_router.include_router(shop_routes.router)
api_router.include_router(analytics.router)
api_router.include_router(daily_routes.router)
api_router.include_router(retention_routes.router)
api_router.include_router(moderation_routes.router)
api_router.include_router(prologue_routes.router)
api_router.include_router(drama_routes.router)
api_router.include_router(contract_routes.router)
api_router.include_router(community_routes.router)
api_router.include_router(heirloom_routes.router)
api_router.include_router(omen_routes.router)
api_router.include_router(religion_routes.router)
api_router.include_router(bootstrap.router)
api_router.include_router(incarnate.router)
api_router.include_router(command.router)
api_router.include_router(books.router)
api_router.include_router(social.router)
api_router.include_router(chronicle.router)
api_router.include_router(life.router)
api_router.include_router(bubble.router)
api_router.include_router(volumes.router)
api_router.include_router(family.router)
api_router.include_router(sync.router)
api_router.include_router(era.router)
api_router.include_router(person_library_routes.router)
api_router.include_router(preheat_routes.router)
api_router.include_router(season_routes.router)
api_router.include_router(ritual_routes.router)
api_router.include_router(rites_routes.router)
api_router.include_router(school_routes.router)
api_router.include_router(banquet_routes.router)
api_router.include_router(censor_routes.router)
api_router.include_router(frontier_routes.router)
api_router.include_router(disaster_routes.router)
api_router.include_router(caravan_routes.router)
api_router.include_router(shipping_routes.router)
api_router.include_router(achievement_routes.router)
api_router.include_router(battle_routes.router)
api_router.include_router(festival_routes.router)
api_router.include_router(calendar_routes.router)
api_router.include_router(publicevent_routes.router)
api_router.include_router(clan_routes.router)
api_router.include_router(life_story_routes.router)
api_router.include_router(worldevent_routes.router)
api_router.include_router(announcement_routes.router)
api_router.include_router(cluster_routes.router)
api_router.include_router(review_page_routes.router)
api_router.include_router(district_routes.router)
api_router.include_router(tts_routes.router)
api_router.include_router(birth_offer_routes.router)
api_router.include_router(honor_routes.router)
api_router.include_router(legacy_routes.router)
api_router.include_router(share_routes.router)
api_router.include_router(ugc_routes.router)
api_router.include_router(translate_routes.router)
api_router.include_router(stage.router)
api_router.include_router(locations.router)
api_router.include_router(items.router)
api_router.include_router(market.router)
api_router.include_router(world.router)
api_router.include_router(openworld_routes.router)
api_router.include_router(association_routes.router)
api_router.include_router(worldtrade_routes.router)
api_router.include_router(worldtask_routes.router)
api_router.include_router(worldwork_routes.router)
api_router.include_router(season_event_routes.router)
api_router.include_router(worldcontact_routes.router)
api_router.include_router(memory.router)
api_router.include_router(history.router)
api_router.include_router(persona.router)
api_router.include_router(threads.router)
api_router.include_router(homecoming.router)
api_router.include_router(actions.router)
api_router.include_router(spectate.router)
api_router.include_router(karma.router)
api_router.include_router(family_trust.router)
api_router.include_router(society.router)
api_router.include_router(fiscal_routes.router)
api_router.include_router(law_routes.router)
api_router.include_router(exam_routes.router)
api_router.include_router(military_routes.router)
api_router.include_router(agrarian.router)
api_router.include_router(career.router)
api_router.include_router(trade.router)
api_router.include_router(relations.router)

__all__ = [
    "api_router",
    "character_summary",
    "clock_labels",
    "current_player",
    "current_player_id",
    "game_seconds_now",
    "get_db",
    "require_any_character",
    "require_character",
    "scene_rate_gd_per_hour",
    "world_rate_gd_per_second",
    "WORLD_EPOCH",
]
