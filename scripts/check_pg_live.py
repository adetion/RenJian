#!/usr/bin/env python3
"""真库演练：用 pgserver 起一个真实 PostgreSQL，跑 001_init.sql + 应用冒烟。

说明：pgserver 当前内置 PostgreSQL 15.5（可执行文件跨平台自带）；生产目标是
PostgreSQL 18，DDL 的 PG18 语法已由 scripts/check_pg_ddl.py（sqlglot）静态校验。
本脚本验证的是「迁移 SQL 真能建库 + SQLAlchemy/psycopg 在真 PG 上跑通」。

    .venv/bin/python scripts/check_pg_live.py
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "apps/api/migrations/001_init.sql"


def prepare_database():
    """优先用 PG_LIVE_URL 指定真实实例（为其新建独立库）；否则回退内嵌 pgserver。"""
    external = os.environ.get("PG_LIVE_URL", "").strip()
    if external:
        import uuid

        import psycopg
        from sqlalchemy.engine import make_url

        name = "jiazu_live_" + uuid.uuid4().hex[:10]
        url = make_url(external)
        with psycopg.connect(external, autocommit=True) as conn:
            conn.execute('CREATE DATABASE "{}"'.format(name))
        test_url = str(url.set(database=name))
        return None, test_url, (external, name)
    import pgserver

    data_dir = tempfile.mkdtemp(prefix="jiazu-pg-")
    server = pgserver.get_server(data_dir)
    return server, server.get_uri(), None


async def main() -> int:
    try:
        import pgserver  # noqa: F401
        import psycopg
    except ImportError:
        print("[skip] 需要 pgserver + psycopg：pip install pgserver 'psycopg[binary]'")
        return 0

    server, uri, external_cleanup = prepare_database()
    try:
        version = ""
        with psycopg.connect(uri, autocommit=True) as conn:
            version = conn.execute("select version();").fetchone()[0]
            conn.execute(MIGRATION.read_text(encoding="utf-8"))
            tables = [
                r[0]
                for r in conn.execute(
                    "select tablename from pg_tables where schemaname='public' order by tablename;"
                ).fetchall()
            ]
        print("[pg] {}".format(version.split(" on ")[0]))
        assert len(tables) == 26, (len(tables), tables)
        print("[pg] 迁移建表 {} 张：{}".format(len(tables), ", ".join(tables[:6]) + " ..."))

        sa_url = uri.replace("postgresql://", "postgresql+psycopg://", 1)
        sys.path.insert(0, str(ROOT / "packages/kernel"))
        sys.path.insert(0, str(ROOT / "apps/api"))
        os.environ["DATABASE_URL"] = sa_url
        from jiazu_api import db

        await db.configure_engine(sa_url)
        await db.init_db(create_tables=False)

        import httpx
        from jiazu_api.main import app

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://pg") as c:
            d = (await c.post("/v1/incarnate", json={"player_name": "真库", "device": "phone", "locale": "zh"})).json()
            assert d.get("token"), d
            h = {"Authorization": "Bearer " + d["token"]}
            for path in ("/v1/life", "/v1/books/family", "/v1/family/estate", "/v1/family/alliances"):
                r = await c.get(path, headers=h)
                assert r.status_code == 200, (path, r.text)
            r = await c.post("/v1/family/marry", headers=h, json={"locale": "zh"})
            assert r.status_code == 200, r.text
            r = await c.post("/v1/family/child", headers=h, json={"locale": "zh"})
            assert r.status_code == 200, r.text
            r = await c.post(
                "/v1/command",
                headers={**h, "Accept": "text/event-stream"},
                json={"text": "看", "locale": "zh", "viewport_width": 390},
            )
            assert r.status_code == 200 and "event: done" in r.text, r.text[:300]
            frames = [ln for ln in r.text.splitlines() if ln.startswith("data: {")]
            assert frames and json.loads(frames[-1][len("data: "):]).get("blocks"), r.text[:300]
        await db.dispose_engine()
        print("[ok] 真 PostgreSQL 上：迁移 + 降生/家谱/联姻/生育/场景 SSE 全部通过")
        # --- 更深的多人/家族/世界流程 ---
        import httpx as _httpx
        from jiazu_api.main import app as _app

        transport2 = _httpx.ASGITransport(app=_app)
        async with _httpx.AsyncClient(transport=transport2, base_url="http://pg") as c:
            d1 = (await c.post("/v1/incarnate", json={"player_name": "真库甲", "device": "phone", "locale": "zh"})).json()
            d2 = (await c.post("/v1/incarnate", json={"player_name": "真库乙", "device": "phone", "locale": "zh"})).json()
            h1 = {"Authorization": "Bearer " + d1["token"]}
            h2 = {"Authorization": "Bearer " + d2["token"]}
            r = await c.post("/v1/scene/sync", headers=h1, json={"title": "真库同席", "kind": "meet"})
            assert r.status_code == 200, r.text
            fid = r.json()["frame"]["frameId"]
            assert (await c.post("/v1/scene/sync/{}/join".format(fid), headers=h2)).status_code == 200
            assert (await c.post("/v1/scene/sync/{}/say".format(fid), headers=h2, json={"text": "真库一句话"})).status_code == 200
            r = await c.post("/v1/scene/sync/{}/say".format(fid), headers=h1, json={"text": "结盟", "action": "ally"})
            assert r.status_code == 200 and r.json()["narration"], r.text
            r = await c.get("/v1/scene/sync/{}/messages".format(fid), headers=h1)
            assert r.status_code == 200 and r.json()["messages"], r.text
            row = (await c.get("/v1/chronicle", headers=h1))
            assert row.status_code == 200, row.text
            row = (await c.get("/v1/volumes", headers=h1))
            assert row.status_code == 200, row.text
            row = await c.post("/v1/volumes/advance", headers={**h1, "X-Admin-Token": "dev-admin"})
            assert row.status_code == 200, row.text
            row = (await c.get("/v1/life", headers=h1))
            assert row.status_code == 200 and row.json()["alive"], row.text
            row = await c.post("/v1/life/skip", headers=h1, json={"years": 60, "locale": "zh"})
            assert row.status_code == 200 and row.json()["alive"] is False, row.text
            assert row.json()["settlement"]["biography"]
            row = await c.post("/v1/life/rebirth", headers=h1, json={"locale": "zh"})
            assert row.status_code == 200, row.text
            row = (await c.get("/v1/books/chronicle", headers=h1))
            assert row.status_code == 200, row.text
        print("[ok] 真库深度流程：同席/结盟/卷推进/死亡结算/转世/史册 全部通过")
    finally:
        if server is not None:
            try:
                server.cleanup()
            except Exception:
                pass
        if external_cleanup is not None:
            try:
                import psycopg

                base, name = external_cleanup
                with psycopg.connect(base, autocommit=True) as conn:
                    conn.execute('DROP DATABASE IF EXISTS "{}" WITH (FORCE)'.format(name))
            except Exception:
                pass
    print("\nPG LIVE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
