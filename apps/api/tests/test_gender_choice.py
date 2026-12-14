"""出生性别自主选择：所选性别必须落到角色与身份。"""

from __future__ import annotations

import pytest
from conftest import auth_headers


@pytest.mark.parametrize("gender", ["male", "female"])
async def test_incarnate_respects_selected_gender(client, gender):
    resp = await client.post(
        "/v1/incarnate",
        json={"player_name": "性别" + gender, "device": "phone", "locale": "en", "gender": gender},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["character"]["gender"] == gender
    assert data["identity"]["gender"] == gender


async def test_rebirth_accepts_gender(client):
    headers = await auth_headers(client, "转世性别")
    # 推演至死（首世之护下 60 年通常死亡）
    r = await client.post("/v1/life/skip", json={"years": 60, "locale": "zh"}, headers=headers)
    assert r.status_code == 200
    if r.json().get("alive"):
        return
    r = await client.post("/v1/life/rebirth", json={"locale": "en", "gender": "female"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["character"]["gender"] == "female"
