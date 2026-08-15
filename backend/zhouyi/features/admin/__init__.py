"""管理后台 — 用户数据统计、内容管理、管理员管理"""

import json
from datetime import datetime, timedelta

from sqlalchemy import func, distinct, select, or_, update, delete
from sqlalchemy.exc import SQLAlchemyError

from zhouyi.utils.logger import logger
from zhouyi.foundation.database import (
    SessionLocal,
    DBUser,
    DBDivinationRecord,
    DBPayment,
    DBCoursePricing,
    DBPlazaAnnouncement,
    DBPlazaTopic,
    DBCustomer,
)


class AdminDashboard:
    """管理后台仪表盘"""

    def get_user_stats(self) -> dict:
        """用户数据统计 (脱敏)"""
        db = SessionLocal()
        try:
            total_users = db.execute(
                select(func.count()).select_from(DBUser)
            ).scalar() or 0

            rows = db.execute(
                select(DBUser.permission_level, func.count())
                .group_by(DBUser.permission_level)
            ).all()
            level_stats = {row[0]: row[1] for row in rows}

            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_new = db.execute(
                select(func.count()).where(DBUser.created_at >= today_start)
            ).scalar() or 0

            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            active_users = db.execute(
                select(func.count(distinct(DBDivinationRecord.user_id)))
                .where(DBDivinationRecord.created_at >= thirty_days_ago)
            ).scalar() or 0
        except SQLAlchemyError as e:
            logger.error(f"管理后台用户统计失败: {e}")
            return {}
        finally:
            db.close()

        return {
            "total_users": total_users,
            "level_distribution": level_stats,
            "today_new_users": today_new,
            "active_users_30d": active_users,
        }

    def get_engine_usage_stats(self) -> dict:
        """各术数引擎使用频率统计"""
        db = SessionLocal()
        try:
            rows = db.execute(
                select(DBDivinationRecord.engine_type, func.count())
                .group_by(DBDivinationRecord.engine_type)
                .order_by(func.count().desc())
            ).all()
            return {row[0]: row[1] for row in rows}
        except SQLAlchemyError as e:
            logger.error(f"管理后台引擎统计失败: {e}")
            return {}
        finally:
            db.close()

    def get_payment_stats(self) -> dict:
        """付费转化率统计"""
        db = SessionLocal()
        try:
            total = db.execute(
                select(func.count()).select_from(DBUser)
            ).scalar() or 0

            paid = db.execute(
                select(func.count())
                .where(DBUser.permission_level != "free")
            ).scalar() or 0

            total_revenue = db.execute(
                select(func.coalesce(func.sum(DBPayment.amount), 0))
                .where(DBPayment.status == "paid")
            ).scalar() or 0
        except SQLAlchemyError as e:
            logger.error(f"管理后台付费统计失败: {e}")
            return {}
        finally:
            db.close()

        return {
            "total_users": total,
            "paid_users": paid,
            "conversion_rate": (paid / total * 100) if total > 0 else 0,
            "total_revenue": total_revenue,
        }

    @staticmethod
    def _user_to_dict(row: DBUser) -> dict:
        try:
            purchased = json.loads(row.purchased_engines) if row.purchased_engines else []
        except (json.JSONDecodeError, TypeError):
            purchased = []
        return {
            "id": row.id,
            "username": row.username,
            "email": row.email,
            "phone": row.phone,
            "permission_level": row.permission_level,
            "subscription_expires": (
                row.subscription_expires.isoformat()
                if row.subscription_expires else None
            ),
            "purchased_engines": purchased,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }

    def list_users(self, keyword: str = None, limit: int = 50, offset: int = 0) -> dict:
        """用户列表（分页 + 关键词搜索）"""
        db = SessionLocal()
        try:
            stmt = select(DBUser)
            count_stmt = select(func.count()).select_from(DBUser)
            if keyword:
                kw = f"%{keyword.strip()}%"
                cond = or_(
                    DBUser.username.like(kw),
                    DBUser.email.like(kw),
                    DBUser.phone.like(kw),
                )
                stmt = stmt.where(cond)
                count_stmt = count_stmt.where(cond)

            total = db.execute(count_stmt).scalar() or 0
            rows = db.execute(
                stmt.order_by(DBUser.id.desc()).limit(limit).offset(offset)
            ).scalars().all()
            return {
                "users": [self._user_to_dict(r) for r in rows],
                "total": total,
            }
        except SQLAlchemyError as e:
            logger.error(f"管理后台用户列表失败: {e}")
            return {"users": [], "total": 0}
        finally:
            db.close()

    def set_user_role(self, actor_id: int, target_id: int, new_level: str) -> dict:
        """调整用户权限等级（总管理员专用）"""
        valid_levels = {"free", "paid", "master", "admin", "super_admin"}
        if new_level not in valid_levels:
            return {"success": False, "message": f"无效的权限等级: {new_level}"}
        if actor_id == target_id:
            return {"success": False, "message": "不能修改自己的权限等级"}

        db = SessionLocal()
        try:
            row = db.execute(
                select(DBUser).where(DBUser.id == target_id)
            ).scalars().first()
            if not row:
                return {"success": False, "message": "用户不存在"}
            row.permission_level = new_level
            db.commit()
            db.refresh(row)
            user_dict = self._user_to_dict(row)
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"调整用户权限失败: {e}")
            return {"success": False, "message": "调整失败，请稍后重试"}
        finally:
            db.close()

        logger.info(f"总管理员 {actor_id} 将用户 {target_id} 权限调整为 {new_level}")
        return {"success": True, "user": user_dict}

    # ============================================
    # 课堂定价管理
    # ============================================
    def list_pricing(self) -> list:
        db = SessionLocal()
        try:
            rows = db.execute(
                select(DBCoursePricing).order_by(DBCoursePricing.engine_id)
            ).scalars().all()
            return [
                {
                    "engine_id": r.engine_id,
                    "name": r.name,
                    "price": r.price or 0.0,
                    "is_free": r.is_free,
                    "updated_by": r.updated_by,
                    "updated_at": r.updated_at.isoformat() if r.updated_at else None,
                }
                for r in rows
            ]
        except SQLAlchemyError as e:
            logger.error(f"查询课程定价失败: {e}")
            return []
        finally:
            db.close()

    def update_pricing(self, engine_id: str, price: float, is_free: bool, actor: str) -> dict:
        db = SessionLocal()
        try:
            row = db.execute(
                select(DBCoursePricing).where(DBCoursePricing.engine_id == engine_id)
            ).scalars().first()
            if not row:
                return {"success": False, "message": "板块不存在"}
            row.price = max(0.0, float(price or 0))
            row.is_free = 1 if is_free else 0
            row.updated_by = actor
            row.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(row)
            return {
                "success": True,
                "pricing": {
                    "engine_id": row.engine_id,
                    "name": row.name,
                    "price": row.price,
                    "is_free": row.is_free,
                    "updated_by": row.updated_by,
                    "updated_at": row.updated_at.isoformat() if row.updated_at else None,
                },
            }
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"更新课程定价失败: {e}")
            return {"success": False, "message": "更新失败，请稍后重试"}
        finally:
            db.close()

    # ============================================
    # 广场公告管理
    # ============================================
    def list_announcements(self) -> list:
        db = SessionLocal()
        try:
            rows = db.execute(
                select(DBPlazaAnnouncement)
                .order_by(DBPlazaAnnouncement.priority.desc(), DBPlazaAnnouncement.id.desc())
            ).scalars().all()
            return [
                {
                    "id": r.id,
                    "title": r.title,
                    "content": r.content,
                    "announce_type": r.announce_type,
                    "priority": r.priority,
                    "is_active": r.is_active,
                    "start_at": r.start_at.isoformat() if r.start_at else None,
                    "end_at": r.end_at.isoformat() if r.end_at else None,
                }
                for r in rows
            ]
        finally:
            db.close()

    def create_announcement(self, title: str, content: str, announce_type: str,
                            priority: int, is_active: int) -> dict:
        db = SessionLocal()
        try:
            rec = DBPlazaAnnouncement(
                title=title, content=content or "", announce_type=announce_type,
                priority=priority or 0, is_active=1 if is_active else 0,
            )
            db.add(rec)
            db.commit()
            db.refresh(rec)
            return {"success": True, "id": rec.id}
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"创建公告失败: {e}")
            return {"success": False, "message": "创建失败"}
        finally:
            db.close()

    def update_announcement(self, aid: int, **fields) -> dict:
        db = SessionLocal()
        try:
            row = db.execute(
                select(DBPlazaAnnouncement).where(DBPlazaAnnouncement.id == aid)
            ).scalars().first()
            if not row:
                return {"success": False, "message": "公告不存在"}
            allowed = {"title", "content", "announce_type", "priority", "is_active"}
            for k, v in fields.items():
                if k in allowed and v is not None:
                    setattr(row, k, v)
            db.commit()
            return {"success": True}
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"更新公告失败: {e}")
            return {"success": False, "message": "更新失败"}
        finally:
            db.close()

    def delete_announcement(self, aid: int) -> bool:
        db = SessionLocal()
        try:
            result = db.execute(delete(DBPlazaAnnouncement).where(DBPlazaAnnouncement.id == aid))
            db.commit()
            return bool(result.rowcount and result.rowcount > 0)
        except SQLAlchemyError:
            db.rollback()
            return False
        finally:
            db.close()

    # ============================================
    # 名人库管理
    # ============================================
    def list_famous_admin(self) -> list:
        db = SessionLocal()
        try:
            rows = db.execute(
                select(DBCustomer)
                .where(
                    (DBCustomer.user_id == 0) &
                    DBCustomer.tags.like("%名人库%")
                )
                .order_by(DBCustomer.id)
            ).scalars().all()
            return [self._famous_to_dict(r) for r in rows]
        finally:
            db.close()

    def create_famous(self, name: str, gender: str, birth_date: str,
                      birth_place: str, school: str, notes: str) -> dict:
        db = SessionLocal()
        try:
            rec = DBCustomer(
                user_id=0, name=name, gender=gender or "", birth_date=birth_date or "",
                birth_time="", birth_place=birth_place or "", contact="",
                notes=notes or "", tags=f"名人库,{school or '其他'}",
            )
            db.add(rec)
            db.commit()
            db.refresh(rec)
            return {"success": True, "id": rec.id}
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"创建名人失败: {e}")
            return {"success": False, "message": "创建失败"}
        finally:
            db.close()

    def update_famous(self, fid: int, **fields) -> dict:
        db = SessionLocal()
        try:
            row = db.execute(
                select(DBCustomer).where(
                    (DBCustomer.id == fid) &
                    DBCustomer.tags.like("%名人库%")
                )
            ).scalars().first()
            if not row:
                return {"success": False, "message": "名人档案不存在"}
            allowed = {"name", "gender", "birth_date", "birth_place", "notes"}
            for k, v in fields.items():
                if k in allowed and v is not None:
                    setattr(row, k, v)
            if "school" in fields and fields["school"]:
                row.tags = f"名人库,{fields['school']}"
            db.commit()
            return {"success": True}
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"更新名人失败: {e}")
            return {"success": False, "message": "更新失败"}
        finally:
            db.close()

    def delete_famous(self, fid: int) -> bool:
        db = SessionLocal()
        try:
            result = db.execute(
                delete(DBCustomer).where(
                    (DBCustomer.id == fid) &
                    DBCustomer.tags.like("%名人库%")
                )
            )
            db.commit()
            return bool(result.rowcount and result.rowcount > 0)
        except SQLAlchemyError:
            db.rollback()
            return False
        finally:
            db.close()

    @staticmethod
    def _famous_to_dict(r: DBCustomer) -> dict:
        school = ""
        for tag in (r.tags or "").split(","):
            if tag and tag != "名人库":
                school = tag
                break
        return {
            "id": r.id,
            "name": r.name,
            "gender": r.gender or "",
            "birth_date": r.birth_date or "",
            "birth_place": r.birth_place or "",
            "school": school,
            "notes": r.notes or "",
        }

    # ============================================
    # 话题管理
    # ============================================
    def list_topics_admin(self) -> list:
        db = SessionLocal()
        try:
            rows = db.execute(
                select(DBPlazaTopic).order_by(DBPlazaTopic.sort_order)
            ).scalars().all()
            return [
                {
                    "topic_code": r.topic_code,
                    "topic_name": r.topic_name,
                    "topic_icon": r.topic_icon,
                    "description": r.description,
                    "sort_order": r.sort_order,
                    "is_active": r.is_active,
                }
                for r in rows
            ]
        finally:
            db.close()

    def update_topic(self, topic_code: str, **fields) -> dict:
        db = SessionLocal()
        try:
            row = db.execute(
                select(DBPlazaTopic).where(DBPlazaTopic.topic_code == topic_code)
            ).scalars().first()
            if not row:
                return {"success": False, "message": "话题不存在"}
            allowed = {"topic_name", "topic_icon", "description", "sort_order", "is_active"}
            for k, v in fields.items():
                if k in allowed and v is not None:
                    setattr(row, k, v)
            db.commit()
            return {"success": True}
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"更新话题失败: {e}")
            return {"success": False, "message": "更新失败"}
        finally:
            db.close()


admin_dashboard = AdminDashboard()
