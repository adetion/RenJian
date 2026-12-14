"""家谱/关系/行囊/宿忆的深度字段与接口。"""

from __future__ import annotations

from conftest import adult_headers


async def test_family_tree_and_relation_groups(client):
    headers = await adult_headers(client, "谱系")
    fam = (await client.get("/v1/books/family", headers=headers)).json()
    assert "tree" in fam
    assert any(k in fam["tree"] for k in ("ancestors", "descendants", "siblings"))
    rel = (await client.get("/v1/books/relations", headers=headers)).json()
    assert "groups" in rel
    assert "kin" in rel
    kin = [k for k in rel["kin"] if k.get("characterId")]
    if kin:
        detail = (await client.get(f"/v1/relations/{kin[0]['characterId']}", headers=headers)).json()
        assert detail["target"]["characterId"] == kin[0]["characterId"]


async def test_bag_item_depth_and_detail(client):
    headers = await adult_headers(client, "行囊深")
    bag = (await client.get("/v1/books/bag", headers=headers)).json()
    rows = bag["itemRows"]
    assert rows
    item = rows[0]
    assert "provenance" in item and "condition" in item
    detail = (await client.get(f"/v1/items/{item['itemId']}", headers=headers)).json()
    assert detail["item"]["itemId"] == item["itemId"]


async def test_memory_lives_and_seal(client):
    headers = await adult_headers(client, "宿忆深")
    data = (await client.get("/v1/books/memory", headers=headers)).json()
    assert data["lives"]
    mems = data.get("thisLife") or data.get("pastLife") or data.get("innate") or []
    if mems:
        mid = mems[0]["memoryId"]
        r = await client.post(f"/v1/memory/{mid}/seal", json={"sealed": True, "locale": "zh"}, headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["sealState"] == "sealed"


def test_repair_mojibake():
    from jiazu_api.textfix import repair_mojibake

    bad = "å®¶ä¸­æœ€åŽä¸€ç‚¹çŽ°é’±"
    assert repair_mojibake(bad) == "家中最后一点现钱"
    assert repair_mojibake("正常中文") == "正常中文"
