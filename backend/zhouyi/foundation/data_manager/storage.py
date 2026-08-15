"""
本地存储管理 - 已重构为 SQLAlchemy ORM (兼容 SQLite / MySQL)
用户排盘记录、设置等数据的持久化
"""

from typing import Any, Optional

from sqlalchemy import select, delete, desc, update
from sqlalchemy.exc import SQLAlchemyError

from zhouyi.utils.logger import logger
from zhouyi.foundation.database import (
    SessionLocal, DBDivinationRecord, DBUser,
    json_dumps, json_loads,
)


class LocalStorage:
    """本地存储 (SQLAlchemy ORM)"""

    def __init__(self):
        # 初始化由 foundation.database.init_database 负责
        logger.debug("LocalStorage(SQLAlchemy) 就绪")

    # ============================================
    # 排盘记录
    # ============================================
    def save_record(self, user_id: int, engine_type: str, input_data: dict,
                    result_data: dict = None, analysis_data: dict = None,
                    report_data: dict = None, question: str = "",
                    tags: str = "", customer_id: int = None,
                    is_public: int = 0) -> int:
        """保存排盘记录，返回记录ID"""
        db = SessionLocal()
        try:
            rec = DBDivinationRecord(
                user_id=user_id,
                customer_id=customer_id,
                engine_type=engine_type,
                input_data=json_dumps(input_data),
                result_data=json_dumps(result_data),
                analysis_data=json_dumps(analysis_data),
                report_data=json_dumps(report_data),
                question=question or "",
                tags=tags or "",
                is_favorite=0,
                is_public=is_public,
            )
            db.add(rec)
            db.commit()
            db.refresh(rec)
            record_id = rec.id
            logger.debug(f"记录保存成功: id={record_id} engine={engine_type} customer={customer_id}")
            return record_id
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"保存记录失败: {e}")
            return -1
        finally:
            db.close()

    def get_records(self, user_id: int, engine_type: str = None,
                    customer_id: int = None,
                    limit: int = 50, offset: int = 0) -> list:
        """获取排盘记录列表"""
        db = SessionLocal()
        try:
            stmt = select(DBDivinationRecord).where(
                DBDivinationRecord.user_id == user_id
            )
            if engine_type:
                stmt = stmt.where(DBDivinationRecord.engine_type == engine_type)
            if customer_id is not None:
                stmt = stmt.where(DBDivinationRecord.customer_id == customer_id)
            stmt = stmt.order_by(desc(DBDivinationRecord.created_at)) \
                       .limit(limit).offset(offset)
            result = db.execute(stmt).scalars().all()

            # 转换为 dict，兼容原 sqlite3.Row 返回格式；JSON 字段转回 dict/list
            rows = []
            for r in result:
                d = {
                    "id": r.id,
                    "user_id": r.user_id,
                    "customer_id": r.customer_id,
                    "engine_type": r.engine_type,
                    "input_data": json_loads(r.input_data),
                    "result_data": json_loads(r.result_data),
                    "analysis_data": json_loads(r.analysis_data),
                    "report_data": json_loads(r.report_data),
                    "question": r.question,
                    "tags": r.tags,
                    "is_favorite": r.is_favorite,
                    "is_public": r.is_public,
                    "feedback": r.feedback,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                rows.append(d)
            return rows
        except SQLAlchemyError as e:
            logger.error(f"查询记录失败: {e}")
            return []
        finally:
            db.close()

    def get_public_records(self, engine_type: str = None,
                           keyword: str = None,
                           limit: int = 50, offset: int = 0) -> list:
        """云案例：所有 is_public=1 的排盘记录（带作者名）"""
        db = SessionLocal()
        try:
            stmt = (
                select(DBDivinationRecord, DBUser.username)
                .outerjoin(DBUser, DBUser.id == DBDivinationRecord.user_id)
                .where(DBDivinationRecord.is_public == 1)
            )
            if engine_type:
                stmt = stmt.where(DBDivinationRecord.engine_type == engine_type)
            if keyword:
                kw = f"%{keyword.strip()}%"
                stmt = stmt.where(
                    (DBDivinationRecord.question.like(kw)) |
                    (DBDivinationRecord.tags.like(kw)) |
                    (DBDivinationRecord.engine_type.like(kw))
                )
            stmt = stmt.order_by(desc(DBDivinationRecord.created_at)).limit(limit).offset(offset)
            rows = []
            for r, username in db.execute(stmt).all():
                author = username or ("游客" if r.user_id == 0 else f"用户{r.user_id}")
                rows.append({
                    "id": r.id,
                    "user_id": r.user_id,
                    "author_name": author,
                    "engine_type": r.engine_type,
                    "input_data": json_loads(r.input_data),
                    "result_data": json_loads(r.result_data),
                    "analysis_data": json_loads(r.analysis_data),
                    "report_data": json_loads(r.report_data),
                    "question": r.question,
                    "tags": r.tags,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                })
            return rows
        except SQLAlchemyError as e:
            logger.error(f"查询云案例失败: {e}")
            return []
        finally:
            db.close()

    def set_record_public(self, record_id: int, user_id: int, is_public: int) -> bool:
        """分享 / 取消分享排盘记录（仅作者本人）"""
        db = SessionLocal()
        try:
            result = db.execute(
                update(DBDivinationRecord)
                .where(
                    (DBDivinationRecord.id == record_id) &
                    (DBDivinationRecord.user_id == user_id)
                )
                .values(is_public=1 if is_public else 0)
            )
            db.commit()
            return bool(result.rowcount and result.rowcount > 0)
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"更新记录分享状态失败: {e}")
            return False
        finally:
            db.close()

    def delete_record(self, record_id: int, user_id: int) -> bool:
        """删除排盘记录"""
        db = SessionLocal()
        try:
            stmt = delete(DBDivinationRecord).where(
                (DBDivinationRecord.id == record_id) &
                (DBDivinationRecord.user_id == user_id)
            )
            result = db.execute(stmt)
            db.commit()
            deleted = (result.rowcount or 0) > 0
            if deleted:
                logger.debug(f"记录删除成功: id={record_id}")
            return deleted
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"删除记录失败: {e}")
            return False
        finally:
            db.close()


# 单例
storage = LocalStorage()
