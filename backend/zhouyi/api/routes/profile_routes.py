"""人物档案 API 路由（档案管理中心）

对应前端首页的「档案列表」/「名人库」/「云案例」
- 档案列表：当前用户的档案
- 名人库：内置名人档案（user_id=0）
- 云案例：所有用户的公开档案（暂用 user_id=0 的标记数据）
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Optional

from zhouyi.features.profiles import profile_manager
from zhouyi.auth.authentication import get_optional_user
from zhouyi.auth.models import User

router = APIRouter(tags=["profiles"])

# 演示用户 ID（未启用 JWT 时使用，前端登录后会带 token，后端可解析真实 user_id）
# 用 0 表示未登录演示用户，不关联 users 表
DEMO_USER_ID = 0


class CreateProfileRequest(BaseModel):
    name: str
    gender: str = ""
    birth_date: str = ""
    birth_time: str = ""
    birth_place: str = ""
    contact: str = ""
    notes: str = ""
    tags: str = ""


class UpdateProfileRequest(BaseModel):
    name: Optional[str] = None
    gender: Optional[str] = None
    birth_date: Optional[str] = None
    birth_time: Optional[str] = None
    birth_place: Optional[str] = None
    contact: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[str] = None


@router.get("/profiles")
def list_profiles(
    tag: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """获取档案列表"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    profiles = profile_manager.list_profiles(user_id, tag, limit, offset)
    return {"profiles": profiles, "total": len(profiles)}


@router.get("/profiles/search")
def search_profiles(
    keyword: str = Query(""),
    tag: Optional[str] = Query(None),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """搜索档案（须在 /profiles/{profile_id} 之前注册，避免路径冲突）"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    profiles = profile_manager.search_profiles(user_id, keyword, tag)
    return {"profiles": profiles, "total": len(profiles)}


@router.get("/profiles/famous")
def list_famous(
    keyword: str = Query(""),
    school: str = Query(""),
):
    """名人库（公开共享档案，无需登录）"""
    profiles = profile_manager.list_famous(keyword=keyword, school=school)
    return {"profiles": profiles, "total": len(profiles)}


@router.get("/profiles/{profile_id}")
def get_profile(
    profile_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """获取单个档案"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    profile = profile_manager.get_profile(profile_id, user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="档案不存在或无权查看")
    return profile


@router.post("/profiles")
def create_profile(
    request: CreateProfileRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """创建档案"""
    if not request.name or not request.name.strip():
        raise HTTPException(status_code=400, detail="姓名不能为空")
    user_id = current_user.id if current_user else DEMO_USER_ID
    profile_id = profile_manager.create_profile(
        user_id=user_id,
        name=request.name.strip(),
        gender=request.gender,
        birth_date=request.birth_date,
        birth_time=request.birth_time,
        birth_place=request.birth_place,
        contact=request.contact,
        notes=request.notes,
        tags=request.tags,
    )
    if profile_id <= 0:
        raise HTTPException(status_code=500, detail="创建档案失败")
    return {"message": "创建成功", "profile_id": profile_id}


@router.put("/profiles/{profile_id}")
def update_profile(
    profile_id: int,
    request: UpdateProfileRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """更新档案"""
    data = request.dict(exclude_none=True)
    if not data:
        raise HTTPException(status_code=400, detail="无更新字段")
    user_id = current_user.id if current_user else DEMO_USER_ID
    success = profile_manager.update_profile(profile_id, user_id, **data)
    if not success:
        raise HTTPException(status_code=404, detail="档案不存在或无权修改")
    return {"message": "更新成功"}


@router.delete("/profiles/{profile_id}")
def delete_profile(
    profile_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """删除档案"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    success = profile_manager.delete_profile(profile_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="档案不存在或无权删除")
    return {"message": "删除成功"}
