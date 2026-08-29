"""媒体课程 API — 上传 / 管理 / 公开列表"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel

from zhouyi.auth.models import User
from zhouyi.api.routes.admin_routes import require_admin
from zhouyi.features.courses import media_course_manager
from zhouyi.config import UPLOAD_MAX_BYTES

router = APIRouter(tags=["courses"])


class CourseCreateRequest(BaseModel):
    title: str
    course_type: str
    file_url: str
    description: str = ""
    cover_url: Optional[str] = None
    price: float = 0
    is_free: bool = True
    sort_order: int = 0
    parts: list = []


class CourseUpdateRequest(CourseCreateRequest):
    is_active: Optional[bool] = None


@router.post("/admin/upload")
async def upload_file(
    file: UploadFile = File(...),
    kind: str = Form("image"),
    _: User = Depends(require_admin),
):
    """上传课程内容文件（video/audio/ebook/image）"""
    max_bytes = UPLOAD_MAX_BYTES.get(kind, 20 * 1024 * 1024)
    cl = file.headers.get("content-length")
    if cl and int(cl) > max_bytes:
        raise HTTPException(status_code=413, detail="文件超过大小限制")
    # 限制读取上限，避免超大文件占满内存（DoS）
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail="文件超过大小限制")
    result = media_course_manager.save_upload(file.filename or "file", content, kind)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "上传失败"))
    return result


@router.get("/admin/content/courses")
def list_courses_admin(_: User = Depends(require_admin)):
    return {"courses": media_course_manager.list_courses(admin=True)}


@router.post("/admin/content/courses")
def create_course(
    request: CourseCreateRequest,
    current_user: User = Depends(require_admin),
):
    result = media_course_manager.create_course(
        title=request.title,
        course_type=request.course_type,
        file_url=request.file_url,
        description=request.description,
        cover_url=request.cover_url,
        price=request.price,
        is_free=request.is_free,
        sort_order=request.sort_order,
        created_by=current_user.username,
        parts=request.parts,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "创建失败"))
    return result


@router.put("/admin/content/courses/{cid}")
def update_course(
    cid: int,
    request: CourseUpdateRequest,
    _: User = Depends(require_admin),
):
    result = media_course_manager.update_course(
        cid,
        title=request.title,
        course_type=request.course_type,
        file_url=request.file_url,
        description=request.description,
        cover_url=request.cover_url,
        price=request.price,
        is_free=request.is_free,
        sort_order=request.sort_order,
        is_active=request.is_active,
        parts=request.parts,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "更新失败"))
    return result


@router.delete("/admin/content/courses/{cid}")
def delete_course(cid: int, _: User = Depends(require_admin)):
    if not media_course_manager.delete_course(cid):
        raise HTTPException(status_code=404, detail="课程不存在")
    return {"message": "删除成功"}


@router.get("/courses")
def list_courses_public():
    """公开媒体课程列表（前台课堂展示）"""
    return {"courses": media_course_manager.list_courses(admin=False)}
