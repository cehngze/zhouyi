"""付费 API 路由

MVP 阶段为模拟支付：直接记账并更新权限，未接入真实支付网关。
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from zhouyi.auth.authentication import get_current_user
from zhouyi.auth.models import User
from zhouyi.auth.payment import payment_manager

router = APIRouter(tags=["payments"])


class SubscribeRequest(BaseModel):
    plan: str


class PurchaseRequest(BaseModel):
    engine_id: str


@router.get("/payments/plans")
def get_plans():
    """订阅方案与板块价格目录"""
    return payment_manager.get_plans()


@router.get("/payments/status")
def get_status(current_user: User = Depends(get_current_user)):
    """当前用户订阅与已购状态"""
    return {
        "subscription": payment_manager.check_subscription_status(current_user.id),
        "purchased_engines": payment_manager.get_purchased_engines(current_user.id),
        "subscription_expires": current_user.subscription_expires,
        "permission_level": current_user.permission_level.value,
    }


@router.post("/payments/subscribe")
def subscribe(
    request: SubscribeRequest,
    current_user: User = Depends(get_current_user),
):
    """订阅（模拟支付）"""
    result = payment_manager.subscribe(current_user.id, request.plan)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "订阅失败"))
    return result


@router.post("/payments/purchase")
def purchase(
    request: PurchaseRequest,
    current_user: User = Depends(get_current_user),
):
    """购买术数板块学习内容（模拟支付）"""
    result = payment_manager.purchase_engine_learning(current_user.id, request.engine_id)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "购买失败"))
    return result
