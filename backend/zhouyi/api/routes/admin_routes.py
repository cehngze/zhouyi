"""管理后台 API 路由（仅 admin / super_admin 可访问）"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from typing import Optional

from zhouyi.features.admin import admin_dashboard
from zhouyi.auth.authentication import get_current_user
from zhouyi.auth.models import User
from zhouyi.auth.permissions import permission_checker

router = APIRouter(tags=["admin"])


class RoleUpdateRequest(BaseModel):
    permission_level: str


class PricingUpdateRequest(BaseModel):
    price: float = 0
    is_free: bool = True


class AnnouncementRequest(BaseModel):
    title: str
    content: str = ""
    announce_type: str = "notice"
    priority: int = 0
    is_active: int = 1


class FamousRequest(BaseModel):
    name: str
    gender: str = ""
    birth_date: str = ""
    birth_place: str = ""
    school: str = ""
    notes: str = ""


class TopicUpdateRequest(BaseModel):
    name: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[int] = None


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """管理接口鉴权依赖：非管理员一律 403"""
    if not permission_checker.is_admin(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限",
        )
    return current_user


def require_super_admin(current_user: User = Depends(get_current_user)) -> User:
    """总管理员鉴权依赖：仅 super_admin"""
    if not permission_checker.is_super_admin(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要超级管理员权限",
        )
    return current_user


@router.get("/admin/stats/users")
def get_user_stats(_: User = Depends(require_admin)):
    """用户数据统计"""
    return admin_dashboard.get_user_stats()


@router.get("/admin/stats/engines")
def get_engine_usage(_: User = Depends(require_admin)):
    """引擎使用频率统计"""
    return admin_dashboard.get_engine_usage_stats()


@router.get("/admin/stats/payments")
def get_payment_stats(_: User = Depends(require_admin)):
    """付费转化率统计"""
    return admin_dashboard.get_payment_stats()


@router.get("/admin/users")
def list_users(
    keyword: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    _: User = Depends(require_admin),
):
    """用户列表（分页 + 搜索）"""
    return admin_dashboard.list_users(keyword=keyword, limit=limit, offset=offset)


@router.put("/admin/users/{user_id}/role")
def update_user_role(
    user_id: int,
    request: RoleUpdateRequest,
    current_user: User = Depends(require_super_admin),
):
    """调整用户权限等级（仅超级管理员）"""
    result = admin_dashboard.set_user_role(
        actor_id=current_user.id,
        target_id=user_id,
        new_level=request.permission_level,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "调整失败"))
    return result


# ============================================
# 课堂定价（普通管理员 + 超级管理员）
# ============================================

@router.get("/admin/pricing")
def list_pricing(_: User = Depends(require_admin)):
    """课堂定价列表"""
    return {"pricing": admin_dashboard.list_pricing()}


@router.put("/admin/pricing/{engine_id}")
def update_pricing(
    engine_id: str,
    request: PricingUpdateRequest,
    current_user: User = Depends(require_admin),
):
    """修改课堂定价 / 免费付费状态"""
    result = admin_dashboard.update_pricing(
        engine_id, request.price, request.is_free, current_user.username,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "更新失败"))
    return result


# ============================================
# 内容管理：广场公告（普通管理员 + 超级管理员）
# ============================================

@router.get("/admin/content/announcements")
def list_announcements(_: User = Depends(require_admin)):
    return {"announcements": admin_dashboard.list_announcements()}


@router.post("/admin/content/announcements")
def create_announcement(
    request: AnnouncementRequest,
    _: User = Depends(require_admin),
):
    result = admin_dashboard.create_announcement(
        request.title, request.content, request.announce_type,
        request.priority, request.is_active,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "创建失败"))
    return result


@router.put("/admin/content/announcements/{aid}")
def update_announcement(
    aid: int,
    request: AnnouncementRequest,
    _: User = Depends(require_admin),
):
    result = admin_dashboard.update_announcement(
        aid,
        title=request.title,
        content=request.content,
        announce_type=request.announce_type,
        priority=request.priority,
        is_active=request.is_active,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "更新失败"))
    return result


@router.delete("/admin/content/announcements/{aid}")
def delete_announcement(aid: int, _: User = Depends(require_admin)):
    if not admin_dashboard.delete_announcement(aid):
        raise HTTPException(status_code=404, detail="公告不存在")
    return {"message": "删除成功"}


# ============================================
# 内容管理：名人库（普通管理员 + 超级管理员）
# ============================================

@router.get("/admin/content/famous")
def list_famous(_: User = Depends(require_admin)):
    return {"famous": admin_dashboard.list_famous_admin()}


@router.post("/admin/content/famous")
def create_famous(
    request: FamousRequest,
    _: User = Depends(require_admin),
):
    result = admin_dashboard.create_famous(
        request.name, request.gender, request.birth_date,
        request.birth_place, request.school, request.notes,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "创建失败"))
    return result


@router.put("/admin/content/famous/{fid}")
def update_famous(
    fid: int,
    request: FamousRequest,
    _: User = Depends(require_admin),
):
    result = admin_dashboard.update_famous(
        fid,
        name=request.name,
        gender=request.gender,
        birth_date=request.birth_date,
        birth_place=request.birth_place,
        school=request.school,
        notes=request.notes,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "更新失败"))
    return result


@router.delete("/admin/content/famous/{fid}")
def delete_famous(fid: int, _: User = Depends(require_admin)):
    if not admin_dashboard.delete_famous(fid):
        raise HTTPException(status_code=404, detail="名人档案不存在")
    return {"message": "删除成功"}


# ============================================
# 内容管理：广场话题（普通管理员 + 超级管理员）
# ============================================

@router.get("/admin/content/topics")
def list_topics(_: User = Depends(require_admin)):
    return {"topics": admin_dashboard.list_topics_admin()}


@router.put("/admin/content/topics/{topic_code}")
def update_topic(
    topic_code: str,
    request: TopicUpdateRequest,
    _: User = Depends(require_admin),
):
    result = admin_dashboard.update_topic(
        topic_code,
        topic_name=request.name,
        topic_icon=request.icon,
        description=request.description,
        sort_order=request.sort_order,
        is_active=request.is_active,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "更新失败"))
    return result
