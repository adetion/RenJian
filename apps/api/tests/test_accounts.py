"""可注册账号：注册、登录、记忆码、恢复码。"""
from __future__ import annotations

from jiazu_api import accounts


def test_password_hash_is_not_plain():
    h = accounts.hash_password("Renjian-2026!")
    assert h.startswith("pbkdf2_sha256$")
    assert "Renjian-2026!" not in h
    assert accounts.verify_password("Renjian-2026!", h)
    assert not accounts.verify_password("wrong", h)


async def test_register_login_hint_and_incarnate(client):
    r = await client.post("/v1/auth/register", json={
        "username": "测试账号甲乙", "password": "Renjian-2026!",
        "email": "account-test@example.com", "phone": "13900001111",
        "memory_code": "旧屋门前的槐树", "device": "web", "locale": "zh",
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["recoveryCode"].startswith("RJ-")
    assert data["memoryCode"] == "旧屋门前的槐树"
    token = data["token"]
    h = {"Authorization": "Bearer " + token}

    assert (await client.get("/v1/auth/session", headers=h)).status_code == 200
    login = await client.post("/v1/auth/login", json={"identifier": "测试账号甲乙", "password": "Renjian-2026!"})
    assert login.status_code == 200
    assert login.json()["hasCharacter"] is False
    hint = await client.get("/v1/auth/hint?identifier=13900001111")
    # 防泄漏：hint 只回掩码，不泄完整宿忆码
    assert hint.json()["found"] is True
    assert hint.json()["memoryCode"] == "旧···树"

    inc = await client.post("/v1/incarnate", json={"gender": "female", "locale": "zh"}, headers=h)
    assert inc.status_code == 201, inc.text
    assert inc.json()["playerId"] == data["playerId"]


async def test_change_password_and_old_password_fails(client):
    r = await client.post("/v1/auth/register", json={
        "username": "改密测试账号", "password": "OldPass-2026!", "device": "web", "locale": "zh",
    })
    assert r.status_code == 200, r.text
    token = r.json()["token"]
    h = {"Authorization": "Bearer " + token}
    changed = await client.post("/v1/auth/password", headers=h, json={
        "old_password": "OldPass-2026!", "new_password": "NewPass-2026!",
    })
    assert changed.status_code == 200, changed.text
    assert (await client.post("/v1/auth/login", json={"identifier": "改密测试账号", "password": "OldPass-2026!"})).status_code == 401
    assert (await client.post("/v1/auth/login", json={"identifier": "改密测试账号", "password": "NewPass-2026!"})).status_code == 200


def test_version_rule_xx_xx_xxx():
    import re
    from jiazu_api.versioning import version

    assert re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{1,3}", version())
    assert version(0, 1, 999) == "0.1.999"
    assert version(0, 99, 1) == "0.99.1"
    for args in ((100, 1, 1), (0, 100, 1), (0, 1, 0), (0, 1, 1000)):
        try:
            version(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(args)


async def test_password_rejects_pure_digits_or_letters(client):
    for pw in ("12345678", "abcdefgh"):
        r = await client.post("/v1/auth/register", json={
            "username": "弱密码测试" + pw[:1], "password": pw, "device": "web", "locale": "zh",
        })
        assert r.status_code == 400, (pw, r.status_code, r.text)
        assert "纯数字" in r.text or "纯字母" in r.text
