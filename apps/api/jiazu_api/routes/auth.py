"""账号/会话：dev token 过渡升级 + 退出。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
import re
import time
from collections import defaultdict
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .. import accounts as account_mod, auth as auth_mod, models, repositories
from ..config import settings
from . import current_player, get_db

router = APIRouter(tags=["auth"])
_HITS: dict[str, list[float]] = defaultdict(list)


def _allow(ip: str, limit: int = 10, window: float = 60.0) -> bool:
    now = time.time()
    rows = [t for t in _HITS[ip] if now - t < window]
    if len(rows) >= limit:
        _HITS[ip] = rows
        return False
    rows.append(now)
    _HITS[ip] = rows
    return True


class RecoverIn(BaseModel):
    code: str = Field(min_length=6, max_length=64)


class RegisterIn(BaseModel):
    username: str = Field(min_length=6, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    email: Optional[str] = Field(default=None, max_length=160)
    phone: Optional[str] = Field(default=None, max_length=32)
    memory_code: Optional[str] = Field(default=None, max_length=160)
    device: str = Field(default="web", max_length=16)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


class LoginIn(BaseModel):
    identifier: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordIn(BaseModel):
    old_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AuthOut(BaseModel):
    playerId: str
    token: str
    username: str
    recoveryCode: str
    memoryCode: Optional[str] = None
    hasCharacter: bool = False
    expiresAt: Optional[str] = None


class SessionOut(BaseModel):
    playerId: str
    token: str
    expiresAt: Optional[str] = None
    upgraded: bool = False


def _valid_password(password: str) -> bool:
    """不能是纯数字或纯字母：至少同时含一个字母和一个数字。"""
    return bool(re.search(r"[A-Za-z]", password)) and bool(re.search(r"[0-9]", password))


def _raw_token(authorization: Optional[str]) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        return ""
    return authorization.split(" ", 1)[1].strip()


@router.get("/v1/auth/session")
async def get_session(player: models.Player = Depends(current_player)) -> dict:
    return {"playerId": player.id, "name": player.name, "locale": player.locale}


@router.post("/v1/auth/upgrade", response_model=SessionOut)
async def upgrade(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    player: models.Player = Depends(current_player),
    session: AsyncSession = Depends(get_db),
) -> SessionOut:
    """把 dev-<playerId> 换成随机 session；旧 token 仍按过渡配置处理。"""
    raw = _raw_token(authorization)
    if raw and raw.startswith(settings.dev_auth_prefix):
        # 只升级当前玩家自己的 dev token，不允许拿别人的 player_id
        claimed = raw[len(settings.dev_auth_prefix):].strip()
        if claimed != player.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="不能升级他人的 token")
    token, row = await auth_mod.create_session(
        session, player.id, user_agent=request.headers.get("user-agent", ""), ttl_days=settings.session_ttl_days
    )
    await session.commit()
    return SessionOut(
        playerId=player.id,
        token=token,
        expiresAt=row.expires_at.isoformat() if row.expires_at else None,
        upgraded=True,
    )


@router.post("/v1/auth/recovery/generate")
async def generate_recovery(
    player: models.Player = Depends(current_player),
    session: AsyncSession = Depends(get_db),
) -> dict:
    code = await auth_mod.generate_recovery(session, player.id)
    await session.commit()
    return {"code": code, "note": "只显示一次；请抄下。旧恢复码立即失效。"}


@router.post("/v1/auth/recovery/use")
async def use_recovery(body: RecoverIn, session: AsyncSession = Depends(get_db)) -> SessionOut:
    try:
        token, player = await auth_mod.recover(session, body.code)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="恢复码无效。")
    await session.commit()
    return SessionOut(playerId=player.id, token=token, upgraded=False)


@router.post("/v1/auth/register", response_model=AuthOut)
async def register(request: Request, body: RegisterIn, session: AsyncSession = Depends(get_db)) -> AuthOut:
    ip = request.client.host if request.client else "unknown"
    if settings.app_env != "test" and not _allow(ip, limit=6):
        raise HTTPException(status_code=429, detail="注册过于频繁，请稍后再试", headers={"Retry-After": "60"})
    if not _valid_password(body.password):
        raise HTTPException(status_code=400, detail="密码不能是纯数字或纯字母，需同时包含字母和数字")
    username = body.username.strip()
    if not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fa5]{6,32}", username):
        raise HTTPException(status_code=400, detail="账号需 6—32 位，只能中英文、数字、下划线")
    email = (body.email or "").strip() or None
    phone = (body.phone or "").strip() or None
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=400, detail="邮箱格式不正确")
    if phone and not re.fullmatch(r"\+?[0-9]{6,20}", phone):
        raise HTTPException(status_code=400, detail="手机号格式不正确")
    exists = (await session.execute(select(models.PlayerAccount.player_id).where(models.PlayerAccount.username == username))).scalar_one_or_none()
    if exists:
        raise HTTPException(status_code=409, detail="账号已存在")
    if email:
        hit = (await session.execute(select(models.PlayerAccount.player_id).where(models.PlayerAccount.email == email))).scalar_one_or_none()
        if hit:
            raise HTTPException(status_code=409, detail="邮箱已被使用")
    if phone:
        hit = (await session.execute(select(models.PlayerAccount.player_id).where(models.PlayerAccount.phone == phone))).scalar_one_or_none()
        if hit:
            raise HTTPException(status_code=409, detail="手机号已被使用")
    player, soul = await repositories.PlayerRepo(session).create_player(name=username, device=body.device, locale=body.locale)
    account = models.PlayerAccount(
        player_id=player.id, username=username,
        password_hash=account_mod.hash_password(body.password),
        email=email, phone=phone, memory_code=(body.memory_code or "").strip() or None,
    )
    session.add(account)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="账号、邮箱或手机号已被使用")
    recovery = await auth_mod.generate_recovery(session, player.id)
    token, row = await auth_mod.create_session(session, player.id, user_agent=request.headers.get("user-agent", ""), ttl_days=settings.session_ttl_days)
    await session.commit()
    return AuthOut(playerId=player.id, token=token, username=username, recoveryCode=recovery,
                   memoryCode=account.memory_code, hasCharacter=False,
                   expiresAt=row.expires_at.isoformat() if row.expires_at else None)


@router.post("/v1/auth/login", response_model=AuthOut)
async def login(request: Request, body: LoginIn, session: AsyncSession = Depends(get_db)) -> AuthOut:
    ip = request.client.host if request.client else "unknown"
    if settings.app_env != "test" and not _allow(ip, limit=12):
        raise HTTPException(status_code=429, detail="登录过于频繁，请稍后再试", headers={"Retry-After": "60"})
    ident = body.identifier.strip()
    account = (await session.execute(select(models.PlayerAccount).where(or_(
        models.PlayerAccount.username == ident,
        models.PlayerAccount.email == ident,
        models.PlayerAccount.phone == ident,
    )))).scalar_one_or_none()
    if account is None or account.status != "active" or not account_mod.verify_password(body.password, account.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码不正确")
    token, row = await auth_mod.create_session(session, account.player_id, user_agent=request.headers.get("user-agent", ""), ttl_days=settings.session_ttl_days)
    await session.commit()
    has_char = await repositories.CharacterRepo(session).get_by_player(account.player_id) is not None
    return AuthOut(playerId=account.player_id, token=token, username=account.username,
                   recoveryCode="", memoryCode=account.memory_code, hasCharacter=has_char,
                   expiresAt=row.expires_at.isoformat() if row.expires_at else None)


def _mask_memory_code(code: Optional[str]) -> Optional[str]:
    """宿忆码只回首尾各一字掩码：让本人可辨认，但无法被当作凭据复用。"""
    s = str(code or "").strip()
    if not s:
        return None
    if len(s) <= 2:
        return "···"
    return s[:1] + "···" + s[-1:]


@router.get("/v1/auth/hint")
async def hint(request: Request, identifier: str, session: AsyncSession = Depends(get_db)) -> dict:
    ip = request.client.host if request.client else "unknown"
    if settings.app_env != "test" and not _allow(ip, limit=30):
        raise HTTPException(status_code=429, detail="查询过于频繁，请稍后再试", headers={"Retry-After": "60"})
    account = (await session.execute(select(models.PlayerAccount).where(or_(
        models.PlayerAccount.username == identifier,
        models.PlayerAccount.email == identifier,
        models.PlayerAccount.phone == identifier,
    )))).scalar_one_or_none()
    # 防账户枚举：无论是否存在都返回 found=true，不泄露账号是否存在；
    # 宿忆码仅回掩码，避免被用于撞库/社工。
    return {"found": True, "memoryCode": _mask_memory_code(account.memory_code if account else None)}


@router.post("/v1/auth/password")
async def change_password(body: ChangePasswordIn, authorization: Optional[str] = Header(default=None),
                          player: models.Player = Depends(current_player),
                          session: AsyncSession = Depends(get_db)) -> dict:
    if not _valid_password(body.new_password):
        raise HTTPException(status_code=400, detail="密码不能是纯数字或纯字母，需同时包含字母和数字")
    account = await session.get(models.PlayerAccount, player.id)
    if account is None or not account_mod.verify_password(body.old_password, account.password_hash):
        raise HTTPException(status_code=403, detail="旧密码不正确")
    account.password_hash = account_mod.hash_password(body.new_password)
    raw = _raw_token(authorization)
    await auth_mod.revoke_others(session, player.id, raw)
    await session.commit()
    return {"ok": True, "note": "密码已修改；其他设备会话已退出。"}


@router.post("/v1/auth/logout")
async def logout(
    authorization: Optional[str] = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    raw = _raw_token(authorization)
    if raw:
        await auth_mod.revoke(session, raw)
        await session.commit()
    return {"ok": True}
