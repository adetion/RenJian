"""生命闭环：一生推演（skip）→ 死亡结算 → 带记忆转世（rebirth）。

P0.2 目标（docs/17 N-05）：让「死亡与转世」在 API 层可玩、可测、可续。

- ``GET  /v1/life``          当前角色/魂/记忆/世界钟
- ``POST /v1/life/skip``     推演 N 游戏年（默认 60），到死则结算：列传、记忆整理、身份封存
- ``POST /v1/life/rebirth``  死亡后重生：领取新身份、装载宿世之忆

叙事口径：不产生逐日场景，只给「岁月蒙太奇 + 列传」；文本不产状态，状态由本服务显式写入。
"""

from __future__ import annotations

import hashlib
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, repositories, timeline as timeline_mod, worldclock
from ..config import settings
from . import character_summary, clock_labels, current_player_id, game_seconds_now, get_db

router = APIRouter(tags=["life"])

GS_YEAR = worldclock.GAME_SECONDS_PER_YEAR
PRIVATE_WORLD_END_GY = models.WORLD_END_GY


def _private_world_advance(char: models.Character, gy: int) -> dict:
    """穿越时间线随人物年龄/死亡向后推进，止于民国末年。"""
    attrs = dict(char.attributes or {})
    data = dict(attrs.get("privateTimeline") or {})
    if data.get("mode") != "dynasty":
        return data
    data["worldGy"] = max(int(data.get("worldGy") or data.get("birthGs", 0) // GS_YEAR), int(gy))
    data["worldEndGy"] = PRIVATE_WORLD_END_GY
    try:
        from .. import stages as stages_mod
        data["currentDynasty"] = stages_mod.module_for(int(data["worldGy"])).get("dynasty") or data.get("currentDynasty")
    except Exception:
        pass
    if data["worldGy"] >= PRIVATE_WORLD_END_GY:
        data["worldEnded"] = True
    attrs["privateTimeline"] = data
    char.attributes = attrs
    return data

_STAGE_CN = [
    (0, 3, "婴孩"),
    (3, 12, "孩童"),
    (12, 18, "少年"),
    (18, 40, "壮年"),
    (40, 55, "中年"),
    (55, 130, "老年"),
]

_MILESTONE_POOL = [
    "里中有人娶妇，你随父母去吃酒。",
    "春耕时你随父亲下田，手上磨出水泡。",
    "岁歉，家中连喝三月稀粥。",
    "你随乡人赴邑中市集，第一次见贝币。",
    "邻家老人亡故，你帮忙抬棺。",
    "你学会写自己的名字。",
    "冬日大雪，全家围火而坐。",
    "你与同里少年打了一架，又和好。",
    "你随父服役，走了很远的路。",
    "你替人代写一封家书，得了几枚贝。",
    "你生了一场病，母亲守了三夜。",
    "里门贴出榜文，你去看热闹。",
    "你结识了一个外乡人，听他说起远方。",
    "你独自在井边坐了很久。",
]
_MILESTONE_BANDS = {
    "infant": [
        "母亲把你抱在怀里，灶火噼啪。",
        "你第一次看见雪，伸手去够，只抓到冷风。",
        "你学会走路，摇摇晃晃摔了一跤。",
        "夜里发热，母亲守到天亮。",
        "你被抱去里中看祭祀，鞭炮声吓得你哭。",
        "你抓住了父亲的衣角，他停下脚步。",
    ],
    "child": [
        "你跟着母亲去井边，看她打水。",
        "你在院里追鸡，被祖母喝住。",
        "你听父亲讲起他年轻时走过的路。",
        "你第一次拿筷子，把饭粒撒了一桌。",
        "你被长辈带去里门看榜，听不懂上面写什么。",
        "你和同里的孩子玩泥巴，回家挨了一顿说。",
    ],
    "student": [
        "你随父亲下田，学着辨认草和苗。",
        "你替家里跑腿，把一篮粟送到邻家。",
        "你随母亲去市集，站在摊边看人交易。",
        "你开始学写自己的名字。",
        "你生了一场病，母亲守了三夜。",
        "你和同里少年打了一架，又和好。",
    ],
    "adult": [
        "春耕时你下田，手上磨出水泡。",
        "岁歉，家中连喝三月稀粥。",
        "你随乡人赴邑中市集，第一次见贝币。",
        "你替人代写一封家书，得了几枚贝。",
        "邻家老人亡故，你帮忙抬棺。",
        "你结识了一个外乡人，听他说起远方。",
    ],
    "elder": [
        "你坐在门槛上晒太阳，看年轻人下田。",
        "你给孙辈讲起从前的事。",
        "冬天你咳了许久，家里人轮流照看。",
        "你把家里的旧物一件件擦干净。",
    ],
}


def _milestone_band(age: float) -> str:
    if age < 3:
        return "infant"
    if age < 7:
        return "child"
    if age < 15:
        return "student"
    if age < 50:
        return "adult"
    return "elder"


def _next_band_age(age: float) -> float:
    for bound in (3, 7, 15, 50):
        if age < bound:
            return float(bound)
    return 130.0


def _stage(age: float) -> str:
    for lo, hi, name in _STAGE_CN:
        if lo <= age < hi:
            return name
    return "老年"


def _birth_seconds(char: models.Character) -> int:
    if char.birth_game_seconds:
        return int(char.birth_game_seconds)
    return int((char.birth_gy or 0) * GS_YEAR)


def _age_at(char: models.Character, gs: int) -> float:
    return max(0.0, (int(gs) - _birth_seconds(char)) / GS_YEAR)


def _rng_for(char: models.Character, salt: str):
    """确定性 RNG（同角色同盐 → 同结果，便于回归）。"""
    from jiazu_kernel.rng import DeterministicRng  # type: ignore

    digest = hashlib.sha256("{}\x00{}\x00{}".format(char.soul_id, char.id, salt).encode()).digest()
    return DeterministicRng(int.from_bytes(digest[:8], "big"))


def _kernel_character(char: models.Character):
    """DB 行 → 内核 Character（供 death_probability 使用）。"""
    from jiazu_kernel.person import Character as KCharacter  # type: ignore

    attrs = dict(char.attributes or {})
    body = attrs.get("body") if isinstance(attrs.get("body"), dict) else {}
    return KCharacter(
        id=char.id,
        identity_id=char.identity_id,
        soul_id=char.soul_id,
        name=char.name,
        gender=char.gender,
        birth_game_seconds=_birth_seconds(char),
        attributes={"constitution": float(body.get("constitution", 0.55))},
        is_first_life=bool(char.is_first_life),
        life_no=int(char.incarnation_index or 1),
    )


def _scripted_payload(evs: List[models.ScriptedEvent]) -> List[dict]:
    return [
        {
            "eventId": e.id,
            "gameYear": int(e.game_year),
            "kind": e.kind,
            "title": e.title_zh,
            "titleEn": e.title_en,
            "source": e.source_ref,
        }
        for e in evs
    ]


def _scripted_montage_lines(evs: List[models.ScriptedEvent]) -> List[str]:
    return ["【史载】{}（{}年）".format(e.title_zh, int(e.game_year)) for e in evs]


def _death_age(char: models.Character, start_age: float, limit_years: float) -> float:
    """逐年掷死；到达目标年龄仍无死则自然死亡（寿命区间 55–82 岁）。"""
    from jiazu_kernel.person import death_probability  # type: ignore

    kchar = _kernel_character(char)
    rng = _rng_for(char, "death")
    age = start_age
    target = min(start_age + max(0.0, limit_years), 95.0)
    whole = int(age) + 1
    while whole <= int(target):
        p = death_probability(kchar, float(whole))
        # 首世之护由内核保证（0-12 岁随机死亡概率 0）
        if rng.random() < p:
            return float(whole)
        age = float(whole)
        whole += 1
    if target >= 55.0:  # 推演到高寿：自然寿终（绝不早于已推进到的年龄，防死亡年龄回退）
        return max(age, min(target, 55.0 + rng.randint(0, 27)))
    return 0.0


def _montage(char: models.Character, start_age: float, end_age: float) -> List[str]:
    """按年龄带选里程碑，禁止把成人事件塞给婴孩。"""
    rng = _rng_for(char, "montage")
    lines: List[str] = []
    a = float(start_age)
    while a < end_age:
        band = _milestone_band(a)
        cutoff = min(end_age, _next_band_age(a))
        # 每段 3–6 年，且不跨年龄带；0–3 岁尤其不能出现购物/下田/议婚
        b = min(cutoff, a + rng.randint(3, 6))
        if b <= a:
            b = a + 0.5
        pool = _MILESTONE_BANDS[band]
        event = pool[rng.randint(0, len(pool) - 1)]
        lines.append("{}至{}岁，{} {}".format(
            _fmt_age(a), _fmt_age(b), _stage((a + b) / 2.0), event,
        ))
        a = b
    if not lines:
        lines.append("{}岁到{}岁，日子像水一样过去。".format(_fmt_age(start_age), _fmt_age(end_age)))
    return lines[-8:]


def _fmt_age(age: float) -> str:
    return str(int(age)) if abs(age - int(age)) < 1e-9 else "{:.1f}".format(age)


def _biography(char: models.Character, identity: Optional[models.Identity], death_age: float) -> str:
    place = identity.home_town if identity is not None else "宗周"
    father = identity.father_name if identity is not None and identity.father_name else "不详"
    gender_cn = "女" if char.gender == "female" else "男"
    born = char.birth_gy
    born_label = clock_labels(int(born) * GS_YEAR).get("yearLabel") or "某年"
    died_label = clock_labels(int(born + death_age) * GS_YEAR).get("yearLabel") or "某年"
    return (
        "《人间纪·{name}传》：{name}，{gender}，{place}人，父{father}。"
        "生于{born_label}，卒于{died_label}，享年 {age:.0f}。"
        "一生无奇节，所守者一家之温饱、四时之耕织而已。"
        "史臣曰：人间之大，多是这样的无名者；然无名者，亦曾认真活过。"
    ).format(
        name=char.name,
        gender=gender_cn,
        place=place,
        father=father,
        born_label=born_label,
        died_label=died_label,
        age=death_age,
    )


async def _advance_world(session: AsyncSession, new_gs: int) -> None:
    """把世界钟基准推进到 new_gs 并持久化（岁月如流 / 推演一生）。"""
    ws = await session.get(models.WorldState, "world")
    ts = worldclock.utcnow()
    if ws is None:
        ws = models.WorldState(id="world", base_game_seconds=new_gs, base_real_ts=ts)
        session.add(ws)
    else:
        ws.base_game_seconds = int(new_gs)
        ws.base_real_ts = ts
    worldclock.configure(
        int(new_gs),
        ts,
        generation=int(ws.clock_generation or 1),
        volume_id=ws.volume_id,
    )


async def _settle_death(
    session: AsyncSession,
    *,
    char: models.Character,
    identity: Optional[models.Identity],
    soul: models.Soul,
    death_age: float,
    start_age: float,
    gs: int,
    death_cause: Optional[str] = None,
) -> dict:
    """写死亡状态、列传、记忆整理、身份封存、魂记录。"""
    char_repo = repositories.CharacterRepo(session)
    scene_repo = repositories.SceneRepo(session)

    death_gs = _birth_seconds(char) + int(death_age * GS_YEAR)
    char.life_state = "dead"
    char.death_game_seconds = death_gs
    char.death_cause = death_cause or ("寿终" if death_age >= 55 else "病故")
    char.age_gy = round(death_age, 2)
    try:
        from ..lifeclock import reset_anchor

        reset_anchor(char)
    except Exception:
        pass
    char.biography = _biography(char, identity, death_age)
    try:
        from .. import lifecycle as _lifecycle

        all_events = await _lifecycle.scripted_events_between(
            session, char.identity_id, -10**9, int(char.birth_gy + death_age)
        )
        if all_events:
            char.biography += " 史载：" + "；".join(
                "{}（{}年）".format(e.title_zh, int(e.game_year)) for e in all_events
            ) + "。"
    except Exception:
        pass

    # 多世遗物：从这一世带一件旧物走
    heirloom = None
    try:
        from .. import heirloom as heirloom_mod

        heirloom = await heirloom_mod.leave_one(session, char)
    except Exception:
        heirloom = None

    # 身后名：DNA/命途/选择/命簿 → 列传
    epitaph_text = ""
    try:
        from .. import epitaph

        epitaph_text = await epitaph.compose(session, char, identity)
        char.biography = (char.biography or "") + " " + epitaph_text
    except Exception:
        epitaph_text = ""

    montage = _montage(char, start_age, death_age)

    # 记忆整理：保留 K 条（普通 8 / 宿慧 16 / 短命 5）
    try:
        from jiazu_kernel.person import Soul as KSoul  # type: ignore

        ksoul = KSoul(
            soul_id=soul.id,
            incarnation_count=int(soul.incarnation_count or 0),
            innate_wisdom=bool(soul.innate_wisdom),
        )
        keep_k = ksoul.keep_k(previous_life_span_gy=death_age)
    except Exception:
        keep_k = 8

    existing = await char_repo.list_memories(char.id, limit=40)
    picked = [m for m in existing if m.kind == "this_life"][: max(0, keep_k - len(montage))]
    past: List[models.Memory] = []
    for line in montage:
        past.append(
            await char_repo.add_memory(
                character_id=char.id,
                soul_id=soul.id,
                summary=line,
                kind="past_life",
                game_seconds=death_gs,
                clarity=0.65,
            )
        )
    for m in picked:
        past.append(
            await char_repo.add_memory(
                character_id=char.id,
                soul_id=soul.id,
                summary=m.summary,
                kind="past_life",
                game_seconds=death_gs,
                clarity=min(0.9, float(m.clarity or 0.8)),
            )
        )

    # 身份封存
    if identity is not None:
        identity.state = "sealed"
        identity.pending_birth = False
        claim = (
            await session.execute(
                select(models.Claim)
                .where(models.Claim.identity_id == identity.id)
                .where(models.Claim.state.in_(["reserved", "active"]))
                .limit(1)
            )
        ).scalar_one_or_none()
        if claim is not None:
            claim.state = "sealed"

    # 魂：记录一世
    soul.incarnation_count = max(int(soul.incarnation_count or 0), int(char.incarnation_index or 1))
    soul.memory_retention = min(0.95, float(soul.memory_retention or 0.7) + 0.03)

    # 继承：家产按子女均分（无子女则留在原户，视为绝户前的最后一笔）
    inheritance: List[dict] = []
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    child_edges = list(
        (
            await session.execute(
                select(models.LineageEdge).where(models.LineageEdge.parent_identity_id == char.identity_id)
            )
        )
        .scalars()
        .all()
    )
    if household is not None and child_edges:
        child_ids = [e.child_identity_id for e in child_edges]
        children = list(
            (
                await session.execute(
                    select(models.Character)
                    .where(models.Character.identity_id.in_(child_ids))
                    .where(models.Character.life_state == "alive")
                )
            )
            .scalars()
            .all()
        )
        if children:
            total = float(household.wealth_bei or 0.0)
            per = round(total / len(children), 2)
            for c in children:
                inheritance.append({"characterId": c.id, "name": c.name, "shareBei": per})
            await scene_repo.append_event(
                event_type="family.inheritance",
                payload={"householdId": household.id, "totalBei": total, "shares": inheritance},
                game_seconds=death_gs,
                character_id=char.id,
            )

    # 无子女时，未亡配偶继承整户；无论有无子女，配偶接任户主（若在世）
    spouse = await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
    if household is not None and spouse is not None and spouse.life_state == "alive":
        household.head_character_id = spouse.id
        if not inheritance:
            total = float(household.wealth_bei or 0.0)
            inheritance.append(
                {
                    "characterId": spouse.id,
                    "name": spouse.name,
                    "shareBei": round(total, 2),
                    "relation": "spouse",
                }
            )
            await scene_repo.append_event(
                event_type="family.inheritance",
                payload={
                    "householdId": household.id,
                    "totalBei": total,
                    "shares": inheritance,
                    "relation": "spouse",
                },
                game_seconds=death_gs,
                character_id=char.id,
            )

    await scene_repo.append_event(
        event_type="character.died",
        payload={
            "characterId": char.id,
            "identityId": char.identity_id,
            "deathAgeGy": death_age,
            "biography": char.biography,
            "keptMemories": len(past),
        },
        game_seconds=death_gs,
        character_id=char.id,
    )
    try:
        from .. import karma as karma_mod

        await karma_mod.record_on_death(session, char, identity)
    except Exception:
        pass
    try:
        from .. import family_trust as trust_mod

        await trust_mod.ensure_successor(session, char, death_gs)
    except Exception:
        pass
    archive_payload = None
    try:
        from .. import life_archive, season as season_mod

        season_row = await season_mod.character_season(session, char)
        archive = await life_archive.create_on_death(
            session,
            char=char,
            identity=identity,
            season_id=(season_row.id if season_row is not None else None),
            game_seconds=death_gs,
            death_cause=char.death_cause or "寿终",
        )
        await season_mod.mark_dead(session, char)
        archive_payload = life_archive.payload(archive)
    except Exception:
        archive_payload = None
    await session.flush()
    return {
        "deathAgeGy": round(death_age, 2),
        "deathGameSeconds": death_gs,
        "biography": char.biography,
        "epitaph": epitaph_text,
        "heirloom": ({"id": heirloom.id, "item": heirloom.item_name, "story": heirloom.story} if heirloom is not None else None),
        "montage": montage,
        "keptMemories": [
            {"summary": m.summary, "clarity": m.clarity, "kind": m.kind} for m in past
        ],
        "inheritance": inheritance,
        "archive": archive_payload,
    }


class SkipIn(BaseModel):
    years: float = Field(default=60.0, ge=0.5, le=90.0)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/life")
async def life_state(
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> dict:
    char = await repositories.CharacterRepo(session).get_by_player(player_id)
    if char is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚无角色，请先降生")
    from ..lifeclock import ensure_current_age
    from ..history_engine import apply_due

    await ensure_current_age(session, char)
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    await enforce_historical_death(session, char, gs)
    await apply_due(session, char, gs)
    from .. import causality as causality_mod

    await causality_mod.apply_due(session, char, gs)
    causal_ctx = await causality_mod.context(session, char, gs)
    season_payload = None
    archive_payload = None
    try:
        from .. import life_archive, season as season_mod

        season_row = await season_mod.current(session, game_year=int(gs // GS_YEAR))
        player_row = await session.get(models.Player, char.player_id) if char.player_id else None
        if player_row is not None and settings.season_mode and char.life_state in ("alive", "dying", "unborn"):
            await season_mod.ensure_for_character(session, season=season_row, char=char, player=player_row)
        season_payload = season_mod.summary(season_row)
        archive_row = (
            await session.execute(select(models.LifeArchive).where(models.LifeArchive.character_id == char.id))
        ).scalar_one_or_none()
        if archive_row is not None:
            archive_payload = life_archive.payload(archive_row)
    except Exception:
        pass
    await session.commit()
    soul = await session.get(models.Soul, char.soul_id) if char.soul_id else None
    mems = await repositories.CharacterRepo(session).list_memories(char.id, limit=40)
    from .. import lifecycle

    ident = await session.get(models.Identity, char.identity_id)
    hist_event = await lifecycle.historical_death(session, char.identity_id)
    hist_age = lifecycle.historical_death_age(hist_event, ident.birth_gy if ident else None)
    upcoming = await lifecycle.scripted_events_after(session, char.identity_id, int(gs // GS_YEAR))
    return {
        "scriptedEvents": _scripted_payload(upcoming),
        "historicalDeath": (
            {
                "gameYear": int(hist_event.game_year),
                "ageGy": hist_age,
                "source": hist_event.source_ref,
            }
            if hist_event is not None
            else None
        ),
        "character": character_summary(char),
        "alive": char.life_state in ("alive", "dying"),
        "ageGy": round(float(char.age_gy or 0.0), 2),
        "soul": {
            "soulId": soul.id if soul else None,
            "incarnationCount": int(soul.incarnation_count or 0) if soul else 0,
            "innateWisdom": bool(soul.innate_wisdom) if soul else False,
        },
        "memories": {
            "thisLife": [
                {"memoryId": m.id, "summary": m.summary, "clarity": m.clarity}
                for m in mems if m.kind == "this_life"
            ][:8],
            "pastLife": [
                {"memoryId": m.id, "summary": m.summary, "clarity": m.clarity}
                for m in mems if m.kind == "past_life"
            ][:12],
        },
        "worldClock": _clock_payload(gs),
        "causality": causal_ctx,
        "season": season_payload,
        "archive": archive_payload,
    }


@router.post("/v1/life/skip")
async def skip_life(
    body: SkipIn,
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> dict:
    player = await session.get(models.Player, player_id)
    if player is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="玩家不存在")
    char = await repositories.CharacterRepo(session).get_by_player(player.id)
    if char is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚无角色，请先降生")
    from ..lifeclock import ensure_current_age, reset_anchor

    await ensure_current_age(session, char)
    if char.life_state not in ("alive", "dying"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此生已结束，请转世")

    soul = await session.get(models.Soul, char.soul_id) if char.soul_id else None
    if soul is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="魂记录缺失")
    identity = await session.get(models.Identity, char.identity_id)

    private = timeline_mod.is_private(char)
    gs = timeline_mod.scene_gs(char, game_seconds_now()) if private else game_seconds_now()
    # 人生年龄由 life_anchor/accelerated_age 推进，不再用世界历倒算
    start_age = round(max(0.0, float(char.age_gy or 0.0)), 2)
    death_age = _death_age(char, start_age, body.years)

    # 刚性史实：史实人物的卒年不可改（既不能早死，也不能晚死）
    from .. import lifecycle

    hist_event = await lifecycle.historical_death(session, char.identity_id)
    hist_age = lifecycle.historical_death_age(hist_event, identity.birth_gy if identity else None)
    forced_cause = None
    if hist_age is not None and start_age < hist_age <= start_age + body.years:
        death_age = hist_age
        forced_cause = "史载其卒"

    gy_start = int(gs // GS_YEAR)
    scripted = await lifecycle.scripted_events_between(
        session, char.identity_id, gy_start, gy_start + int(body.years)
    )
    if death_age <= 0.0:
        # 未死：只推进年龄与一段蒙太奇
        new_gs = gs + int(body.years * GS_YEAR)
        new_age = round(start_age + body.years, 2)
        if private:
            _private_world_advance(char, int(new_gs // GS_YEAR))
        char.age_gy = new_age
        reset_anchor(char, new_age)
        montage = _montage(char, start_age, start_age + body.years)
        if not private and not settings.season_mode:
            # 第一赛季（season_mode=True）：个人 skip 不得推进共享世界钟。
            await _advance_world(session, new_gs)
        from ..family import refresh_household_ages, simulate_generation

        await refresh_household_ages(session, char.household_id, new_gs, char.id)
        await simulate_generation(session, char.household_id, new_gs)
        await repositories.SceneRepo(session).append_event(
            event_type="character.years_passed",
            payload={"characterId": char.id, "years": body.years, "montage": montage},
            game_seconds=new_gs,
            character_id=char.id,
        )
        try:
            from .. import causality
            await causality.record_major(session, char, source_kind="life", source_id="years", code="life.years_passed", domain="inner", zh="又过了{}年。{}".format(body.years, "；".join(montage[:3])), en="{} years passed.".format(body.years), severity=0.2, game_seconds=new_gs, effects={"memory": "岁月过去，身上留下了痕迹。"})
            await causality.apply_due(session, char, new_gs)
        except Exception: pass
        await session.commit()
        return {
            "alive": True,
            "character": character_summary(char),
            "yearsPassed": body.years,
            "montage": montage + _scripted_montage_lines(scripted),
            "scriptedEvents": _scripted_payload(scripted),
            "worldClock": _clock_payload(new_gs),
        }

    settlement = await _settle_death(
        session,
        char=char,
        identity=identity,
        soul=soul,
        death_age=death_age,
        start_age=start_age,
        gs=gs,
        death_cause=forced_cause,
    )
    if private:
        _private_world_advance(char, int(settlement["deathGameSeconds"] // GS_YEAR))
    if not private and not settings.season_mode:
        # 第一赛季：死亡只结束个人人生；共享世界钟只由真实时间/管理员推进。
        await _advance_world(session, int(settlement["deathGameSeconds"]))
    from ..family import refresh_household_ages, simulate_generation

    await refresh_household_ages(session, char.household_id, int(settlement["deathGameSeconds"]), char.id)
    await simulate_generation(session, char.household_id, int(settlement["deathGameSeconds"]))
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="life", source_id="death", code="life.death", domain="inner", zh="你死了，年{}。此身的一生已经入史。".format(int(settlement.get("deathAgeGy") or 0)), en="You died at age {}.".format(int(settlement.get("deathAgeGy") or 0)), severity=1.0, game_seconds=int(settlement.get("deathGameSeconds") or gs), effects={"memory": "此身已死。"})
    except Exception: pass
    await session.commit()
    return {
        "alive": False,
        "character": character_summary(char),
        "yearsPassed": round(death_age - start_age, 2),
        "settlement": settlement,
        "worldClock": _clock_payload(gs),
    }


class RebirthIn(BaseModel):
    locale: str = Field(default="zh", pattern="^(zh|en)$")
    gender: Optional[str] = Field(default=None, pattern="^(male|female)$")
    dynasty: Optional[str] = Field(default=None, max_length=32)
    birthOfferCode: Optional[str] = Field(default=None, max_length=64)
    birthOfferId: Optional[str] = Field(default=None, max_length=64)
    continueLineage: bool = Field(default=False)


_REBIRTH_CLAIM_ERR = {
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


@router.post("/v1/life/rebirth")
async def rebirth(
    body: RebirthIn,
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> dict:
    player = await session.get(models.Player, player_id)
    if player is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="玩家不存在")
    char_repo = repositories.CharacterRepo(session)
    last = await char_repo.get_by_player(player.id)
    if last is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚无角色，请先降生")
    if last.life_state in ("alive", "dying"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="此生未终，不能转世")
    soul = await session.get(models.Soul, last.soul_id) if last.soul_id else None
    if soul is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="魂记录缺失")

    # 世界认领续世：优先于既有重生分支，并绕过一命制同纪元阻断（例外放行）。
    if body.birthOfferCode or body.birthOfferId:
        gs_claim = game_seconds_now()
        try:
            from .. import birth_offer as birth_offer_mod

            claimed = await birth_offer_mod.claim(
                session, player, code=body.birthOfferCode, offer_id=body.birthOfferId,
                now=gs_claim, gender=body.gender,
            )
        except ValueError as exc:
            await session.commit()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=_REBIRTH_CLAIM_ERR.get(str(exc), "无法认领此身"),
            )
        cchar = claimed["character"]
        cident = claimed["identity"]
        inc_index = int(cchar.incarnation_index or 1)
        ident_dict = {
            "identityId": cident.id,
            "fullName": cident.full_name,
            "birthGy": cident.birth_gy,
            "homeTown": cident.home_town,
        }
        await session.commit()
        await session.refresh(cchar)
        return {
            "character": character_summary(cchar),
            "identity": ident_dict,
            "incarnation": inc_index,
            "mode": "world_claim",
            "privateTimeline": dict((cchar.attributes or {}).get("privateTimeline") or {}),
            "lineage": {"descendantOf": None, "parents": None, "householdId": cchar.household_id},
            "inheritedMemories": [],
            "worldClock": _clock_payload(gs_claim),
            "season": None,
        }

    # 新一世必须出生在上一世死亡之后；第一赛季世界钟可能不随个人寿终推进，
    # 因此以 max(世界钟, 上世死亡时刻) 作为新生时刻，避免「死者重生在旧年/旧原籍」。
    world_gs = int(game_seconds_now())
    gs = max(world_gs, int(getattr(last, "death_game_seconds", 0) or 0))
    incarnation = int(soul.incarnation_count or 1) + 1
    soul.incarnation_count = incarnation
    # 一命制：此身不能复活；只有玩家显式 continueLineage=true 才允许投生后代。
    # 默认绝不自动投生到上一世子女/孙辈，也绝不复用上一世 household。
    lineage_precreated = None
    try:
        from .. import season as season_mod

        blocked = await season_mod.block_rebirth(session, last)
        if blocked:
            if not body.continueLineage:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=blocked)
            from ..family import rebirth_into_lineage as _lineage_rebirth

            lineage_precreated = await _lineage_rebirth(
                session, last=last, soul=soul, player=player,
                incarnation=incarnation, game_seconds=gs, gender=body.gender,
            )
            if lineage_precreated is None:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=blocked)
    except HTTPException:
        raise
    except Exception:
        lineage_precreated = None

    # 任一世的极低概率：投生为有史载生卒的史实人物。该世走私人历史时间线。
    import random
    from .. import timeline as timeline_mod, locations as locations_mod

    historical_identity = None
    historical_private = False
    previous_private = timeline_mod.info(last)
    private_prev = previous_private.get("mode") == "dynasty"
    if lineage_precreated is not None:
        # 后代接力优先于一命阻断：新角色从子女/孙辈出生，旧角色保持死亡与入史。
        historical_identity = None
        historical_private = False
        private_prev = False
    if random.random() < float(getattr(settings, "historical_birth_rate", 0.01) or 0.0):
        # 按下一世应处的时代，从人物库随机取真实人物；不改变生卒与史实。
        from ..historical_birth import claim_for_gy
        if private_prev:
            next_gy = int(previous_private.get("worldGy") or (int(previous_private.get("birthGs") or 0) // GS_YEAR))
        else:
            next_gy = int(gs // GS_YEAR)
        try:
            historical_identity = await claim_for_gy(
                session, player.id, gy=next_gy, gender=body.gender,
                dynasty_wide=False,
            )
            historical_private = historical_identity is not None
        except Exception:
            historical_identity = None
            historical_private = False
        # 测试库/人物库为空时的旧池兜底。
        if historical_identity is None and not private_prev and settings.app_env == "test":
            try:
                historical_identity = await repositories.IdentityRepo(session).claim_identity(
                    player.id, era_tag=None, gender=body.gender, famous_only=True
                )
                historical_private = historical_identity is not None
            except (LookupError, RuntimeError):
                historical_identity = None
                historical_private = False

    from ..family import ensure_lineage, rebirth_into_lineage

    identity = None
    lineage = None

    # 史实出生优先于穿越时间线：若随机为真实人物，这一世走史实回望。
    if historical_private and historical_identity is not None:
        private_prev = False

    if private_prev:
        # 穿越时间线：人物死亡后，世界时间自动向后；到民国末年必须重新选朝代。
        from .. import stages as stages_mod, dynasties as dynasty_mod
        from .. import names as names_mod, inventory

        world_gy = int(previous_private.get("worldGy") or (int(previous_private.get("birthGs") or 0) // GS_YEAR))
        start_dynasty = str(previous_private.get("startDynasty") or previous_private.get("dynasty") or "")
        start_gy = int(previous_private.get("startGy") or previous_private.get("worldGy") or world_gy)
        if world_gy >= PRIVATE_WORLD_END_GY:
            chosen = body.dynasty or ""
            row = dynasty_mod.get(chosen)
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="穿越已至民国末年，请指定下一轮回朝代（dynasty）后再转世。",
                )
            world_gy = int(row[1]); start_gy = int(row[1]); start_dynasty = row[0]
        current_dynasty = stages_mod.module_for(world_gy).get("dynasty") or start_dynasty
        birth_gs = world_gy * GS_YEAR
        era_tag = "pre_qin"
        try:
            from jiazu_kernel.calendar import era_tag_of
            era_tag = era_tag_of(birth_gs)
        except Exception:
            pass
        try:
            identity = await repositories.IdentityRepo(session).claim_identity(
                player.id, era_tag=era_tag, gender=body.gender, ordinary_only=True
            )
        except LookupError:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="身份池已枯竭")
        except RuntimeError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="身份认领冲突，请重试")
        display_name = await names_mod.unique_name(
            session, identity.full_name, gender=identity.gender,
            clan=identity.clan_name or identity.surname, given=identity.given_name, home=identity.home_town,
        )
        char = await char_repo.create_character(
            player_id=player.id, soul_id=soul.id, identity=identity,
            incarnation_index=incarnation, game_seconds=birth_gs,
            location_id=locations_mod.birth_location_for_home(identity.home_town, last.location_id or "li_feng"),
            display_name=display_name,
        )
        await ensure_lineage(session, identity, char, fresh_household=True)
        char.birth_game_seconds = birth_gs
        char.birth_gy = world_gy
        char.age_gy = 0.0
        char.life_anchor_age_gy = 0.0
        char.life_anchor_real_ts = models.utcnow()
        attrs = dict(char.attributes or {})
        attrs["privateTimeline"] = {
            "mode": "dynasty", "demo": False, "birthGs": birth_gs,
            "worldGy": world_gy, "worldEndGy": PRIVATE_WORLD_END_GY,
            "startGy": start_gy, "startDynasty": start_dynasty,
            "currentDynasty": current_dynasty, "dynasty": start_dynasty,
            "label": "穿越 · 第{}世 · {}".format(incarnation, current_dynasty),
        }
        char.attributes = attrs
        await inventory.grant_starter(session, char, identity.era_tag)
        gs = birth_gs
    elif historical_private and historical_identity is not None:
        identity = historical_identity
        birth_gs = int(identity.birth_gy) * 31_556_952
        birth_location = locations_mod.birth_location_for_home(identity.home_town, last.location_id or "li_feng")
        char = await char_repo.create_character(
            player_id=player.id, soul_id=soul.id, identity=identity,
            incarnation_index=incarnation, game_seconds=birth_gs, location_id=birth_location,
        )
        await ensure_lineage(session, identity, char, fresh_household=True)
        char.birth_game_seconds = birth_gs
        char.birth_gy = int(identity.birth_gy)
        char.age_gy = 0.0
        char.life_anchor_age_gy = 0.0
        char.life_anchor_real_ts = models.utcnow()
        attrs = dict(char.attributes or {})
        attrs["privateTimeline"] = {
            "mode": "historical",
            "identityId": identity.id,
            "birthGs": birth_gs,
            "label": "史实回望 · {}".format(identity.full_name),
        }
        # 人物库资料不全时，按史料事实调用 AI 补全，并写回 person_record。
        try:
            from ..historical_profile import enrich_identity
            historical_profile = await enrich_identity(session, identity, body.locale)
        except Exception:
            historical_profile = None
        if historical_profile:
            attrs["historicalProfileId"] = historical_profile.get("personId")
        char.attributes = attrs
        from .. import inventory

        await inventory.grant_starter(session, char, identity.era_tag)
        gs = birth_gs
    else:
        if lineage_precreated is not None:
            lineage = lineage_precreated
        else:
            try:
                lineage = await rebirth_into_lineage(
                    session, last=last, soul=soul, player=player,
                    incarnation=incarnation, game_seconds=gs, gender=body.gender,
                )
            except Exception:
                lineage = None
        if lineage is not None:
            char = lineage["character"]  # type: ignore[assignment]
            identity = lineage["identity"]
            from .. import inventory

            await inventory.grant_starter(session, char, identity.era_tag)
        else:
            ident_repo = repositories.IdentityRepo(session)
            era_tag = "pre_qin"
            try:
                from jiazu_kernel.calendar import era_tag_of  # type: ignore
    
                era_tag = era_tag_of(gs)
            except Exception:
                era_tag = "pre_qin"
            last_identity = await session.get(models.Identity, last.identity_id) if last.identity_id else None
            last_home = last_identity.home_town if last_identity is not None else ""
            try:
                identity = await ident_repo.claim_identity(
                    player.id, era_tag=era_tag, gender=body.gender,
                    exclude_home=last_home or None,
                )
            except LookupError:
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="身份池已枯竭")
            except RuntimeError:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="身份认领冲突，请重试")
            birth_location = locations_mod.birth_location_for_home(identity.home_town, last.location_id or "li_feng")
            char = await char_repo.create_character(
                player_id=player.id,
                soul_id=soul.id,
                identity=identity,
                incarnation_index=incarnation,
                game_seconds=gs,
                location_id=birth_location,
            )
            await ensure_lineage(session, identity, char, fresh_household=True)
            from .. import names as names_mod
    
            char.name = await names_mod.unique_name(
                session, char.name, gender=char.gender,
                clan=identity.clan_name or identity.surname,
                given=identity.given_name, home=identity.home_town,
            )
            if int(char.birth_game_seconds or 0) < gs:
                char.birth_game_seconds = int(gs)
                char.birth_gy = int(gs // 31_556_952)
            from .. import inventory
    
            await inventory.grant_starter(session, char, identity.era_tag)

    # 千人千面：重生也要有 DNA/命途，再领取遗物
    try:
        from .. import drama as drama_mod

        await drama_mod.ensure_lore(session, char, identity)
    except Exception:
        pass
    try:
        from .. import heirloom as heirloom_mod

        await heirloom_mod.claim(session, char, gs)
    except Exception:
        pass

    # 装载宿世之忆：上一世 kind=past_life 的记忆复制给新角色（清晰度衰减）
    stmt = (
        select(models.Memory)
        .where(models.Memory.character_id == last.id)
        .where(models.Memory.kind == "past_life")
        .order_by(models.Memory.clarity.desc())
        .limit(16)
    )
    inherited = list((await session.execute(stmt)).scalars().all())
    if bool(((last.attributes or {}).get("privateTimeline") or {}).get("demo")):
        inherited = []  # 演示人生不保存任何记忆
    for mem in inherited[:8]:
        await char_repo.add_memory(
            character_id=char.id,
            soul_id=soul.id,
            summary=mem.summary,
            kind="past_life",
            game_seconds=gs,
            clarity=round(float(mem.clarity or 0.6) * 0.75, 2),
        )

    await char_repo.add_memory(
        character_id=char.id,
        soul_id=soul.id,
        summary="你带着前世残影再入人间：有些事你仿佛记得，却说不清。",
        kind="past_life",
        game_seconds=gs,
        clarity=0.55,
    )
    try:
        from .. import causality

        await causality.record_major(
            session, char, source_kind="life", source_id=char.id, code="life.reborn", domain="inner",
            zh="你带着前世残影再次出生。", en="You were born again carrying echoes.",
            severity=0.8, due_in_days=7,
            effects={"memory": "你又出生了一次。", "status": "reborn"},
            game_seconds=gs,
        )
    except Exception:
        pass
    season_payload = None
    try:
        from .. import season as season_mod

        season_row = await season_mod.current(session, game_year=int(gs // GS_YEAR))
        await season_mod.register_character(
            session,
            season=season_row,
            char=char,
            player=player,
            mode=("private" if (historical_private or private_prev) else "season"),
        )
        season_payload = season_mod.summary(season_row)
    except Exception:
        season_payload = None
    await repositories.SceneRepo(session).append_event(
        event_type="character.reincarnated",
        payload={
            "characterId": char.id,
            "incarnation": incarnation,
            "memoryCount": len(inherited),
            "identityId": identity.id,
        },
        game_seconds=gs,
        character_id=char.id,
    )
    await session.commit()
    await session.refresh(char)

    return {
        "character": character_summary(char),
        "identity": {
            "identityId": identity.id,
            "fullName": identity.full_name,
            "birthGy": identity.birth_gy,
            "homeTown": identity.home_town,
        },
        "incarnation": incarnation,
        "mode": ("historical" if historical_private else (lineage["mode"] if lineage is not None else "random")),
        "privateTimeline": dict((char.attributes or {}).get("privateTimeline") or {}),
        "lineage": (
            {
                "descendantOf": lineage.get("descendantOf"),
                "parents": lineage.get("parents"),
                "householdId": lineage.get("householdId"),
            }
            if lineage is not None
            else None
        ),
        "inheritedMemories": [
            {"summary": m.summary, "clarity": m.clarity} for m in inherited[:8]
        ],
        "worldClock": _clock_payload(gs),
        "season": season_payload,
    }


def _clock_payload(gs: int) -> dict:
    labels = clock_labels(gs)
    labels.update(worldclock.snapshot())
    return labels


async def enforce_historical_death(session: AsyncSession, char: models.Character, gs: int) -> Optional[dict]:
    """史实人物到达史载卒年时强制死亡；返回结算，未到/非史实返回 None。"""
    from .. import lifecycle, timeline as timeline_mod

    if char is None or char.life_state not in ("alive", "dying"):
        return None
    if not timeline_mod.is_private(char):
        return None
    if str((timeline_mod.info(char) or {}).get("mode")) != "historical":
        return None
    identity = await session.get(models.Identity, char.identity_id)
    soul = await session.get(models.Soul, char.soul_id) if char.soul_id else None
    if identity is None or soul is None:
        return None
    death_ev = await lifecycle.historical_death(session, char.identity_id)
    death_age = lifecycle.historical_death_age(death_ev, identity.birth_gy)
    if death_age is None:
        return None
    age = float(char.age_gy or 0.0)
    if age < death_age:
        return None
    settlement = await _settle_death(
        session, char=char, identity=identity, soul=soul,
        death_age=death_age, start_age=max(0.0, age - 0.01), gs=gs,
        death_cause="史载其卒",
    )
    await session.commit()
    return settlement
