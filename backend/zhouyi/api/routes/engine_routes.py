"""
术数引擎 API 路由
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional

from zhouyi.engines.registry import engine_registry
from zhouyi.auth.authentication import auth_service, get_current_user, get_optional_user
from zhouyi.auth.permissions import permission_checker
from zhouyi.auth.models import User, PermissionLevel

router = APIRouter(tags=["engines"])


class CastRequest(BaseModel):
    engine_id: str
    input_data: dict
    question_type: str = ""
    permission_level: Optional[str] = None  # 已废弃：改为从 token 读取


@router.get("/engines")
def list_engines():
    """列出所有可用引擎"""
    engines = []
    for eid, engine in engine_registry.engines.items():
        engines.append({
            "id": engine.id,
            "name": engine.name,
            "priority": engine.priority,
            "input_schema": engine.get_input_schema(),
        })
    return {"engines": engines}


@router.get("/engines/{engine_id}")
def get_engine(engine_id: str):
    """获取引擎详情"""
    engine = engine_registry.get(engine_id)
    if not engine:
        raise HTTPException(status_code=404, detail=f"引擎不存在: {engine_id}")
    return {
        "id": engine.id,
        "name": engine.name,
        "priority": engine.priority,
        "input_schema": engine.get_input_schema(),
    }


@router.post("/engines/{engine_id}/cast")
def cast(
    engine_id: str,
    request: CastRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """排盘 + 分析 + 解读

    权限从 JWT token 读取（已登录用户），未登录则为 free（演示模式）。
    客户端传入的 permission_level 字段已废弃，仅用于向后兼容。
    """
    engine = engine_registry.get(engine_id)
    if not engine:
        raise HTTPException(status_code=404, detail=f"引擎不存在: {engine_id}")

    # 从 token 用户获取权限等级，未登录则 free
    perm_level = current_user.permission_level.value if current_user else "free"

    try:
        result = engine.run(
            input_data=request.input_data,
            permission_level=perm_level,
            question_type=request.question_type,
        )
    except ValueError as exc:
        if engine_id != 'ziwei':
            raise
        raise HTTPException(status_code=422, detail='ZIWEI_INVALID_INPUT') from exc
    except RuntimeError as exc:
        if engine_id != 'ziwei':
            raise
        raise HTTPException(status_code=503, detail='ZIWEI_SERVICE_UNAVAILABLE') from exc
    return result
