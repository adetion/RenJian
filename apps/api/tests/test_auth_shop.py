"""安全会话与商业化最小闭环。"""

from __future__ import annotations

from conftest import incarnate


async def test_dev_token_can_upgrade_to_session(client):
    data = await incarnate(client, "升级")
    old = {"Authorization": "Bearer " + data["token"]}
    r = await client.post("/v1/auth/upgrade", headers=old)
    assert r.status_code == 200, r.text
    new_token = r.json()["token"]
    assert new_token.startswith("rjs_")
    h = {"Authorization": "Bearer " + new_token}
    assert (await client.get("/v1/auth/session", headers=h)).status_code == 200
    # 新 token 可正常访问
    assert (await client.get("/v1/life", headers=h)).status_code == 200


async def test_shop_order_and_admin_redeem_code(client):
    from jiazu_api.config import settings

    data = await incarnate(client, "支持者")
    h = {"Authorization": "Bearer " + data["token"]}
    shop = (await client.get("/v1/shop", headers=h)).json()
    assert any(p["sku"] == "founder" for p in shop["products"])
    order = await client.post("/v1/shop/orders", json={"sku": "founder"}, headers=h)
    assert order.status_code == 200, order.text
    assert order.json()["status"] == "pending"
    code = await client.post(
        "/v1/admin/shop/codes",
        json={"sku": "founder", "max_uses": 1},
        headers={**h, "X-Admin-Token": settings.admin_token},
    )
    assert code.status_code == 200, code.text
    redeem = await client.post("/v1/shop/redeem", json={"code": code.json()["code"]}, headers=h)
    assert redeem.status_code == 200, redeem.text
    owned = (await client.get("/v1/shop/entitlements", headers=h)).json()["entitlements"]
    assert any(e["kind"] == "founder" for e in owned)


async def test_analytics_event_is_accepted(client):
    data = await incarnate(client, "埋点")
    h = {"Authorization": "Bearer " + data["token"]}
    r = await client.post("/v1/analytics/event", json={"name": "incarnate", "props": {"x": 1}}, headers=h)
    assert r.status_code == 200, r.text


async def test_recovery_code_returns_new_session(client):
    data = await incarnate(client, "找回")
    h = {"Authorization": "Bearer " + data["token"]}
    gen = await client.post("/v1/auth/recovery/generate", headers=h)
    assert gen.status_code == 200, gen.text
    code = gen.json()["code"]
    use = await client.post("/v1/auth/recovery/use", json={"code": code})
    assert use.status_code == 200, use.text
    token = use.json()["token"]
    assert token.startswith("rjs_")
    h2 = {"Authorization": "Bearer " + token}
    assert (await client.get("/v1/life", headers=h2)).status_code == 200
