"""离线不代玩家过日子：归家接口只报告暂停，不生成离线剧情。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from conftest import adult_headers, incarnate


async def test_homecoming_never_simulates_offline_life(client):
    headers = await adult_headers(client, "离线")
    await client.post("/v1/command", json={"text": "看", "locale": "zh"}, headers=headers)
    data = (await client.get("/v1/homecoming", headers=headers)).json()
    assert data["due"] is False
    assert data.get("paused") is True
    assert "替你" in data.get("note", "") or "your behalf" in data.get("note", "")


async def test_homecoming_reports_real_hooks_when_away(client, session):
    from sqlalchemy import select

    from jiazu_api import models

    data = await incarnate(client, "归人", age=20.0)
    headers = {"Authorization": "Bearer " + data["token"]}
    cid = data["character"]["characterId"]
    await client.post("/v1/command", json={"text": "看", "locale": "zh"}, headers=headers)

    now = datetime.now(timezone.utc)
    session.add(models.Omen(id="om_test_return", character_id=cid, text="夜里灯无故自明，像是有人来过。", source="祖灵"))
    last = (
        await session.execute(
            select(models.Scene).where(models.Scene.character_id == cid).order_by(models.Scene.created_at.desc()).limit(1)
        )
    ).scalar_one()
    last.created_at = now - timedelta(hours=5)
    await session.commit()

    out = (await client.get("/v1/homecoming", headers=headers)).json()
    assert out["due"] is True
    assert out["paused"] is True
    assert any(h["kind"] == "omens" for h in out["hooks"])
    assert out["lines"]
