"""商业化最小闭环：商品、订单、权益、兑换码。

不伪造支付：没有支付链接时只创建 pending 订单并给出人工联系方式；
有 payment link 时返回外部支付链接；管理员确认后才授予权益。
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .config import settings
from .repositories import new_id

PRODUCTS = {
    "founder": {
        "sku": "founder", "name": "开卷者", "nameEn": "Founder",
        "priceCents": 6800, "limit": 1000,
        "entitlements": [{"kind": "founder", "value": {"badge": "开卷者"}}, {"kind": "tickets", "value": {"count": 3}}],
        "description": "署名、族徽、3 张轮回券、宿忆全录装帧版；不卖数值。",
    },
    "patron": {
        "sku": "patron", "name": "守卷人", "nameEn": "Patron",
        "priceCents": 19800, "limit": 300,
        "entitlements": [{"kind": "founder", "value": {"badge": "守卷人"}}, {"kind": "subscription", "value": {"days": 180}}, {"kind": "tickets", "value": {"count": 6}}, {"kind": "archive", "value": {}}],
        "description": "开卷者全部 + 半年订阅 + 家史馆精装档。",
    },
    "support_month": {
        "sku": "support_month", "name": "养家 · 一月", "nameEn": "Support · 1 month",
        "priceCents": 3900, "limit": 0,
        "entitlements": [{"kind": "subscription", "value": {"days": 30}}],
        "description": "支持服务器与创作；不卖数值/时间/身份。",
    },
    "ticket_5": {
        "sku": "ticket_5", "name": "轮回券 ×5", "nameEn": "Tickets ×5",
        "priceCents": 2500, "limit": 0,
        "entitlements": [{"kind": "tickets", "value": {"count": 5}}],
        "description": "用于择世设定与记忆保留等仪式性选择。",
    },
    "archive": {
        "sku": "archive", "name": "宿忆装帧版", "nameEn": "Memory archive",
        "priceCents": 1200, "limit": 0,
        "entitlements": [{"kind": "archive", "value": {}}],
        "description": "可打印/分享的一生档案。",
    },
}


def _hash(code: str) -> str:
    return hashlib.sha256(code.strip().upper().encode("utf-8")).hexdigest()


async def entitlements(session: AsyncSession, player_id: str) -> List[Dict[str, Any]]:
    rows = list(
        (
            await session.execute(
                select(models.Entitlement).where(
                    models.Entitlement.player_id == player_id,
                    models.Entitlement.active.is_(True),
                ).order_by(models.Entitlement.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [{"kind": r.kind, "value": dict(r.value or {}), "endsAt": r.ends_at.isoformat() if r.ends_at else None} for r in rows]


def _grant_from_spec(session: AsyncSession, player_id: str, spec: Dict[str, Any], order_id: Optional[str] = None) -> models.Entitlement:
    days = int((spec.get("value") or {}).get("days") or 0)
    ends = models.utcnow() + timedelta(days=days) if days else None
    row = models.Entitlement(
        id=new_id("en"), player_id=player_id, kind=str(spec["kind"]),
        value=dict(spec.get("value") or {}), ends_at=ends, source_order_id=order_id,
    )
    session.add(row)
    return row


async def grant(session: AsyncSession, player_id: str, sku: str, order_id: Optional[str] = None) -> List[models.Entitlement]:
    product = PRODUCTS.get(sku)
    if product is None:
        raise ValueError("NO_PRODUCT")
    return [_grant_from_spec(session, player_id, e, order_id) for e in product["entitlements"]]


async def create_order(session: AsyncSession, player: models.Player, sku: str, contact: str = "") -> Dict[str, Any]:
    product = PRODUCTS.get(sku)
    if product is None:
        raise ValueError("NO_PRODUCT")
    if product.get("limit"):
        used = (
            await session.execute(
                select(func.count()).select_from(models.Entitlement).where(
                    models.Entitlement.kind == "founder"
                )
            )
        ).scalar_one()
        if int(used) >= int(product["limit"]):
            raise ValueError("SOLD_OUT")
    order = models.ShopOrder(
        id=new_id("od"), player_id=player.id, sku=sku,
        amount_cents=int(product["priceCents"]), contact=contact[:160],
        provider="manual", status="pending",
        meta={"name": product["name"], "entitlements": product["entitlements"]},
    )
    session.add(order)
    await session.flush()
    link = ""
    if sku == "founder":
        link = settings.payment_link_founder
    elif sku == "patron":
        link = settings.payment_link_patron
    return {
        "orderId": order.id, "sku": sku, "amountCents": order.amount_cents,
        "status": "pending", "paymentLink": link,
        "instructions": (
            "请在浏览器打开支付链接完成支付；备注订单号 {}。支付后由运营确认发放。".format(order.id)
            if link else
            "当前为人工预售：请通过 {} 联系运营，报订单号 {}；确认后发放权益。".format(settings.support_contact, order.id)
        ),
    }


async def confirm_order(session: AsyncSession, order_id: str, payment_ref: str = "") -> models.ShopOrder:
    order = await session.get(models.ShopOrder, order_id)
    if order is None:
        raise ValueError("NO_ORDER")
    if order.status == "paid":
        return order
    order.status = "paid"
    order.paid_at = models.utcnow()
    order.payment_ref = payment_ref[:128]
    await grant(session, order.player_id, order.sku, order.id)
    await session.flush()
    return order


async def redeem(session: AsyncSession, player: models.Player, code: str) -> Dict[str, Any]:
    row = (
        await session.execute(select(models.RedeemCode).where(models.RedeemCode.code_hash == _hash(code)))
    ).scalar_one_or_none()
    if row is None or not row.active or row.used_count >= row.max_uses:
        raise ValueError("BAD_CODE")
    row.used_count += 1
    await grant(session, player.id, row.sku, None)
    await session.flush()
    return {"sku": row.sku, "used": row.used_count, "maxUses": row.max_uses}
