"""媒体课程管理 — 视频 / 音频 / 电子书 / 图片

文件统一存到 backend/uploads/{type}/，通过 /uploads 静态路径访问。
"""

import uuid
import io
import json
import zipfile
from pathlib import Path

from sqlalchemy import select, delete
from sqlalchemy.exc import SQLAlchemyError

from zhouyi.utils.logger import logger
from zhouyi.config import UPLOAD_DIR, UPLOAD_ALLOWED_EXT, UPLOAD_MAX_BYTES
from zhouyi.foundation.database import SessionLocal, DBMediaCourse


COURSE_TYPES = {"video", "audio", "ebook"}
# 上传文件类型（html/zip 是内容块级别，课程类型仍为三类）
UPLOAD_KINDS = {"video", "audio", "ebook", "image", "html", "file"}

# 三种课程允许的内容块：
# 视频课 = 视频+音频+文字+图片；音频课 = 音频+文字+图片；电子书 = 文字+图片
# html 作为附加内容块保留（兼容已有 HTML 课件）
ALLOWED_PARTS = {
    "video": {"video", "audio", "image", "text", "html"},
    "audio": {"audio", "image", "text", "html"},
    "ebook": {"image", "text", "html"},
}


class MediaCourseManager:
    """媒体课程管理器"""

    def save_upload(self, filename: str, content: bytes, kind: str) -> dict:
        """保存上传文件，返回可访问 URL"""
        kind = kind if kind in UPLOAD_KINDS else "image"
        if kind == "html":
            return self._save_html_upload(filename, content)
        ext = Path(filename or "").suffix.lower()
        allowed = UPLOAD_ALLOWED_EXT.get(kind)
        if kind == "file":
            if not ext:
                return {"success": False, "message": "文件缺少扩展名"}
        elif ext not in (allowed or set()):
            return {"success": False, "message": f"不支持的文件类型: {ext or '无扩展名'}"}
        if len(content) > UPLOAD_MAX_BYTES.get(kind, 20 * 1024 * 1024):
            limit_mb = UPLOAD_MAX_BYTES[kind] // (1024 * 1024)
            return {"success": False, "message": f"文件超过大小限制（{limit_mb}MB）"}
        if not content:
            return {"success": False, "message": "文件内容为空"}

        target_dir = UPLOAD_DIR / kind
        target_dir.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}{ext}"
        try:
            (target_dir / stored_name).write_bytes(content)
        except OSError as e:
            logger.error(f"保存上传文件失败: {e}")
            return {"success": False, "message": "保存文件失败"}
        return {"success": True, "url": f"/uploads/{kind}/{stored_name}"}

    def _save_html_upload(self, filename: str, content: bytes) -> dict:
        """HTML 课件：支持单个 .html/.htm，或 HTML+资源文件夹打包的 .zip"""
        ext = Path(filename or "").suffix.lower()
        if ext not in UPLOAD_ALLOWED_EXT["html"]:
            return {"success": False, "message": f"不支持的文件类型: {ext or '无扩展名'}（支持 .html/.htm/.zip）"}
        if len(content) > UPLOAD_MAX_BYTES["html"]:
            return {"success": False, "message": "文件超过大小限制（100MB）"}
        if not content:
            return {"success": False, "message": "文件内容为空"}

        if ext == ".zip":
            try:
                zf = zipfile.ZipFile(io.BytesIO(content))
            except zipfile.BadZipFile:
                return {"success": False, "message": "ZIP 文件损坏或格式错误"}
            names = zf.namelist()
            for name in names:
                p = Path(name)
                if name.startswith("/") or name.startswith("\\") or ".." in p.parts or ":" in name:
                    return {"success": False, "message": "ZIP 内存在不安全路径，已拒绝"}
            if sum(i.file_size for i in zf.infolist()) > UPLOAD_MAX_BYTES["html"]:
                return {"success": False, "message": "ZIP 解压后超过大小限制（100MB）"}
            html_names = [n for n in names if n.lower().endswith((".html", ".htm"))]
            if not html_names:
                return {"success": False, "message": "ZIP 内没有 HTML 文件"}
            index = next((n for n in html_names if Path(n).name.lower() == "index.html"), None)
            if index is None:
                index = next((n for n in html_names if "/" not in n), html_names[0])

            folder = UPLOAD_DIR / "html" / uuid.uuid4().hex
            folder.mkdir(parents=True, exist_ok=True)
            try:
                zf.extractall(folder)
            except (OSError, zipfile.BadZipFile) as e:
                logger.error(f"解压 HTML 课件失败: {e}")
                return {"success": False, "message": "解压失败"}
            return {"success": True, "url": f"/uploads/html/{folder.name}/{index}"}

        folder = UPLOAD_DIR / "html"
        folder.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}{ext}"
        try:
            (folder / stored_name).write_bytes(content)
        except OSError as e:
            logger.error(f"保存 HTML 课件失败: {e}")
            return {"success": False, "message": "保存文件失败"}
        return {"success": True, "url": f"/uploads/html/{stored_name}"}

    def create_course(self, title: str, course_type: str, file_url: str,
                      description: str = "", cover_url: str = None,
                      price: float = 0.0, is_free: bool = True,
                      sort_order: int = 0, created_by: str = None,
                      parts: list = None) -> dict:
        if course_type not in COURSE_TYPES:
            return {"success": False, "message": f"无效的课程类型: {course_type}"}
        parts = self.normalize_parts(course_type, parts)
        if parts is None:
            return {"success": False, "message": "课程内容块不合法"}
        # 兼容旧调用：未提供 parts 时用 file_url 生成单块
        if not parts and file_url:
            kind = course_type if course_type in ("video", "audio") else "image"
            parts = [{"kind": kind, "url": file_url, "title": ""}]
        if not parts:
            return {"success": False, "message": "课程内容不能为空，请至少添加一个内容块"}
        db = SessionLocal()
        try:
            rec = DBMediaCourse(
                title=title, description=description or "", course_type=course_type,
                file_url=file_url, cover_url=cover_url, price=max(0.0, float(price or 0)),
                is_free=1 if is_free else 0, is_active=1,
                sort_order=int(sort_order or 0), created_by=created_by,
                parts=json.dumps(parts, ensure_ascii=False),
            )
            db.add(rec)
            db.commit()
            db.refresh(rec)
            return {"success": True, "id": rec.id}
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"创建媒体课程失败: {e}")
            return {"success": False, "message": "创建失败"}
        finally:
            db.close()

    @staticmethod
    def _to_dict(r: DBMediaCourse) -> dict:
        try:
            parts = json.loads(r.parts) if r.parts else []
        except (json.JSONDecodeError, TypeError):
            parts = []
        return {
            "id": r.id,
            "title": r.title,
            "description": r.description or "",
            "course_type": r.course_type,
            "file_url": r.file_url,
            "cover_url": r.cover_url,
            "price": r.price or 0.0,
            "is_free": r.is_free,
            "is_active": r.is_active,
            "sort_order": r.sort_order,
            "parts": parts,
            "created_by": r.created_by,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }

    def list_courses(self, admin: bool = False) -> list:
        db = SessionLocal()
        try:
            stmt = select(DBMediaCourse)
            if not admin:
                stmt = stmt.where(DBMediaCourse.is_active == 1)
            rows = db.execute(
                stmt.order_by(DBMediaCourse.sort_order, DBMediaCourse.id.desc())
            ).scalars().all()
            return [self._to_dict(r) for r in rows]
        except SQLAlchemyError as e:
            logger.error(f"查询媒体课程失败: {e}")
            return []
        finally:
            db.close()

    def update_course(self, cid: int, **fields) -> dict:
        db = SessionLocal()
        try:
            row = db.execute(
                select(DBMediaCourse).where(DBMediaCourse.id == cid)
            ).scalars().first()
            if not row:
                return {"success": False, "message": "课程不存在"}
            allowed = {
                "title", "description", "course_type", "file_url", "cover_url",
                "price", "is_free", "is_active", "sort_order", "parts",
            }
            for k, v in fields.items():
                if k in allowed and v is not None:
                    if k == "price":
                        v = max(0.0, float(v or 0))
                    if k in ("is_free", "is_active"):
                        v = 1 if v else 0
                    if k == "sort_order":
                        v = int(v or 0)
                    if k == "parts":
                        ct = fields.get("course_type", row.course_type)
                        if ct not in COURSE_TYPES:
                            continue
                        v = self.normalize_parts(ct, v)
                        if v is None:
                            continue
                        v = json.dumps(v, ensure_ascii=False)
                    setattr(row, k, v)
            db.commit()
            return {"success": True}
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"更新媒体课程失败: {e}")
            return {"success": False, "message": "更新失败"}
        finally:
            db.close()

    @staticmethod
    def normalize_parts(course_type: str, parts) -> list or None:
        """校验并清洗内容块列表；不合法返回 None"""
        if not parts:
            return []
        allowed = ALLOWED_PARTS.get(course_type)
        if allowed is None:
            return None
        result = []
        for p in parts:
            if not isinstance(p, dict):
                return None
            kind = p.get("kind")
            if kind not in allowed:
                return None
            title = str(p.get("title") or "")[:128]
            if kind == "text":
                content = str(p.get("content") or "").strip()
                if not content:
                    return None
                result.append({"kind": "text", "content": content, "title": title})
            else:
                url = str(p.get("url") or "").strip()
                if not url.startswith("/uploads/"):
                    return None
                result.append({"kind": kind, "url": url, "title": title})
        return result

    def delete_course(self, cid: int) -> bool:
        db = SessionLocal()
        try:
            result = db.execute(delete(DBMediaCourse).where(DBMediaCourse.id == cid))
            db.commit()
            return bool(result.rowcount and result.rowcount > 0)
        except SQLAlchemyError:
            db.rollback()
            return False
        finally:
            db.close()


media_course_manager = MediaCourseManager()
