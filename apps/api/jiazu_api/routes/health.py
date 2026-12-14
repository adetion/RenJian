"""健康检查：/healthz（无鉴权，供 systemd/nginx/云监控探活）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from . import get_db

router = APIRouter(tags=["system"])

from ..versioning import version as _version

VERSION = _version()


@router.get("/healthz")
async def healthz(session: AsyncSession = Depends(get_db)) -> dict:
    db_status = "ok"
    try:
        await session.execute(text("SELECT 1"))
    except Exception as exc:  # 不抛出：探活要能返回「哪里坏了」
        db_status = "error: {}".format(type(exc).__name__)
    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "app": settings.app_name,
        "version": VERSION,
        "env": settings.app_env,
        "db": db_status,
        "mockLlm": settings.use_mock_llm,
        "backend": "mysql" if settings.is_mysql else ("postgresql" if settings.is_postgres else "sqlite"),
    }


@router.get("/v1/version")
async def version() -> dict:
    """PWA 用：判断是否需要强制更新（08.15 F21）。"""
    return {"app": settings.app_name, "version": VERSION, "env": settings.app_env}
