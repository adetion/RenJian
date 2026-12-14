"""英文版：UI 数据接口不得回退为中文标签。"""

from __future__ import annotations

from conftest import auth_headers


async def test_english_books_payload(client):
    headers = await auth_headers(client, "英文册")
    en = {**headers, "Accept-Language": "en"}
    fam = await client.get("/v1/books/family", headers=en)
    assert fam.status_code == 200
    lin = fam.json()["lineage"]
    assert lin["zongNameEn"] and lin["zongNameEn"].endswith("Clan")
    assert lin["familyNameEn"] and lin["familyNameEn"].endswith("Branch")
    relations = {m["relation"] for m in lin["members"]}
    assert "Me" in relations and {"Father", "Mother"} & relations
    assert all(not any("\u4e00" <= ch <= "\u9fff" for ch in m["nameEn"]) for m in lin["members"])

    bag = (await client.get("/v1/books/bag", headers=en)).json()
    assert bag["location"]["name"].isascii()
    assert bag["note"].isascii()

    chronicle = (await client.get("/v1/books/chronicle", headers=en)).json()
    if chronicle["entries"]:
        assert "Year" in chronicle["entries"][0]["label"]


async def test_name_romanization():
    from jiazu_api.i18n import name_en

    assert name_en("卫宁") == "Wei Ning"
    assert name_en("") == ""


def test_english_leak_counter():
    from jiazu_api.narrative.narrator import _cjk_count

    assert _cjk_count("The rain fell.") == 0
    assert _cjk_count("雨落下来") >= 4
