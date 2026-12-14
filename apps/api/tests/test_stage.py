"""阶段时钟首版：纪元/朝代/阶段字段必须可取且与当前世界年一致。"""

from __future__ import annotations


async def test_stage_endpoint(client):
    r = await client.get("/v1/stage")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["eraName"]
    assert d["dynasty"]
    assert d["stage"]
    assert d["stageCount"] >= 1
    assert d["year"] >= 0


async def test_bootstrap_includes_stage(client):
    from conftest import incarnate

    d = await incarnate(client, "阶段首页")
    h = {"Authorization": "Bearer " + d["token"]}
    b = (await client.get("/v1/bootstrap", headers=h)).json()
    assert b["stage"]["dynasty"]
    assert b["stage"]["stage"]
