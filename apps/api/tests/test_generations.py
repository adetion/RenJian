"""P1.5 家族传三代：时间跳帧时 NPC 子女自动婚育，家谱出现媳/婿/孙辈。"""

from __future__ import annotations

from conftest import adult_headers


async def test_family_reaches_three_generations(client):
    # 成年后仍有随机死亡；换一个新角色重试，避免小概率「跳帧中身故」造成 flake
    lin = None
    for attempt in range(3):
        headers = await adult_headers(client, "三代{}".format(attempt))
        assert (await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)).status_code == 200
        child = await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
        assert child.status_code == 200
        resp = await client.post("/v1/life/skip", json={"years": 22, "locale": "zh"}, headers=headers)
        assert resp.status_code == 200, resp.text
        if resp.json().get("alive") is False:
            continue
        lin = (await client.get("/v1/books/family", headers=headers)).json()["lineage"]
        break
    assert lin is not None, "三次尝试均在跳帧中身故"
    rels = [m["relation"] for m in lin["members"]]
    assert "子" in rels or "女" in rels, rels
    assert "媳" in rels or "婿" in rels, rels
    assert "孙" in rels or "孙女" in rels, rels
    # 至少三代同户：我（0 代）＋子女（1 代）＋孙辈（2 代）
    gens = {m["relation"] for m in lin["members"]}
    assert gens & {"子", "女"} and gens & {"孙", "孙女"}


async def test_simulate_generation_idempotent(client):
    headers = await adult_headers(client, "再跳")
    await client.post("/v1/family/marry", json={"locale": "zh"}, headers=headers)
    await client.post("/v1/family/child", json={"locale": "zh"}, headers=headers)
    await client.post("/v1/life/skip", json={"years": 22, "locale": "zh"}, headers=headers)
    a = (await client.get("/v1/books/family", headers=headers)).json()["lineage"]["members"]
    # 再跳一小段不应重复疯狂生育（当前最小实现每次最多 6 胎/户；这里只校验不崩）
    await client.post("/v1/life/skip", json={"years": 2, "locale": "zh"}, headers=headers)
    b = (await client.get("/v1/books/family", headers=headers)).json()["lineage"]["members"]
    assert len(b) >= len(a)
