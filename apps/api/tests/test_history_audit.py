"""开放世界史源结构审计：关键都邑、年份、邻接、注记覆盖。"""

from __future__ import annotations

from jiazu_api import openworld_map


def test_history_audit_passes_and_has_all_modules():
    report = openworld_map.audit()
    assert report["ok"], report["errors"]
    assert report["modules"] == 20
    assert report["regions"] >= 100
    assert report["sourceNoteCoverage"] >= 0.95
    assert not report["errors"]


async def test_history_audit_endpoint(client):
    r = await client.get("/v1/world/history-audit")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["ok"] is True
    assert data["modules"] == 20


def test_qin_nodes_do_not_import_han_guangyang():
    from jiazu_api import openworld_map
    ji = openworld_map.get_region("qin_ji")
    assert ji is not None
    assert "广阳" not in ji["nameZh"]
    assert "秦灭燕后入秦" in ji["noteZh"]


def test_xuchang_not_marked_as_formal_wei_capital():
    from jiazu_api import openworld_map
    x = openworld_map.get_region("tk_xuchang")
    assert x is not None
    assert x["kind"] != "capital"
    assert "非曹魏正式国都" in x["noteZh"]


def test_terminal_history_review_covers_all_nodes():
    from jiazu_api import openworld_map
    r = openworld_map.review_audit()
    assert r["status"] == "terminal"
    # 复核覆盖全部节点；有争议条目单列为 caveat，不计入「已通过」。
    assert r["reviewedRegions"] + r["caveatedRegions"] == r["totalRegions"] == len(openworld_map.REGIONS)
    assert r["missingCaveatRefs"] == []
    assert r["caveats"] == len(openworld_map.REVIEW_CAVEATS)


def test_era_content_audit_is_complete():
    from jiazu_api import era_audit
    data = era_audit.audit()
    assert data["ok"] is True
    assert data["errors"] == []
    assert data["modules"] == 20
    assert data["tasks"] >= 60
    assert data["seasonEvents"] >= 60
    assert data["communityEvents"] >= 60
    assert data["craftItems"] == 20


def test_history_review_ledger_export_shape():
    from jiazu_api import openworld_map
    rows = openworld_map.review_ledger()
    assert len(rows) == len(openworld_map.REGIONS) == 151
    assert all(r["sourceNote"] and r["noteZh"] for r in rows)
    assert all(r["reviewStatus"] in ("reviewed", "caveat") for r in rows)
    assert all(r.get("districtCount", 0) >= 4 for r in rows)
    assert all(r.get("districtCaveat") for r in rows)


def test_history_review_status_honest():
    from jiazu_api import openworld_map
    a = openworld_map.review_audit()
    # 有争议条目如实标 caveat，不再把「待考」写成「已通过」。
    assert a["reviewedRegions"] == 151 - len(openworld_map.REVIEW_CAVEATS)
    assert a["caveatedRegions"] == len(openworld_map.REVIEW_CAVEATS)
    assert a["reviewedRegions"] + a["caveatedRegions"] == 151
    assert a["status"] == "terminal"
    assert openworld_map.REVIEW_CAVEATS


def test_history_review_packet_shape():
    from jiazu_api import openworld_map
    rows = openworld_map.review_ledger()
    assert len(rows) == 151
    assert rows[0]["reviewStatus"] == "reviewed"
    assert all("caveat" in r for r in rows)


async def test_history_review_signoff_workflow(client):
    from jiazu_api.config import settings

    payload = {"reviewerName": "外部审校员", "reviewerOrg": "独立史学", "notes": "已核对", "caveatsAck": True}
    r = await client.post("/v1/world/history-review/signoff", json=payload)
    assert r.status_code == 503
    old = settings.history_review_token
    settings.history_review_token = "test-review-token"
    try:
        r = await client.post("/v1/world/history-review/signoff", json=payload, headers={"X-History-Review-Token": "test-review-token"})
        assert r.status_code == 200, r.text
        status = (await client.get("/v1/world/history-review/status")).json()
        assert status["externalSigned"] is True
        assert status["signedBy"] == "外部审校员"
    finally:
        settings.history_review_token = old


async def test_history_review_page(client):
    r = await client.get("/history-review")
    assert r.status_code == 200
    assert "外部史学" in r.text
    assert "signoff" in r.text


async def test_history_review_status_reports_signoff_enabled(client):
    d = (await client.get("/v1/world/history-review/status")).json()
    assert "signoffEnabled" in d


async def test_history_review_status_has_signed_detail_fields(client):
    d = (await client.get("/v1/world/history-review/status")).json()
    assert "signedOrg" in d and "signedNotes" in d
