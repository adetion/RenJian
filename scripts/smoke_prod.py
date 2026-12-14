#!/usr/bin/env python3
"""生产冒烟：登录后检查核心读接口。

默认**不会**自动转世；测试角色死亡时跳过需要角色的接口并明确标注。
只有显式 SMOKE_REBIRTH=1 才先转世再检查。


用法：
    SMOKE_IDENTIFIER=... SMOKE_PASSWORD=... python3 scripts/smoke_prod.py
"""
from __future__ import annotations

import os
import sys

import httpx

BASE = os.environ.get("RENJIAN_BASE", "https://renjian.wop.cc")
ENDPOINTS = [
    "/healthz",
    "/v1/world/cluster",
    "/v1/world/great-event",
    "/v1/world/great-event/leaderboard",
    "/v1/world/announcements?limit=5",
    "/v1/life/story",
    "/v1/world/districts",
    "/v1/codex/tang_changan",
    "/v1/family/lifecycle",
    "/v1/clan",
    "/v1/world/map",
    "/v1/society",
    "/v1/chronicle/entries?scope=realm&limit=5",
]


def main() -> int:
    ident = os.environ.get("SMOKE_IDENTIFIER", "")
    password = os.environ.get("SMOKE_PASSWORD", "")
    failures = []
    with httpx.Client(base_url=BASE, timeout=30) as c:
        r = c.get("/healthz")
        print("healthz", r.status_code, r.json().get("version"))
        if r.status_code != 200:
            failures.append("healthz")
        if ident and password:
            r = c.post("/v1/auth/login", json={"identifier": ident, "password": password})
            print("login", r.status_code)
            if r.status_code != 200:
                print(r.text[:200])
                return 1
            h = {"Authorization": "Bearer " + r.json()["token"]}
            character_alive = True
            try:
                life = c.get("/v1/life", headers=h)
                if life.status_code == 200 and not life.json().get("alive", True):
                    character_alive = False
                    print("[skip] test character is dead; no character endpoints")
                    if os.environ.get("SMOKE_REBIRTH") == "1":
                        rb = c.post("/v1/life/rebirth", json={"locale": "zh"}, headers=h)
                        print("rebirth", rb.status_code)
                        character_alive = rb.status_code == 200
            except Exception as exc:
                print("[warn] could not check life state:", exc)
        else:
            character_alive = False
            h = {}
            print("[skip] login (no SMOKE_IDENTIFIER/SMOKE_PASSWORD)")
        for path in ENDPOINTS[1:]:
            if not character_alive and path not in ("/v1/world/cluster", "/v1/world/announcements?limit=5"):
                print("SKIP character dead", path)
                continue
            try:
                resp = c.get(path, headers=h)
                ok = resp.status_code == 200
                print(("OK  " if ok else "FAIL"), resp.status_code, path, "{} bytes".format(len(resp.content)))
                if not ok:
                    failures.append(path)
            except Exception as exc:
                print("FAIL", path, exc)
                failures.append(path)
    if failures:
        print("FAILURES:", failures)
        return 1
    print("smoke ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
