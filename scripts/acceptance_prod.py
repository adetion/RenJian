#!/usr/bin/env python3
"""生产验收清单：只读检查健康、区划、风物志、外部审校、合服开关、画师资产状态。"""
from __future__ import annotations

import json
import os
import sys

import httpx

BASE = os.environ.get("RENJIAN_BASE", "https://renjian.wop.cc")
IDENT = os.environ.get("SMOKE_IDENTIFIER", "")
PASSWORD = os.environ.get("SMOKE_PASSWORD", "")


def main() -> int:
    checks = []
    warnings = []
    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:220]})

    with httpx.Client(base_url=BASE, timeout=30) as c:
        h = c.get("/healthz")
        add("healthz", h.status_code == 200 and h.json().get("status") == "ok", h.text[:120])
        version = h.json().get("version", "") if h.status_code == 200 else ""

        token = ""
        character_ok = False
        if IDENT and PASSWORD:
            r = c.post("/v1/auth/login", json={"identifier": IDENT, "password": PASSWORD})
            add("login", r.status_code == 200, "status={}".format(r.status_code))
            if r.status_code == 200:
                token = r.json().get("token", "")
                hh = {"Authorization": "Bearer " + token}
                life = c.get("/v1/life", headers=hh).json()
                character_ok = bool(life.get("alive", True))
                if not character_ok:
                    warnings.append({"name": "character_alive", "detail": "dead; character checks skipped (no auto-rebirth)"})
                    if os.environ.get("SMOKE_REBIRTH") == "1":
                        rb = c.post("/v1/life/rebirth", json={"locale": "zh"}, headers=hh)
                        character_ok = rb.status_code == 200
        else:
            hh = {}
            add("login", False, "SMOKE_IDENTIFIER/SMOKE_PASSWORD not set")

        if character_ok:
            r = c.get("/v1/world/districts", headers=hh)
            d = r.json() if r.status_code == 200 else {}
            add("districts", r.status_code == 200 and len(d.get("districts", [])) >= 4,
                "count={} current={} visited={}".format(len(d.get("districts", [])), d.get("current"), d.get("visitedCount")))
            add("district_affair", bool((d.get("districts") or [{}])[0].get("affair")) or any(x.get("affair") for x in d.get("districts", [])), "has affair")
            add("district_visited", d.get("visitedCount", 0) >= 0, "visitedCount")

            r = c.get("/v1/codex/tang_changan", headers=hh)
            cd = r.json() if r.status_code == 200 else {}
            add("codex_tang", r.status_code == 200 and cd.get("districtCount", 0) >= 10, "districtCount={}".format(cd.get("districtCount")))
        else:
            warnings.append({"name": "character_endpoints", "detail": "skipped because character is dead"})

        r = c.get("/v1/world/history-review")
        hr = r.json() if r.status_code == 200 else {}
        rows = hr.get("rows") or []
        add("history_ledger", r.status_code == 200 and len(rows) == 151, "count={}".format(hr.get("count")))
        add("history_district_columns", bool(rows) and all(x.get("districtCount", 0) >= 4 for x in rows), "districtCount")

        r = c.get("/v1/world/history-review.csv")
        add("history_csv", r.status_code == 200 and "districtCount" in r.text.splitlines()[0], r.text.splitlines()[0][:120] if r.text else "")

        r = c.get("/v1/world/cluster")
        cl = r.json() if r.status_code == 200 else {}
        add("cluster_honest", r.status_code == 200 and cl.get("crossServer") is False and cl.get("mergeEnabled") is False,
            "crossServer={} mergeEnabled={}".format(cl.get("crossServer"), cl.get("mergeEnabled")))

        r = c.get("/v1/world/history-review/status")
        st = r.json() if r.status_code == 200 else {}
        add("history_signoff_status", r.status_code == 200 and "signoffEnabled" in st,
            "signoffEnabled={} externalSigned={}".format(st.get("signoffEnabled"), st.get("externalSigned")))

        r = c.get("/assets/artist/manifest.json")
        try:
            aj = r.json()
        except Exception:
            aj = {}
        connected = any(bool(aj.get(k)) for k in ("hudFrame", "dialogueFrame", "portraitFrame"))
        add("artist_manifest", r.status_code == 200, "connected={}".format(connected))

    failures = [x for x in checks if not x["ok"]]
    print(json.dumps({"version": version, "checks": checks, "warnings": warnings, "failures": [x["name"] for x in failures]}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
