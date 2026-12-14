"""地方委托：力役、邮驿、义仓、商旅、水利、社祭。

任务只描述地方公共事务，不伪造具体史实、不引入打怪/寻宝/抽奖。
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import era_tasks, models, openworld
from .repositories import new_id

KIND_LABEL = {
    "corvee": ("力役", "Corvée"),
    "post": ("邮驿", "Post relay"),
    "relief": ("义仓", "Granary relief"),
    "escort": ("商旅", "Travel escort"),
    "water": ("水利", "Water works"),
    "rite": ("社祭", "Local rite"),
}

TEMPLATES = [
    ("corvee", "修渠", "里中要修一段旧渠，赶在下一场雨前完工。", 1.0, 1.0),
    ("water", "疏井", "井台淤了，各家要轮流出人清一清。", 0.6, 0.8),
    ("relief", "义仓出粟", "仓里要盘一遍陈粟，需人记账、搬运。", 1.2, 0.0),
    ("post", "送一封驿书", "有一封公文要送到邻邑，路上要有人跑一趟。", 1.5, 0.0),
    ("escort", "护送行商", "几位行商要往邻邑去，缺一个熟路的人同行。", 2.0, 0.0),
    ("rite", "社祭执事", "社日将至，社树下的祭器、席次都要人照看。", 0.8, 0.5),
]


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def payload(row: models.WorldTask, locale: str = "zh") -> Dict[str, Any]:
    zh, en = KIND_LABEL.get(str(row.kind), (str(row.kind), str(row.kind)))
    return {
        "taskId": row.id,
        "kind": row.kind,
        "kindLabel": en if locale == "en" else zh,
        "title": row.title,
        "body": row.body,
        "regionId": row.region_id,
        "targetRegionId": row.target_region_id,
        "rewardBei": round(float(row.reward_bei or 0), 2),
        "rewardGrain": round(float(row.reward_grain or 0), 2),
        "status": row.status,
        "chainKey": row.chain_key,
        "chainStep": int(row.chain_step or 0),
        "parentTaskId": row.parent_task_id,
        "claimedByCharacterId": row.claimed_by_character_id,
        "expiresAt": _aware(row.expires_at).isoformat() if _aware(row.expires_at) else None,
    }


async def ensure_tasks(session: AsyncSession, char: models.Character, game_seconds: int, limit: int = 3) -> List[models.WorldTask]:
    era = openworld.era_context(char, game_seconds)
    region = openworld.current_region(char, game_seconds)
    now = datetime.now(timezone.utc)
    rows = list(
        (
            await session.execute(
                select(models.WorldTask).where(
                    models.WorldTask.module_id == era["moduleId"],
                    models.WorldTask.region_id == region["regionId"],
                    models.WorldTask.status.in_(("open", "claimed")),
                ).order_by(models.WorldTask.created_at.desc()).limit(limit)
            )
        ).scalars().all()
    )
    live = [r for r in rows if r.expires_at is None or _aware(r.expires_at) >= now]
    if len(live) >= limit:
        return live[:limit]
    region_nodes = [r for r in openworld.openworld_map.module_regions(era["moduleId"]) if r["regionId"] != region["regionId"]]
    for idx in range(limit - len(live)):
        seed = int(hashlib.sha256("{}:{}:{}:{}".format(era["moduleId"], region["regionId"], int(game_seconds // 86_400), idx).encode()).hexdigest()[:8], 16)
        templates = era_tasks.templates_for(era["moduleId"]);
        kind, title, body, reward_bei, reward_grain = templates[seed % len(templates)]
        target = None
        if kind in ("post", "escort") and region_nodes:
            target = region_nodes[seed % len(region_nodes)]["regionId"]
            body = body + " 目的地：{}。".format(region_nodes[seed % len(region_nodes)]["nameZh"])
        if target:
            title = title + "·往" + next((r["nameZh"] for r in region_nodes if r["regionId"] == target), "邻邑")
        row = models.WorldTask(
            id=new_id("wtk"), module_id=era["moduleId"], region_id=region["regionId"],
            kind=kind, title=title, body=body, target_region_id=target,
            objectives=[{"type": "visit" if target else "local", "regionId": target or region["regionId"]}],
            reward_bei=reward_bei, reward_grain=reward_grain, status="open",
            chain_key="{}:{}:{}".format(era["moduleId"], region["regionId"], kind), chain_step=1,
            expires_at=now + timedelta(days=7),
            meta={"generatedBy": "openworld", "seed": seed},
        )
        session.add(row)
        live.append(row)
    await session.flush()
    return live[:limit]


async def my_tasks(session: AsyncSession, char: models.Character, game_seconds: int, limit: int = 6) -> List[models.WorldTask]:
    era = openworld.era_context(char, game_seconds)
    rows = list(
        (
            await session.execute(
                select(models.WorldTask).where(
                    models.WorldTask.module_id == era["moduleId"],
                    models.WorldTask.claimed_by_character_id == char.id,
                    models.WorldTask.status == "claimed",
                ).order_by(models.WorldTask.created_at.desc()).limit(limit)
            )
        ).scalars().all()
    )
    return rows


async def accept(session: AsyncSession, char: models.Character, task_id: str, game_seconds: int) -> models.WorldTask:
    if float(char.age_gy or 0.0) < 16.0:
        raise ValueError("TOO_YOUNG")
    task = await session.get(models.WorldTask, task_id)
    if task is None or task.status != "open":
        raise ValueError("NO_TASK")
    if task.expires_at is not None and _aware(task.expires_at) < datetime.now(timezone.utc):
        task.status = "expired"
        await session.flush()
        raise ValueError("EXPIRED")
    era = openworld.era_context(char, game_seconds)
    current = openworld.current_region(char, game_seconds)
    if task.module_id != era["moduleId"] or task.region_id != current["regionId"]:
        raise ValueError("REMOTE")
    task.status = "claimed"
    task.claimed_by_character_id = char.id
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="world.task.accepted",
                             payload={"taskId": task.id, "kind": task.kind, "title": task.title},
                             game_seconds=int(game_seconds)))
    await session.flush()
    return task


async def _spawn_followup(
    session: AsyncSession, char: models.Character, task: models.WorldTask, game_seconds: int
) -> Optional[models.WorldTask]:
    """完成地方委托后生成下一步（最多两步），让“办事”有回执/验收，不是一次性按钮。"""
    if not task.chain_key or int(task.chain_step or 0) <= 0 or int(task.chain_step or 0) >= 2:
        return None
    follow = {
        "corvee": ("验收渠工", "渠已修好，里正与邻户要来看水；你需在场应答。"),
        "water": ("复看井台", "井已淘过，再看一遍水脉与井栏，免得白费一日。"),
        "relief": ("监放陈粟", "仓里的陈粟已盘出，明日要在社树下按户分放。"),
        "post": ("取回驿书回执", "驿书已送到，须回原处取一封回执。"),
        "escort": ("回程复命", "商旅已到邻邑，回原处向托付的人复命。"),
        "rite": ("谢社", "社祭已毕，次日要向社树与执事谢礼。"),
    }.get(str(task.kind), ("续办", "上一件事还有下文。"))
    title, body = follow
    target = task.region_id if task.target_region_id else None
    next_row = models.WorldTask(
        id=new_id("wtk"), module_id=task.module_id, region_id=task.region_id,
        kind=task.kind, title="续·" + title, body=body,
        target_region_id=target,
        objectives=[{"type": "visit" if target else "local", "regionId": target or task.region_id}],
        chain_key=task.chain_key, chain_step=int(task.chain_step or 0) + 1, parent_task_id=task.id,
        reward_bei=round(float(task.reward_bei or 0) * 0.6, 2),
        reward_grain=round(float(task.reward_grain or 0) * 0.5, 2),
        status="claimed", claimed_by_character_id=char.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=5),
        meta={"generatedBy": "chain", "parentTaskId": task.id},
    )
    session.add(next_row)
    await session.flush()
    return next_row


async def complete(session: AsyncSession, char: models.Character, task_id: str, game_seconds: int) -> Dict[str, Any]:
    task = await session.get(models.WorldTask, task_id)
    if task is None or task.status != "claimed" or task.claimed_by_character_id != char.id:
        raise ValueError("NOT_CLAIMED")
    current = openworld.current_region(char, game_seconds)
    if task.target_region_id:
        if current["regionId"] != task.target_region_id:
            raise ValueError("NOT_AT_TARGET")
    elif current["regionId"] != task.region_id:
        raise ValueError("REMOTE")
    era = openworld.era_context(char, game_seconds)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is not None:
        household.wealth_bei = round(float(household.wealth_bei or 0.0) + float(task.reward_bei or 0.0), 2)
        household.grain_dou = round(float(household.grain_dou or 0.0) + float(task.reward_grain or 0.0), 2)
    task.status = "completed"
    task.completed_at = models.utcnow()
    season_id = await openworld.active_season_id(session)
    await openworld.adjust_region_state(
        session, season_id=season_id, era=era, region_id=task.region_id,
        prosperity=0.02, security=0.01, mood=0.02,
    )
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="world.task.completed",
                             payload={"taskId": task.id, "kind": task.kind, "title": task.title,
                                      "rewardBei": task.reward_bei, "rewardGrain": task.reward_grain},
                             game_seconds=int(game_seconds)))
    try:
        from . import causality
        await causality.record_major(
            session, char, source_kind="world_task", source_id=task.id, code="world.task.{}".format(task.kind),
            domain="reputation", zh="你完成了地方委托「{}」。".format(task.title),
            en="You completed a local commission: {}.".format(task.title),
            severity=0.3, due_in_days=7,
            effects={"memory": "你替地方办成了一件事。"}, game_seconds=int(game_seconds),
        )
    except Exception:
        pass
    if not task.chain_key:
        # 兼容上线前生成的旧委托：完成时补上链标识，仍有后续。
        task.chain_key = "{}:{}:{}".format(task.module_id, task.region_id, task.kind)
        task.chain_step = max(1, int(task.chain_step or 0))
    next_row = await _spawn_followup(session, char, task, game_seconds)
    await session.flush()
    return {
        "task": payload(task), "rewardBei": task.reward_bei, "rewardGrain": task.reward_grain,
        "nextTask": payload(next_row) if next_row is not None else None,
        "message": "你完成了「{}」。{}".format(task.title, " 后续：" + next_row.title if next_row is not None else ""),
    }
