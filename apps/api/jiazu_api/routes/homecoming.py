"""归家册：离开一段时间后，回来先看见「你不在时，世界仍留下了什么」。

不是挂机收益，不做“离线惩罚”，也不替你过日子：只把已真实累积、尚未处理的线索
（未拆的信、未解的异兆、未了结的公事与后果、待答的提亲）重新组织成一段克制、
可读的回归摘要。所有文案都对应真实数据，不虚构婚丧生死。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, timeline as timeline_mod
from . import game_seconds_now, get_db, request_locale, require_character

router = APIRouter(tags=["homecoming"])
AWAY_HOURS = 4.0


def _aware(dt):
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _excerpt(scene: models.Scene, limit: int = 110) -> str:
    parts: List[str] = []
    for b in scene.blocks or []:
        for p in b.get("body") or []:
            if isinstance(p, dict) and p.get("text"):
                parts.append(str(p["text"]))
        for d in b.get("dialogue") or []:
            if isinstance(d, dict) and d.get("text"):
                parts.append("〔{}〕「{}」".format(d.get("speaker", ""), d["text"]))
    text = " ".join(" ".join(parts).split())
    return text[:limit] + ("…" if len(text) > limit else "")


@router.get("/v1/homecoming")
async def homecoming(
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
) -> dict:
    en = locale == "en"
    last = (
        await session.execute(
            select(models.Scene)
            .where(models.Scene.character_id == char.id)
            .order_by(models.Scene.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    now = datetime.now(timezone.utc)
    away_hours = 0.0
    if last is not None and _aware(last.created_at) is not None:
        away_hours = max(0.0, (now - _aware(last.created_at)).total_seconds() / 3600.0)
    now_gs = timeline_mod.scene_gs(char, game_seconds_now())

    async def _count(q) -> int:
        return int((await session.execute(q)).scalar_one() or 0)

    unread_letters = await _count(
        select(func.count()).select_from(models.Letter)
        .where(models.Letter.to_character_id == char.id, models.Letter.read.is_(False))
    )
    unread_omens = await _count(
        select(func.count()).select_from(models.Omen)
        .where(models.Omen.character_id == char.id, models.Omen.status == "unread")
    )
    open_community = await _count(
        select(func.count()).select_from(models.CommunityEvent)
        .where(models.CommunityEvent.place_id == char.location_id, models.CommunityEvent.status == "open")
    )
    due_consequences = await _count(
        select(func.count()).select_from(models.LifeConsequence)
        .where(
            models.LifeConsequence.character_id == char.id,
            models.LifeConsequence.status == "pending",
            models.LifeConsequence.due_game_seconds.is_not(None),
            models.LifeConsequence.due_game_seconds <= now_gs,
        )
    )
    proposals = await _count(
        select(func.count()).select_from(models.Relation)
        .where(models.Relation.to_character_id == char.id, models.Relation.stage == "proposed")
    )

    hooks: List[Dict[str, Any]] = []
    if unread_letters:
        hooks.append({"kind": "letters", "action": "letters",
                      "zh": "信匣里有一封你走后到的信，还没拆。",
                      "en": "A letter arrived after you left; it is still sealed."})
    if unread_omens:
        hooks.append({"kind": "omens", "action": None,
                      "zh": "有 {} 个异兆，你还没去解。".format(unread_omens),
                      "en": "{} omen(s) still wait to be read.".format(unread_omens)})
    if open_community:
        hooks.append({"kind": "community", "action": None,
                      "zh": "里中还有 {} 件公事没个结果。".format(open_community),
                      "en": "{} local affair(s) remain unsettled.".format(open_community)})
    if due_consequences:
        hooks.append({"kind": "consequence", "action": None,
                      "zh": "有一桩未了之事，到期了。",
                      "en": "Something you set in motion has come due."})
    if proposals:
        hooks.append({"kind": "proposal", "action": "market",
                      "zh": "媒人留了话，等你回来定夺。",
                      "en": "A matchmaker left word, awaiting your answer."})

    due = bool(hooks) and away_hours >= AWAY_HOURS
    if not due:
        return {
            "due": False,
            "awayRealHours": round(away_hours, 1),
            "paused": True,
            "note": "你不在时，此身停在原处；没有替你过日子。回来从上一场继续。"
            if not en else "While you were away, this life stayed where you left it. Nothing was lived on your behalf.",
        }

    lines = [h["en"] if en else h["zh"] for h in hooks]
    action_hook = next((h for h in hooks if h["action"]), hooks[0])
    period = ("half a day" if en else "半日") if away_hours < 12 else (
        "%d days" % max(1, int(away_hours // 24)) if en else "%d日" % max(1, int(away_hours // 24))
    )
    return {
        "due": True,
        "awayRealHours": round(away_hours, 1),
        "period": period,
        "paused": True,
        "title": "The days you were away" if en else "你离开的这些日子",
        "lines": lines,
        "hooks": hooks,
        "hook": action_hook["en"] if en else action_hook["zh"],
        "hookAction": action_hook["action"],
        "lastScene": {
            "place": last.place_label,
            "command": last.command_text,
            "excerpt": _excerpt(last),
        },
    }
