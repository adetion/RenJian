"""API 端到端测试（httpx AsyncClient + 临时 SQLite，MOCK 叙事）。

覆盖：healthz / 401 / incarnate / bootstrap / character / 四本册子 /
command(SSE) / encounters / board / letters / chronicle / volumes。
"""

from __future__ import annotations

import json

import pytest
from httpx import AsyncClient

from conftest import adult_headers, auth_headers, incarnate

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------------------
# 基础
# ---------------------------------------------------------------------------


async def test_healthz(client: AsyncClient) -> None:
    resp = await client.get("/healthz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["db"] == "ok"
    assert body["mockLlm"] is True


async def test_auth_required(client: AsyncClient) -> None:
    for headers in ({}, {"Authorization": "Bearer nope"}, {"Authorization": "Bearer dev-"}):
        resp = await client.get("/v1/bootstrap", headers=headers)
        assert resp.status_code == 401, (headers, resp.text)


async def test_bad_prefix_rejected(client: AsyncClient) -> None:
    resp = await client.get("/v1/bootstrap", headers={"Authorization": "Bearer p_demo"})
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# 降生 / 首屏
# ---------------------------------------------------------------------------


async def test_incarnate_returns_character_and_token(client: AsyncClient) -> None:
    data = await incarnate(client, name="姬某")
    assert data["token"].startswith("rjs_")
    char = data["character"]
    assert char["lifeState"] == "alive"
    assert char["isFirstLife"] is True
    assert char["name"]
    ident = data["identity"]
    assert ident["surname"] in {"姬", "姜", "妫", "姒", "嬴", "妘", "妊", "风", "子", "芈", "曹", "任"}
    assert ident["homeTown"]
    assert ident["sourceRef"]


async def test_two_incarnations_get_distinct_identities(client: AsyncClient) -> None:
    a = await incarnate(client, name="甲")
    b = await incarnate(client, name="乙")
    assert a["identity"]["identityId"] != b["identity"]["identityId"]
    assert a["playerId"] != b["playerId"]


async def test_bootstrap_with_token(client: AsyncClient) -> None:
    headers = await auth_headers(client)
    resp = await client.get("/v1/bootstrap", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["character"] is not None
    clock = body["worldClock"]
    assert clock["rateWorldGdPerHour"] > 1.0
    assert clock["rateSceneGdPerHour"] == pytest.approx(1.0)
    assert body["volume"]["volumeId"]
    assert body["ui"]["lang"] == "zh"
    assert set(body["books"]) == {"family", "relations", "chronicle", "memory"}


async def test_bootstrap_without_character_is_null(client: AsyncClient) -> None:
    # p_demo 由种子灌入，但没有角色
    resp = await client.get("/v1/bootstrap", headers={"Authorization": "Bearer dev-p_demo"})
    assert resp.status_code == 200
    assert resp.json()["character"] is None


# ---------------------------------------------------------------------------
# 角色 / 册子
# ---------------------------------------------------------------------------


async def test_character_and_books(client: AsyncClient) -> None:
    headers = await auth_headers(client)
    resp = await client.get("/v1/character", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["character"]["characterId"]

    for book in ("family", "relations", "chronicle", "memory"):
        r = await client.get("/v1/books/" + book, headers=headers)
        assert r.status_code == 200, book
        assert r.json()["book"] == book

    bad = await client.get("/v1/books/nope", headers=headers)
    assert bad.status_code == 404


async def test_character_before_incarnate_409(client: AsyncClient) -> None:
    resp = await client.get("/v1/character", headers={"Authorization": "Bearer dev-p_demo"})
    assert resp.status_code == 409
    assert "降生" in resp.json()["error"]["message"]


# ---------------------------------------------------------------------------
# 指令 SSE
# ---------------------------------------------------------------------------


async def test_command_sse_mock(client: AsyncClient) -> None:
    headers = await auth_headers(client)
    resp = await client.post(
        "/v1/command",
        json={"text": "看", "locale": "zh", "viewport_width": 390},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"].startswith("text/event-stream")
    text = resp.text
    assert "event: open" in text
    assert "event: done" in text
    assert "data: {" in text

    # 至少一帧可解析为 SceneBlock，且带 scene_id / body
    payloads = []
    for chunk in text.split("\n\n"):
        for line in chunk.splitlines():
            if line.startswith("data: "):
                payloads.append(json.loads(line[len("data: "):]))
    assert payloads
    block = payloads[1] if len(payloads) > 1 else payloads[0]
    assert block.get("scene_id")
    assert block.get("body")

    # 移动端预算（09.4.5）：单场景传输 ≤ 8KB
    for payload in payloads:
        assert len(json.dumps(payload, ensure_ascii=False).encode("utf-8")) <= 8192


async def test_command_english_locale(client: AsyncClient) -> None:
    headers = await auth_headers(client, name="Tester")
    resp = await client.post(
        "/v1/command", json={"text": "look", "locale": "en", "viewport_width": 390}, headers=headers
    )
    assert resp.status_code == 200
    assert "event: done" in resp.text


async def test_command_requires_auth(client: AsyncClient) -> None:
    resp = await client.post("/v1/command", json={"text": "看"})
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# 社交：偶遇 / 榜文 / 信匣
# ---------------------------------------------------------------------------


async def test_encounters_and_approach(client: AsyncClient) -> None:
    headers = await adult_headers(client)
    resp = await client.get("/v1/encounters", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] >= 1
    first = body["encounters"][0]
    assert first["canApproach"] is True

    r2 = await client.post("/v1/encounters/{}/approach".format(first["strangerId"]), headers=headers)
    assert r2.status_code == 200, r2.text
    out = r2.json()
    assert out["sceneId"]
    assert out["blocks"]
    # 选定对象必须进入叙事：NPC 用卡片标签，真实玩家用其姓名。
    first_text = "".join(
        str(p.get("text", "")) for b in out["blocks"] for p in (b.get("body") or [])
    )
    focus_name = first.get("displayName") or first.get("label") or ""
    if focus_name:
        assert focus_name in first_text, (focus_name, first_text)


async def test_board_post_and_list(client: AsyncClient) -> None:
    headers = await adult_headers(client)
    created = await client.post(
        "/v1/board", json={"text": "寻一头耕牛，走失于丰里东。", "tags": ["寻物"]}, headers=headers
    )
    assert created.status_code == 201, created.text
    post = created.json()
    assert post["postId"]

    listed = await client.get("/v1/board", headers=headers)
    assert listed.status_code == 200
    ids = [p["postId"] for p in listed.json()["posts"]]
    assert post["postId"] in ids


async def test_letters_send_and_inbox(client: AsyncClient) -> None:
    headers = await adult_headers(client)
    # 旧的公开信行为保留（无收件人 = 公开信）；私信必须有同世真实玩家。
    public = await client.post("/v1/letters", json={"body": "丰里明日施粥。"}, headers=headers)
    assert public.status_code == 201, public.text
    inbox = await client.get("/v1/letters", headers=headers)
    assert inbox.status_code == 200
    assert any(x["letterId"] == public.json()["letterId"] for x in inbox.json()["letters"])
    # 不存在的私信目标必须明确失败，不能静默变成公开信。
    sent = await client.post(
        "/v1/letters", json={"body": "母亲安好。儿在镐京，粟价渐平。", "to_character_id": "ch_someone"},
        headers=headers,
    )
    assert sent.status_code == 404, sent.text


# ---------------------------------------------------------------------------
# 史册 / 卷
# ---------------------------------------------------------------------------


async def test_chronicle_and_volumes(client: AsyncClient) -> None:
    headers = await auth_headers(client)
    r = await client.get("/v1/chronicle", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["eventCount"] >= 1  # 至少 incarnated 事件
    assert body["events"][0]["type"] == "character.incarnated"

    v = await client.get("/v1/volumes", headers=headers)
    assert v.status_code == 200
    vols = v.json()
    assert vols["current"]["volumeId"] == "vol_0001"
    assert len(vols["volumes"]) >= 2


async def test_social_block_receipt(client: AsyncClient) -> None:
    """拉黑接口：P0 回执（曾因 204 + body 导致 FastAPI import 期断言失败）。"""
    headers = await auth_headers(client)
    resp = await client.post("/v1/social/block?stranger_id=npc_feng_0", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["ok"] is True
    assert body["blocked"] == "npc_feng_0"
    assert body["byCharacterId"]
