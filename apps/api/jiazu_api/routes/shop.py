"""商店/预售/兑换/管理确认。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, shop
from ..config import settings
from . import current_player, current_player_id, get_db, require_any_character

router = APIRouter(tags=["shop"])


class OrderIn(BaseModel):
    sku: str = Field(min_length=1, max_length=32)
    contact: str = Field(default="", max_length=160)


class RedeemIn(BaseModel):
    code: str = Field(min_length=4, max_length=64)


@router.get("/v1/shop")
async def get_shop(
    player: models.Player = Depends(current_player),
    session: AsyncSession = Depends(get_db),
) -> dict:
    owned = await shop.entitlements(session, player.id)
    return {
        "products": list(shop.PRODUCTS.values()),
        "entitlements": owned,
        "supportContact": settings.support_contact,
        "note": "不卖数值、不卖时间、不卖身份；支付前请确认退款与未成年人政策。",
    }


@router.get("/v1/shop/entitlements")
async def get_entitlements(
    player_id: str = Depends(current_player_id),
    session: AsyncSession = Depends(get_db),
) -> dict:
    return {"entitlements": await shop.entitlements(session, player_id)}


@router.post("/v1/shop/orders")
async def create_order(
    body: OrderIn,
    player: models.Player = Depends(current_player),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await shop.create_order(session, player, body.sku, body.contact)
    except ValueError as exc:
        mapping = {"NO_PRODUCT": "没有这件商品。", "SOLD_OUT": "此档已售罄。"}
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mapping.get(str(exc), "无法下单"))
    await session.commit()
    return data


@router.post("/v1/shop/redeem")
async def redeem(
    body: RedeemIn,
    player: models.Player = Depends(current_player),
    session: AsyncSession = Depends(get_db),
) -> dict:
    try:
        data = await shop.redeem(session, player, body.code)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="兑换码无效或已用完。")
    await session.commit()
    data["entitlements"] = await shop.entitlements(session, player.id)
    return data


class CodeIn(BaseModel):
    sku: str = Field(min_length=1, max_length=32)
    max_uses: int = Field(default=1, ge=1, le=1000)


@router.post("/v1/admin/shop/codes")
async def create_code(
    body: CodeIn,
    x_admin_token: Optional[str] = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="管理员 token 无效")
    if body.sku not in shop.PRODUCTS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="未知商品")
    import secrets as _secrets
    from .. import models as _models
    from ..repositories import new_id as _new_id
    from ..shop import _hash

    code = "RJ-" + _secrets.token_urlsafe(9).upper().replace("-", "").replace("_", "")[:12]
    session.add(_models.RedeemCode(
        id=_new_id("rc"), code_hash=_hash(code), sku=body.sku,
        max_uses=body.max_uses,
    ))
    await session.commit()
    return {"code": code, "sku": body.sku, "maxUses": body.max_uses}


@router.post("/v1/shop/orders/{order_id}/confirm")
async def confirm(
    order_id: str,
    x_admin_token: Optional[str] = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="管理员 token 无效")
    try:
        order = await shop.confirm_order(session, order_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="订单不存在")
    await session.commit()
    return {"orderId": order.id, "status": order.status}
