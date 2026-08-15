"""引擎相关 Schema"""

from pydantic import BaseModel
from typing import Any, Optional


class CastRequest(BaseModel):
    """排盘请求"""
    engine_id: str
    input_data: dict
    question_type: str = ""
    permission_level: str = "free"


class EngineInfo(BaseModel):
    """引擎信息"""
    id: str
    name: str
    priority: str
    input_schema: dict


class CastResponse(BaseModel):
    """排盘响应"""
    engine_id: str
    engine_name: str
    result: dict
    chart: dict
    report: dict
