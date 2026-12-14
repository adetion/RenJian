"""FastAPI 应用入口。

- 组装 CORS / 路由 / 统一错误体 / request_id
- 启动时 ``init_db()``（开发期 create_all + 种子）
- MVP 鉴权：``Authorization: Bearer dev-<player_id>``（见 routes/__init__.py）
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import db as db_module
from .config import settings
from .versioning import version as current_version
from .routes import api_router

logger = logging.getLogger("jiazu_api")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


class JZError(Exception):
    """业务错误（错误码 JZ-*，见 docs/16 §6.5）。"""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _error_body(request: Request, code: str, message: str) -> dict:
    return {
        "error": {"code": code, "message": message},
        "requestId": getattr(request.state, "request_id", ""),
    }


def create_app() -> FastAPI:
    app = FastAPI(
        title="《人间》API",
        version=current_version(),
        description="文字 MUD · 全自动历史人生模拟（P0 服务端）",
        docs_url="/docs" if settings.app_env != "prod" else None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-Id", "X-Worker-Pid"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next: Callable[[Request], Any]) -> Any:
        rid = request.headers.get("X-Request-Id") or uuid.uuid4().hex[:16]
        request.state.request_id = rid
        started = time.time()
        try:
            response = await call_next(request)
        except Exception:  # 未捕获异常也要带 request_id 与耗时日志
            logger.exception("unhandled error rid=%s path=%s", rid, request.url.path)
            raise
        elapsed_ms = int((time.time() - started) * 1000)
        response.headers["X-Request-Id"] = rid
        response.headers["X-Worker-Pid"] = str(__import__("os").getpid())
        if elapsed_ms > 800:
            logger.warning("slow request %sms rid=%s path=%s", elapsed_ms, rid, request.url.path)
        return response

    @app.exception_handler(JZError)
    async def _jz_error(request: Request, exc: JZError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(request, exc.code, exc.message),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(request, "JZ-{}".format(exc.status_code), str(exc.detail)),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_body(request, "JZ-422", "请求参数不合法"),
        )

    @app.on_event("startup")
    async def _startup() -> None:
        await db_module.init_db()
        from . import realtime

        await realtime.start(settings.redis_url)
        if settings.app_env == "prod":
            try:
                from . import openworld
                made = await openworld.prewarm_region_states()
                logger.info("openworld region states prewarmed: %s", made)
            except Exception:
                logger.exception("openworld region state prewarm failed")
        logger.info(
            "api started env=%s db=%s mock_llm=%s",
            settings.app_env,
            "mysql" if settings.is_mysql else ("postgresql" if settings.is_postgres else "sqlite"),
            settings.use_mock_llm,
        )

    @app.on_event("shutdown")
    async def _shutdown() -> None:
        from . import realtime

        await realtime.stop()
        await db_module.dispose_engine()

    app.include_router(api_router)

    @app.get("/")
    async def root() -> dict:
        return {
            "app": settings.app_name,
            "version": current_version(),
            "docs": "/docs",
            "healthz": "/healthz",
            "endpoints": [
                "GET /v1/bootstrap",
                "POST /v1/incarnate",
                "GET /v1/character",
                "GET /v1/books/{family|relations|chronicle|memory}",
                "POST /v1/command (SSE)",
                "GET /v1/encounters",
                "POST /v1/encounters/{id}/approach",
                "GET|POST /v1/board",
                "GET|POST /v1/letters",
                "GET /v1/chronicle",
                "GET /v1/volumes",
            ],
        }

    return app


app = create_app()

__all__ = ["app", "create_app", "JZError"]
