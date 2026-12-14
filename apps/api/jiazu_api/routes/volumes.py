"""卷推进（岁月如流）P0.4：

- ``POST /v1/volumes/advance``：把世界钟推进到下一卷开卷年代，旧卷 settled、新卷 live；
  活着的角色按世界历同步变老（超过寿命上限者在下一版触发死亡结算）。
- 需要 ``X-Admin-Token``（默认 dev-admin，生产由 ADMIN_TOKEN 覆盖）。

历史不可改：卷推进只按刚性剧本翻页，玩家行为不影响结果（C6）。
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, worldclock
from ..config import settings
from ..repositories import new_id
from . import game_seconds_now, get_db

router = APIRouter(tags=["volumes"])

GS_YEAR = worldclock.GAME_SECONDS_PER_YEAR


def _require_admin(x_admin_token: Optional[str]) -> None:
    if not x_admin_token or x_admin_token != settings.admin_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要运维令牌（X-Admin-Token）")


def _birth_gs(char: models.Character) -> int:
    if char.birth_game_seconds:
        return int(char.birth_game_seconds)
    return int((char.birth_gy or 0) * GS_YEAR)


@router.post("/v1/volumes/advance")
async def advance_volume(
    x_admin_token: Optional[str] = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    _require_admin(x_admin_token)

    vols: List[models.Volume] = list(
        (await session.execute(select(models.Volume).order_by(models.Volume.seq))).scalars().all()
    )
    if not vols:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="没有卷数据")

    current = next((v for v in vols if v.state == "live"), None)
    if current is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="当前没有 live 卷")
    nxt = next((v for v in vols if v.seq > current.seq), None)
    if nxt is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="已是最后一卷，无法翻页")

    target_gs = int(nxt.start_game_year) * GS_YEAR
    previous_gs = game_seconds_now()

    # 世界钟推进（复用生命闭环的持久化推进）
    from .life import _advance_world  # 延迟 import，避免循环

    await _advance_world(session, max(target_gs, previous_gs))

    current.state = "settled"
    nxt.state = "live"
    for v in vols:
        if v.seq > nxt.seq and v.state == "live":
            v.state = "scheduled"

    # 活着的人随世界历变老；跨代者以「岁月蒙太奇」结算（死亡/中段摘要）
    from .life import _biography, _montage  # 延迟 import，避免循环

    now_gs = int(max(target_gs, previous_gs))
    alive = list(
        (await session.execute(select(models.Character).where(models.Character.life_state == "alive"))).scalars().all()
    )
    settlements: List[dict] = []
    aged = 0
    for char in alive:
        old_age = float(char.age_gy or 0.0)
        new_age = max(0.0, (now_gs - _birth_gs(char)) / GS_YEAR)
        char.age_gy = round(new_age, 2)
        try:
            from ..lifeclock import reset_anchor

            reset_anchor(char)
        except Exception:
            pass
        montage = _montage(char, old_age, new_age)
        identity = await session.get(models.Identity, char.identity_id)
        if new_age > 95.0:
            char.life_state = "dead"
            char.death_game_seconds = now_gs
            char.death_cause = "岁月如流"
            char.biography = _biography(char, identity, new_age)
            # 记忆整理：写入 past_life，供转世继承
            try:
                from jiazu_kernel.person import Soul as KSoul  # type: ignore

                soul = await session.get(models.Soul, char.soul_id) if char.soul_id else None
                keep_k = KSoul(
                    soul_id=soul.id if soul else "s",
                    incarnation_count=int(soul.incarnation_count or 0) if soul else 0,
                    innate_wisdom=bool(soul.innate_wisdom) if soul else False,
                ).keep_k(previous_life_span_gy=new_age)
            except Exception:
                keep_k = 8
            for line in montage[-keep_k:]:
                session.add(
                    models.Memory(
                        id=new_id("m"),
                        character_id=char.id,
                        soul_id=char.soul_id,
                        kind="past_life",
                        summary=line[:400],
                        clarity=0.6,
                        game_seconds=now_gs,
                    )
                )
            settlements.append(
                {
                    "characterId": char.id,
                    "name": char.name,
                    "deathAgeGy": round(new_age, 2),
                    "biography": char.biography,
                    "montage": montage,
                }
            )
        else:
            # 未死：把这段岁月压成一条「中间摘要」记忆
            if montage:
                session.add(
                    models.Memory(
                        id=new_id("m"),
                        character_id=char.id,
                        soul_id=char.soul_id,
                        kind="this_life",
                        summary="岁月如流：" + "；".join(montage[-3:])[:300],
                        clarity=0.5,
                        game_seconds=now_gs,
                    )
                )
        aged += 1

    summary = "史册翻页：{} → {}（game_year {} → {}）。天地不仁，岁月如流；活着的人，都长了几岁。".format(
        current.era_label, nxt.era_label, current.end_game_year, nxt.start_game_year
    )
    session.add(
        models.Event(
            id=new_id("ev"),
            character_id=None,
            type="volume.turned",
            payload={
                "fromVolume": current.id,
                "toVolume": nxt.id,
                "summary": summary,
                "charactersAged": aged,
            },
            game_seconds=int(max(target_gs, previous_gs)),
        )
    )
    await session.commit()
    chronicle_events = list(
        (
            await session.execute(
                select(models.ScriptedEvent)
                .where(models.ScriptedEvent.identity_id.is_(None))
                .where(models.ScriptedEvent.game_year > current.end_game_year)
                .where(models.ScriptedEvent.game_year <= nxt.end_game_year)
                .order_by(models.ScriptedEvent.game_year)
            )
        )
        .scalars()
        .all()
    )

    return {
        "previous": {
            "volumeId": current.id,
            "titleZh": current.title_zh,
            "eraLabel": current.era_label,
            "state": current.state,
        },
        "current": {
            "volumeId": nxt.id,
            "titleZh": nxt.title_zh,
            "eraLabel": nxt.era_label,
            "state": nxt.state,
            "startGameYear": nxt.start_game_year,
            "endGameYear": nxt.end_game_year,
        },
        "summary": summary,
        "charactersAged": aged,
        "settlements": settlements,
        "chronicleEvents": [
            {
                "eventId": e.id,
                "gameYear": int(e.game_year),
                "title": e.title_zh,
                "titleEn": e.title_en,
                "source": e.source_ref,
            }
            for e in chronicle_events
        ],
        "worldClock": _clock_payload(),
    }


def _clock_payload() -> dict:
    from . import clock_labels

    gs = game_seconds_now()
    payload = dict(clock_labels(gs))
    payload.update(worldclock.snapshot())
    return payload
