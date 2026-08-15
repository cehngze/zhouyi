"""记录管理 API 路由（排盘记录）

支持：
- 列表查询（可按引擎/档案筛选）
- 保存记录（可关联档案 customer_id）
- 删除记录
- 搜索记录
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Optional

from zhouyi.features.records import record_manager
from zhouyi.auth.authentication import get_optional_user
from zhouyi.auth.models import User

router = APIRouter(tags=["records"])

# 演示用户 ID（与 profile_routes 一致）
DEMO_USER_ID = 0


class SaveRecordRequest(BaseModel):
    engine_type: str
    input_data: dict
    result_data: Optional[dict] = None
    analysis_data: Optional[dict] = None
    report_data: Optional[dict] = None
    question: str = ""
    tags: str = ""
    customer_id: Optional[int] = None
    is_public: bool = False


class SetPublicRequest(BaseModel):
    is_public: bool


@router.get("/records")
def list_records(
    engine_type: Optional[str] = Query(None),
    customer_id: Optional[int] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """获取排盘记录列表（可按引擎/档案筛选）"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    records = record_manager.list_records(
        user_id, engine_type, customer_id=customer_id, limit=limit, offset=offset
    )
    return {"records": records, "total": len(records)}


@router.get("/records/public")
def list_public_records(
    engine_type: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0),
):
    """云案例公开列表（无需登录）"""
    records = record_manager.list_public(
        engine_type=engine_type, keyword=keyword, limit=limit, offset=offset,
    )
    return {"records": records, "total": len(records)}


@router.get("/records/search")
def search_records(
    keyword: str = Query(""),
    engine_type: Optional[str] = Query(None),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """搜索排盘记录（须在 /records/{record_id} 之前注册）"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    records = record_manager.search(user_id, keyword, engine_type)
    return {"records": records, "total": len(records)}


@router.post("/records")
def save_record(
    request: SaveRecordRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """保存排盘记录"""
    if not request.engine_type:
        raise HTTPException(status_code=400, detail="引擎类型不能为空")
    user_id = current_user.id if current_user else DEMO_USER_ID
    record_id = record_manager.save(
        user_id=user_id,
        engine_type=request.engine_type,
        input_data=request.input_data,
        result_data=request.result_data,
        analysis_data=request.analysis_data,
        report_data=request.report_data,
        question=request.question,
        tags=request.tags,
        customer_id=request.customer_id,
        is_public=1 if request.is_public else 0,
    )
    if record_id <= 0:
        raise HTTPException(status_code=500, detail="保存记录失败")
    return {"message": "保存成功", "record_id": record_id}


@router.delete("/records/{record_id}")
def delete_record(
    record_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """删除排盘记录"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    success = record_manager.delete(record_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="记录不存在或无权删除")
    return {"message": "删除成功"}


@router.put("/records/{record_id}/public")
def set_record_public(
    record_id: int,
    request: SetPublicRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """分享 / 取消分享排盘记录（仅作者本人）"""
    if current_user is None:
        raise HTTPException(status_code=401, detail="请先登录")
    success = record_manager.set_public(
        record_id, current_user.id, request.is_public,
    )
    if not success:
        raise HTTPException(status_code=404, detail="记录不存在或无权操作")
    return {"message": "已分享到云案例" if request.is_public else "已取消分享"}
