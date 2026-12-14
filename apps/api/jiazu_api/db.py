"""数据库层：SQLAlchemy 2.0 async engine / session / init_db。

- 开发：SQLite（aiosqlite），启动 ``create_all``。
- 生产：当前 MySQL 5.7（aiomysql）；备用 PostgreSQL 18（psycopg3）。
  DDL 由 ``create_all`` / 对应迁移脚本负责，``create_all`` 只在 ``DB_AUTO_CREATE=1`` 时执行。
- 测试：``configure_engine(url)`` 可切换临时库，切库后必须重新 ``init_db()``。
"""

from __future__ import annotations

from typing import AsyncIterator, Optional

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from .config import settings

# 模块级单例（进程内）；测试通过 configure_engine 覆盖
_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker] = None


def _make_engine(url: str) -> AsyncEngine:
    kwargs = {"echo": settings.db_echo, "future": True}
    if url.startswith("sqlite"):
        # aiosqlite 单文件；poolclass 默认即可（内建 AsyncAdaptedQueuePool 不适用于 sqlite）
        kwargs["connect_args"] = {"timeout": 30}
    else:
        kwargs["pool_pre_ping"] = not url.startswith("mysql")
        kwargs["pool_size"] = max(1, int(settings.db_pool_size))
        kwargs["max_overflow"] = max(0, int(settings.db_max_overflow))
        kwargs["pool_timeout"] = float(settings.db_pool_timeout)
        kwargs["pool_recycle"] = int(settings.db_pool_recycle)
        if url.startswith("mysql"):
            kwargs["connect_args"] = {"charset": "utf8mb4"}
    return create_async_engine(url, **kwargs)


def _install_sqlite_pragmas(engine: AsyncEngine) -> None:
    """SQLite 默认不启用外键；测试里需要 FK 行为与 PG 一致。"""

    @event.listens_for(engine.sync_engine, "connect")
    def _set_pragma(dbapi_conn, _record):  # noqa: ANN001 - SQLAlchemy 回调
        cur = dbapi_conn.cursor()
        try:
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA journal_mode=WAL")
        finally:
            cur.close()


def get_engine() -> AsyncEngine:
    global _engine, _session_factory
    if _engine is None:
        _engine = _make_engine(settings.database_url)
        if settings.database_url.startswith("sqlite"):
            _install_sqlite_pragmas(_engine)
        _session_factory = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    return _engine


def get_session_factory() -> async_sessionmaker:
    if _session_factory is None:
        get_engine()
    assert _session_factory is not None
    return _session_factory


async def configure_engine(url: str, *, echo: bool = False) -> AsyncEngine:
    """测试/多环境用：切换数据库并在必要时重建连接池。"""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = create_async_engine(
        url,
        echo=echo,
        future=True,
        connect_args={"timeout": 30} if url.startswith("sqlite") else {},
    )
    if url.startswith("sqlite"):
        _install_sqlite_pragmas(_engine)
    _session_factory = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    return _engine


async def dispose_engine() -> None:
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI 依赖：每请求一个会话；异常不吞、提交由 repo/路由负责。"""
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def init_db(*, create_tables: Optional[bool] = None) -> None:
    """建表（开发/测试）+ 灌入西周身份种子与默认卷，幂等可重复调用。"""
    # 延迟 import，避免 models -> db -> models 循环
    from . import models  # noqa: F401  (注册 metadata)
    from . import worldclock
    from .seed import ensure_seed_data

    engine = get_engine()
    do_create = settings.db_auto_create if create_tables is None else create_tables
    if do_create:
        async with engine.begin() as conn:
            await conn.run_sync(models.Base.metadata.create_all)
            if settings.is_mysql:
                # MySQL 5.7 不支持 partial unique index：
                # 用 generated column + unique 实现「同一身份至多一条活认领」。
                from sqlalchemy import text as _sql_text

                try:
                    await conn.execute(_sql_text("ALTER TABLE claims ADD INDEX ix_claims_identity (identity_id)"))
                except Exception:
                    pass
                try:
                    await conn.execute(_sql_text("ALTER TABLE claims DROP INDEX uq_claims_identity_live"))
                except Exception:
                    pass
                try:
                    await conn.execute(_sql_text(
                        "ALTER TABLE claims ADD COLUMN live_identity_id VARCHAR(32) "
                        "GENERATED ALWAYS AS (CASE WHEN state IN ('reserved','active') THEN identity_id ELSE NULL END) STORED"
                    ))
                except Exception:
                    pass
                try:
                    await conn.execute(_sql_text(
                        "CREATE UNIQUE INDEX uq_claims_live_mysql ON claims (live_identity_id)"
                    ))
                except Exception:
                    pass
    factory = get_session_factory()
    async with factory() as session:
        await ensure_seed_data(session)
        # 世界钟：首次创建，之后装载（重启不归零）
        ws = await session.get(models.WorldState, "world")
        if ws is None:
            ws = models.WorldState(
                id="world",
                base_game_seconds=worldclock.OPENING_GAME_SECONDS,
                base_real_ts=worldclock.utcnow(),
                clock_generation=1,
                volume_id="vol_0001",
            )
            session.add(ws)
        worldclock.configure(
            ws.base_game_seconds,
            ws.base_real_ts,
            generation=ws.clock_generation,
            volume_id=ws.volume_id,
        )
        await session.commit()
