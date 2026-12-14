"""P0 分享链路：档案/纪元 HTML 与 OG SVG 可访问。"""

from __future__ import annotations

from conftest import incarnate


async def test_share_and_og_for_archive_and_era(client):
    d = await incarnate(client, "分享链路", age=20.0)
    h = {"Authorization": "Bearer " + d["token"]}
    # 推演至死亡，产生公共列传（季节模式关闭，旧测试环境）。
    r = await client.post("/v1/life/skip", json={"years": 90}, headers=h)
    assert r.status_code == 200, r.text
    mine = await client.get("/v1/lives/mine/current", headers=h)
    archive = (mine.json().get("archive") or {})
    assert archive.get("archiveId"), mine.text
    aid = archive["archiveId"]
    for path, kind in (
        (f"/share/archive/{aid}", "text/html"),
        (f"/og/archive/{aid}.svg", "image/svg+xml"),
    ):
        resp = await client.get(path)
        assert resp.status_code == 200, (path, resp.text[:200])
        assert kind in resp.headers.get("content-type", ""), (path, resp.headers.get("content-type"))
    # 纪元分享（测试环境 season_mode=false 时仍可读第一纪元）
    era = await client.get("/v1/season")
    sid = era.json().get("seasonId")
    if sid:
        r2 = await client.get(f"/share/era/{sid}")
        assert r2.status_code == 200, r2.text[:200]
        r3 = await client.get(f"/og/era/{sid}.svg")
        assert r3.status_code == 200, r3.text[:200]
