"""会话与账号安全：把可猜测的 dev-<player_id> 升级为随机服务端 token。"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _aware(dt):
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


async def create_session(session: AsyncSession, player_id: str, user_agent: str = "", ttl_days: int = 30) -> Tuple[str, models.Session]:
    token = "rjs_" + secrets.token_urlsafe(36)
    row = models.Session(
        id=new_id("ss"),
        player_id=player_id,
        token_hash=_hash(token),
        expires_at=models.utcnow() + timedelta(days=ttl_days),
        user_agent=(user_agent or "")[:160],
    )
    session.add(row)
    await session.flush()
    return token, row


async def resolve(session: AsyncSession, token: str) -> Optional[models.Player]:
    if not token:
        return None
    row = (
        await session.execute(
            select(models.Session).where(
                models.Session.token_hash == _hash(token),
                models.Session.revoked.is_(False),
            )
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    exp = _aware(row.expires_at)
    if exp is not None and exp <= datetime.now(timezone.utc):
        return None
    return await session.get(models.Player, row.player_id)


async def revoke_others(session: AsyncSession, player_id: str, keep_token: str = "") -> None:
    """修改密码后吊销该玩家所有其他会话；保留当前会话。"""
    keep_hash = _hash(keep_token) if keep_token else ""
    rows = list((await session.execute(select(models.Session).where(models.Session.player_id == player_id).where(models.Session.revoked.is_(False)))).scalars().all())
    for row in rows:
        if keep_hash and row.token_hash == keep_hash:
            continue
        row.revoked = True


async def revoke(session: AsyncSession, token: str) -> None:
    row = (
        await session.execute(select(models.Session).where(models.Session.token_hash == _hash(token)))
    ).scalar_one_or_none()
    if row is not None:
        row.revoked = True


def _recovery_hash(code: str) -> str:
    return hashlib.sha256(("recover:" + code.strip().upper()).encode("utf-8")).hexdigest()


async def generate_recovery(session: AsyncSession, player_id: str) -> str:
    code = "RJ-" + secrets.token_hex(6).upper()
    player = await session.get(models.Player, player_id)
    if player is None:
        raise ValueError("NO_PLAYER")
    player.recovery_hash = _recovery_hash(code)
    player.recovery_created_at = models.utcnow()
    await session.flush()
    return code


async def recover(session: AsyncSession, code: str, ttl_days: int = 30) -> Tuple[str, models.Player]:
    player = (
        await session.execute(select(models.Player).where(models.Player.recovery_hash == _recovery_hash(code)))
    ).scalar_one_or_none()
    if player is None:
        raise ValueError("BAD_CODE")
    token, _ = await create_session(session, player.id, user_agent="recovery", ttl_days=ttl_days)
    return token, player
