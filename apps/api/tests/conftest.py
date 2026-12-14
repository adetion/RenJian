"""pytest 夹具：临时 SQLite 库 + ASGI 客户端（不依赖 uvicorn / 网络）。

关键点：
- 必须在 import 应用前设置 MOCK_LLM=1、清空 DEEPSEEK_API_KEY（离线可跑）。
- 每个测试独立临时库（function scope），避免 pytest-asyncio 的事件循环与连接池串台。
- 不走 ASGI lifespan，改为显式 ``db.init_db()``（含身份种子 + 默认卷）。
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path
from typing import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

ROOT = Path(__file__).resolve().parents[4]
for path in (ROOT / "packages" / "kernel", ROOT / "apps" / "api"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

# 环境必须在 import jiazu_api.config 之前就位
os.environ["MOCK_LLM"] = "1"
os.environ.pop("DEEPSEEK_API_KEY", None)
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DB_AUTO_CREATE", "1")


def _pg_test_url() -> str:
    """TEST_DATABASE_URL 指向 maintenance 库（如 postgres）；每个测试建独立库。"""
    return os.environ.get("TEST_DATABASE_URL", "").strip()


def _create_pg_database(base_url: str) -> tuple:
    import psycopg
    from sqlalchemy.engine import make_url

    name = "jiazu_t_" + uuid.uuid4().hex[:12]
    url = make_url(base_url)
    with psycopg.connect(base_url, autocommit=True) as conn:
        conn.execute('CREATE DATABASE "{}"'.format(name))
    test_url = str(url.set(database=name).set(drivername="postgresql+psycopg"))
    return name, test_url


def _drop_pg_database(base_url: str, name: str) -> None:
    import psycopg

    with psycopg.connect(base_url, autocommit=True) as conn:
        conn.execute('DROP DATABASE IF EXISTS "{}" WITH (FORCE)'.format(name))


@pytest_asyncio.fixture()
async def app_db(tmp_path: Path) -> AsyncIterator[object]:
    """临时库 + 已灌种子的 FastAPI app（SQLite 默认；TEST_DATABASE_URL 时用真 PG）。"""
    from jiazu_api import db

    pg_base = _pg_test_url()
    pg_name = None
    if pg_base:
        pg_name, url = _create_pg_database(pg_base)
    else:
        url = "sqlite+aiosqlite:///{}".format(tmp_path / "test.db")
    await db.configure_engine(url)
    await db.init_db()

    from jiazu_api.config import settings
    # 默认测试不让 1% 随机历史出生干扰普通用例；历史用例会显式 monkeypatch 为 1.0。
    settings.historical_birth_rate = 0.0
    # 旧用例以「可转世」为前提；一命一史模式由专门用例显式开启。
    settings.season_mode = False
    settings.season_one_life = False
    from jiazu_api.main import app

    try:
        yield app
    finally:
        await db.dispose_engine()
        if pg_base and pg_name:
            _drop_pg_database(pg_base, pg_name)


@pytest_asyncio.fixture()
async def client(app_db: object) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app_db)  # type: ignore[arg-type]
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture()
async def session(app_db: object) -> AsyncIterator[object]:
    """直连会话（仓储层测试用）。"""
    from jiazu_api import db

    factory = db.get_session_factory()
    async with factory() as s:
        yield s


# ---------------------------------------------------------------------------
# 便捷函数（测试内复用）
# ---------------------------------------------------------------------------


async def incarnate(
    client: AsyncClient, name: str = "测试者", locale: str = "zh", age: float | None = None,
    location_id: str = "li_feng", gender: str | None = None,
) -> dict:
    body = {"player_name": name, "device": "phone", "locale": locale}
    if gender:
        body["gender"] = gender
    resp = await client.post("/v1/incarnate", json=body)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    if age is not None or location_id:
        from jiazu_api import db, models

        factory = db.get_session_factory()
        async with factory() as session:
            char = await session.get(models.Character, data["character"]["characterId"])
            assert char is not None
            # 测试夹具默认把角色放回丰里，避免随机籍贯让双人互动测试分处两地。
            if location_id:
                char.location_id = location_id
                if char.household_id:
                    household = await session.get(models.Household, char.household_id)
                    if household is not None:
                        household.location_id = location_id
                    parents = list((await session.execute(
                        __import__("sqlalchemy").select(models.Character)
                        .where(models.Character.household_id == char.household_id)
                        .where(models.Character.id != char.id)
                    )).scalars().all())
                    for p in parents:
                        p.location_id = location_id
            if age is not None:
                char.age_gy = float(age)
                # 同步人生时钟锚点，避免后续 ensure_current_age 把它当成旧角色重置
                char.life_anchor_age_gy = float(age)
                char.life_anchor_real_ts = models.utcnow()
            await session.commit()
        if age is not None:
            data["character"]["ageGy"] = float(age)
        data["character"]["locationId"] = location_id
    return data


async def auth_headers(client: AsyncClient, name: str = "测试者") -> dict:
    data = await incarnate(client, name=name)
    return {"Authorization": "Bearer " + data["token"]}


async def adult_headers(client: AsyncClient, name: str = "测试者", age: float = 20.0,
                        gender: str | None = None) -> dict:
    """测试用：降生时直接把角色年龄调到成年（婚配/生育/分家等 P1 行为的前置条件）。"""
    data = await incarnate(client, name=name, age=age, gender=gender)
    return {"Authorization": "Bearer " + data["token"]}


@pytest.fixture()
def anyio_backend() -> str:  # 兼容保留（当前用 asyncio 模式）
    return "asyncio"
