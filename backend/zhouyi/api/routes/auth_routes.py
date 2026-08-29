"""认证 API 路由

接口清单：
  POST /auth/register       注册
  POST /auth/login          登录（返回 access_token + refresh_token）
  POST /auth/refresh        刷新 access_token
  GET  /auth/me             获取当前用户信息（需登录）
  PUT  /auth/profile        更新个人资料（邮箱/手机号）
  PUT  /auth/password       修改密码
  GET  /auth/permissions    获取当前用户权限矩阵
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel
from typing import Optional
import re

from zhouyi.auth.authentication import auth_service, get_current_user
from zhouyi.auth.models import User, PermissionLevel, PERMISSION_MATRIX
from zhouyi.auth.permissions import permission_checker
from zhouyi.utils.rate_limit import auth_limiter, client_ip

router = APIRouter(tags=["auth"])

# 弱密码黑名单（常见口令）
_WEAK_PASSWORDS = {
    "123456", "12345678", "123456789", "password", "passwd", "admin",
    "admin123", "root", "qwerty", "abc123", "111111", "zhouyi", "000000",
}


def _check_password_strength(pw: str) -> None:
    """密码强度校验：≥8 位，且同时含字母与数字，并排除常见弱口令。"""
    if len(pw) < 8:
        raise HTTPException(status_code=400, detail="密码至少 8 位")
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        raise HTTPException(status_code=400, detail="密码需同时包含字母和数字")
    if pw.lower() in _WEAK_PASSWORDS:
        raise HTTPException(status_code=400, detail="密码过于常见，请更换")


class RegisterRequest(BaseModel):
    username: str
    password: str
    email: Optional[str] = None
    phone: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class UpdateProfileRequest(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


def _user_to_dict(user: User) -> dict:
    """User → 前端友好 dict"""
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "phone": user.phone,
        "permission_level": user.permission_level.value,
        "subscription_expires": user.subscription_expires,
        "purchased_engines": user.purchased_engines,
    }


@router.post("/auth/register")
def register(request: RegisterRequest, req: Request):
    """用户注册"""
    ip = client_ip(req)
    if not auth_limiter.allow(f"register:{ip}"):
        retry = int(auth_limiter.retry_after(f"register:{ip}"))
        raise HTTPException(
            status_code=429,
            detail=f"操作过于频繁，请 {retry} 秒后再试",
            headers={"Retry-After": str(retry)},
        )
    if len(request.username) < 2:
        raise HTTPException(status_code=400, detail="用户名至少 2 个字符")
    _check_password_strength(request.password)
    user = auth_service.register(
        username=request.username,
        password=request.password,
        email=request.email,
        phone=request.phone,
    )
    if not user:
        raise HTTPException(status_code=400, detail="注册失败，用户名/邮箱/手机号已存在")
    return {"message": "注册成功", "user_id": user.id}


@router.post("/auth/login")
def login(request: LoginRequest, req: Request):
    """用户登录"""
    ip = client_ip(req)
    if not auth_limiter.allow(f"login:{ip}"):
        retry = int(auth_limiter.retry_after(f"login:{ip}"))
        raise HTTPException(
            status_code=429,
            detail=f"登录失败次数过多，请 {retry} 秒后再试",
            headers={"Retry-After": str(retry)},
        )
    result = auth_service.login(request.username, request.password)
    if not result:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return {
        "access_token": result["access_token"],
        "refresh_token": result["refresh_token"],
        "token_type": "bearer",
        "user": _user_to_dict(result["user"]),
    }


@router.post("/auth/refresh")
def refresh_token(request: RefreshRequest):
    """用 refresh_token 换取新的 access_token（refresh token 轮换）"""
    result = auth_service.refresh_access_token(request.refresh_token)
    if not result:
        raise HTTPException(status_code=401, detail="刷新令牌无效或已过期")
    return result


@router.post("/auth/logout")
def logout(request: RefreshRequest):
    """退出登录：吊销当前 refresh token"""
    ok = auth_service.revoke_refresh_token(request.refresh_token)
    if not ok:
        raise HTTPException(status_code=401, detail="刷新令牌无效或已过期")
    return {"message": "已退出登录"}


@router.get("/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return _user_to_dict(current_user)


@router.put("/auth/profile")
def update_profile(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
):
    """更新个人资料（邮箱/手机号）"""
    updated = auth_service.update_profile(
        user_id=current_user.id,
        email=request.email,
        phone=request.phone,
    )
    if not updated:
        raise HTTPException(status_code=400, detail="更新失败，邮箱/手机号可能已被占用")
    return {"message": "更新成功", "user": _user_to_dict(updated)}


@router.put("/auth/password")
def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
):
    """修改密码"""
    _check_password_strength(request.new_password)
    ok = auth_service.change_password(
        user_id=current_user.id,
        old_password=request.old_password,
        new_password=request.new_password,
    )
    if not ok:
        raise HTTPException(status_code=400, detail="旧密码错误")
    return {"message": "密码修改成功"}


@router.get("/auth/permissions")
def get_permissions(current_user: User = Depends(get_current_user)):
    """获取当前用户的权限矩阵"""
    perms = PERMISSION_MATRIX.get(current_user.permission_level, {})
    level_label = {
        PermissionLevel.FREE: "免费用户",
        PermissionLevel.PAID: "付费会员",
        PermissionLevel.MASTER: "命理师",
        PermissionLevel.ADMIN: "管理员",
        PermissionLevel.SUPER_ADMIN: "超级管理员",
    }
    return {
        "permission_level": current_user.permission_level.value,
        "level_label": level_label.get(current_user.permission_level, "未知"),
        "permissions": perms,
        "interpretation_level": permission_checker.get_interpretation_level(current_user),
        "subscription_expires": current_user.subscription_expires,
        "purchased_engines": current_user.purchased_engines,
    }
