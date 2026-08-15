"""人物档案管理 — 姓名/性别/生辰/标签/备注"""

from typing import Optional

from sqlalchemy import select, delete, desc, or_, func
from sqlalchemy.exc import SQLAlchemyError

from zhouyi.utils.logger import logger
from zhouyi.foundation.database import SessionLocal, DBCustomer


class ProfileManager:
    """人物档案管理器（对应 DBCustomer 表）"""

    def list_profiles(self, user_id: int, tag: Optional[str] = None,
                      limit: int = 100, offset: int = 0) -> list:
        """获取档案列表，可按 tag 过滤"""
        db = SessionLocal()
        try:
            # 名人库为共享数据，不属于任何用户个人档案，列表/搜索一律排除
            stmt = select(DBCustomer).where(
                (DBCustomer.user_id == user_id) &
                func.coalesce(DBCustomer.tags, "").notlike("%名人库%")
            )
            if tag and tag != "全部":
                stmt = stmt.where(DBCustomer.tags.like(f"%{tag}%"))
            stmt = stmt.order_by(desc(DBCustomer.created_at)).limit(limit).offset(offset)
            result = db.execute(stmt).scalars().all()
            return [self._to_dict(r) for r in result]
        except SQLAlchemyError as e:
            logger.error(f"查询档案失败: {e}")
            return []
        finally:
            db.close()

    def get_profile(self, profile_id: int, user_id: int) -> Optional[dict]:
        """获取单个档案"""
        db = SessionLocal()
        try:
            stmt = select(DBCustomer).where(
                (DBCustomer.id == profile_id) &
                (DBCustomer.user_id == user_id)
            )
            r = db.execute(stmt).scalar_one_or_none()
            return self._to_dict(r) if r else None
        except SQLAlchemyError as e:
            logger.error(f"获取档案失败: {e}")
            return None
        finally:
            db.close()

    def create_profile(self, user_id: int, name: str, gender: str = "",
                       birth_date: str = "", birth_time: str = "",
                       birth_place: str = "", contact: str = "",
                       notes: str = "", tags: str = "") -> int:
        """创建档案，返回 id"""
        db = SessionLocal()
        try:
            rec = DBCustomer(
                user_id=user_id,
                name=name or "",
                gender=gender or "",
                birth_date=birth_date or "",
                birth_time=birth_time or "",
                birth_place=birth_place or "",
                contact=contact or "",
                notes=notes or "",
                tags=tags or "",
            )
            db.add(rec)
            db.commit()
            db.refresh(rec)
            logger.debug(f"档案创建成功: id={rec.id} name={name}")
            return rec.id
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"创建档案失败: {e}")
            return -1
        finally:
            db.close()

    def update_profile(self, profile_id: int, user_id: int, **kwargs) -> bool:
        """更新档案字段"""
        db = SessionLocal()
        try:
            stmt = select(DBCustomer).where(
                (DBCustomer.id == profile_id) &
                (DBCustomer.user_id == user_id) &
                func.coalesce(DBCustomer.tags, "").notlike("%名人库%")
            )
            rec = db.execute(stmt).scalar_one_or_none()
            if not rec:
                return False
            allowed = {"name", "gender", "birth_date", "birth_time",
                       "birth_place", "contact", "notes", "tags"}
            for k, v in kwargs.items():
                if k in allowed and v is not None:
                    setattr(rec, k, v)
            db.commit()
            logger.debug(f"档案更新成功: id={profile_id}")
            return True
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"更新档案失败: {e}")
            return False
        finally:
            db.close()

    def delete_profile(self, profile_id: int, user_id: int) -> bool:
        """删除档案"""
        db = SessionLocal()
        try:
            stmt = delete(DBCustomer).where(
                (DBCustomer.id == profile_id) &
                (DBCustomer.user_id == user_id) &
                func.coalesce(DBCustomer.tags, "").notlike("%名人库%")
            )
            result = db.execute(stmt)
            db.commit()
            deleted = (result.rowcount or 0) > 0
            if deleted:
                logger.debug(f"档案删除成功: id={profile_id}")
            return deleted
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"删除档案失败: {e}")
            return False
        finally:
            db.close()

    def search_profiles(self, user_id: int, keyword: str = "",
                        tag: Optional[str] = None) -> list:
        """搜索档案（按姓名/备注/标签匹配）"""
        db = SessionLocal()
        try:
            stmt = select(DBCustomer).where(
                (DBCustomer.user_id == user_id) &
                func.coalesce(DBCustomer.tags, "").notlike("%名人库%")
            )
            if keyword:
                kw = f"%{keyword}%"
                stmt = stmt.where(or_(
                    DBCustomer.name.like(kw),
                    DBCustomer.notes.like(kw),
                    DBCustomer.tags.like(kw),
                    DBCustomer.contact.like(kw),
                ))
            if tag and tag != "全部":
                stmt = stmt.where(DBCustomer.tags.like(f"%{tag}%"))
            stmt = stmt.order_by(desc(DBCustomer.created_at)).limit(200)
            result = db.execute(stmt).scalars().all()
            return [self._to_dict(r) for r in result]
        except SQLAlchemyError as e:
            logger.error(f"搜索档案失败: {e}")
            return []
        finally:
            db.close()

    def list_famous(self, keyword: str = "", school: str = "") -> list:
        """名人库：user_id=0 的共享名人档案，支持搜索与流派筛选"""
        db = SessionLocal()
        try:
            stmt = select(DBCustomer).where(
                (DBCustomer.user_id == 0) &
                DBCustomer.tags.like("%名人库%")
            )
            if keyword:
                kw = f"%{keyword.strip()}%"
                stmt = stmt.where(or_(
                    DBCustomer.name.like(kw),
                    DBCustomer.notes.like(kw),
                    DBCustomer.tags.like(kw),
                ))
            if school:
                stmt = stmt.where(DBCustomer.tags.like(f"%{school}%"))
            stmt = stmt.order_by(DBCustomer.birth_date).limit(200)
            result = db.execute(stmt).scalars().all()
            return [self._to_dict(r) for r in result]
        except SQLAlchemyError as e:
            logger.error(f"查询名人库失败: {e}")
            return []
        finally:
            db.close()

    @staticmethod
    def _to_dict(r: DBCustomer) -> dict:
        return {
            "id": r.id,
            "user_id": r.user_id,
            "name": r.name or "",
            "gender": r.gender or "",
            "birth_date": r.birth_date or "",
            "birth_time": r.birth_time or "",
            "birth_place": r.birth_place or "",
            "contact": r.contact or "",
            "notes": r.notes or "",
            "tags": r.tags or "",
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }


profile_manager = ProfileManager()
