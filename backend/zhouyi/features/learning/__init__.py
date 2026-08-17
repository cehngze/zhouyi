"""学习系统 — 课程与学习进度管理

职责：
  1. 代理 KnowledgeBase 的课程/课时查询（保持 API 单一入口）
  2. 学习进度 CRUD：记录、更新、查询某用户在某术数体系下的学习完成度
  3. 支持演示用户(user_id=0)，无需登录即可记录进度（浏览器刷新后仍可恢复）
"""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from zhouyi.foundation.database import (
    SessionLocal, DBLearningProgress, DBLearningActivity,
)
from zhouyi.features.knowledge_base import knowledge_base
from zhouyi.utils.logger import logger


class LearningManager:
    """学习管理器"""

    # ---------- 课程查询（委托给 KnowledgeBase） ----------

    def list_engines(self, section: str = None, user_id: int = 0) -> list:
        """术数体系列表 + 附加该用户的学习进度统计"""
        engines = knowledge_base.list_engines(section=section)
        # 附加每个 engine 的进度
        for e in engines:
            progress = self.get_engine_progress(user_id, e["engine_id"])
            e["progress"] = progress
        return engines

    def get_engine(self, engine_id: str, user_id: int = 0) -> dict:
        engine = knowledge_base.get_engine(engine_id)
        if engine:
            engine["progress"] = self.get_engine_progress(user_id, engine_id)
        return engine

    def get_engine_courses(self, engine_id: str, user_id: int = 0) -> list:
        """获取某术数体系 5 大板块课程 + 每板块+每课时进度"""
        courses = knowledge_base.get_engine_courses(engine_id)
        for course in courses:
            course_progress = 0.0
            for idx, lesson in enumerate(course.get("lessons", [])):
                lp = self._get_lesson_progress(user_id, engine_id, lesson["id"])
                lesson["progress"] = lp.progress if lp else 0.0
                lesson["completed"] = bool(lp.completed) if lp else False
                lesson_index = f"{course['course_id']}:{idx}"
                lesson["lesson_key"] = lesson_index
                course_progress += (1.0 if lesson["completed"] else 0.0)
            total = len(course.get("lessons", []))
            course["progress"] = course_progress / total if total > 0 else 0.0
        return courses

    def get_lesson(self, engine_id: str, course_id: str, lesson_id: str, user_id: int = 0) -> dict:
        """获取单课时详情 + 该课时进度"""
        lesson = knowledge_base.get_lesson(engine_id, course_id, lesson_id)
        if lesson:
            lp = self._get_lesson_progress(user_id, engine_id, lesson_id)
            lesson["progress"] = lp.progress if lp else 0.0
            lesson["completed"] = bool(lp.completed) if lp else False
        return lesson

    def get_glossary(self) -> list:
        return knowledge_base.get_glossary()

    def get_cases(self, engine_id: str = None) -> list:
        return knowledge_base.get_cases(engine_id)

    # ---------- 学习进度 CRUD ----------

    def _get_lesson_progress(self, user_id: int, engine_id: str, lesson_id: str) -> Optional[DBLearningProgress]:
        db: Session = SessionLocal()
        try:
            return (
                db.query(DBLearningProgress)
                .filter(
                    DBLearningProgress.user_id == user_id,
                    DBLearningProgress.engine_id == engine_id,
                    DBLearningProgress.lesson_id == lesson_id,
                )
                .first()
            )
        finally:
            db.close()

    def update_progress(
        self,
        user_id: int,
        engine_id: str,
        lesson_id: str,
        progress: float = 0.0,
        completed: int = 0,
    ) -> bool:
        """更新/插入单课时进度。若 progress >= 1.0 自动标记为 completed"""
        if progress >= 1.0:
            completed = 1
            progress = 1.0
        progress = max(0.0, min(1.0, progress))
        db: Session = SessionLocal()
        try:
            existing = (
                db.query(DBLearningProgress)
                .filter(
                    DBLearningProgress.user_id == user_id,
                    DBLearningProgress.engine_id == engine_id,
                    DBLearningProgress.lesson_id == lesson_id,
                )
                .first()
            )
            if existing:
                existing.progress = progress
                existing.completed = completed
                existing.updated_at = datetime.utcnow()
            else:
                rec = DBLearningProgress(
                    user_id=user_id,
                    engine_id=engine_id,
                    lesson_id=lesson_id,
                    progress=progress,
                    completed=completed,
                )
                db.add(rec)
            db.commit()
            return True
        except Exception as e:
            logger.error(f"[learning] update_progress 失败: {e}")
            db.rollback()
            return False
        finally:
            db.close()

    def mark_completed(self, user_id: int, engine_id: str, lesson_id: str) -> bool:
        """快捷：标记某课时已完成（progress=1.0, completed=1）"""
        return self.update_progress(user_id, engine_id, lesson_id, progress=1.0, completed=1)

    def mark_incomplete(self, user_id: int, engine_id: str, lesson_id: str) -> bool:
        """撤销完成标记"""
        return self.update_progress(user_id, engine_id, lesson_id, progress=0.99, completed=0)

    def get_engine_progress(self, user_id: int, engine_id: str) -> dict:
        """统计某用户在某术数体系的整体学习进度

        返回: { total_lessons, completed_lessons, progress: 0.0~1.0,
                completed_courses: [course_id...], last_updated }
        """
        # 先从知识库拿到总课时数（用于分母）
        courses = knowledge_base.get_engine_courses(engine_id)
        total = 0
        course_totals = {}
        for c in courses:
            cid = c["course_id"]
            cnt = len(c.get("lessons", []))
            course_totals[cid] = cnt
            total += cnt

        # 从 DB 拿完成记录
        db: Session = SessionLocal()
        try:
            recs = (
                db.query(DBLearningProgress)
                .filter(
                    DBLearningProgress.user_id == user_id,
                    DBLearningProgress.engine_id == engine_id,
                )
                .all()
            )
        finally:
            db.close()

        completed_count = 0
        last_updated = None
        # 以 course_id 聚合完成课时数
        per_course_completed = {cid: 0 for cid in course_totals}
        for r in recs:
            if r.completed:
                # lesson_id 形如 "zhouyi_basic_1"，用 engine_courses 反查
                for c in courses:
                    for l in c.get("lessons", []):
                        if l["id"] == r.lesson_id:
                            per_course_completed[c["course_id"]] += 1
                            completed_count += 1
                            break
            if last_updated is None or (r.updated_at and r.updated_at > last_updated):
                last_updated = r.updated_at

        completed_courses = [
            cid for cid, cnt in per_course_completed.items()
            if course_totals.get(cid, 0) > 0 and cnt >= course_totals[cid]
        ]

        return {
            "total_lessons": total,
            "completed_lessons": completed_count,
            "progress": (completed_count / total) if total > 0 else 0.0,
            "completed_courses": completed_courses,
            "last_updated": last_updated.isoformat() if last_updated else None,
        }

    def list_progress(self, user_id: int, engine_id: Optional[str] = None) -> list:
        """返回该用户的所有学习进度记录（扁平化），用于前端批量同步"""
        db: Session = SessionLocal()
        try:
            q = db.query(DBLearningProgress).filter(DBLearningProgress.user_id == user_id)
            if engine_id:
                q = q.filter(DBLearningProgress.engine_id == engine_id)
            recs = q.all()
            return [
                {
                    "engine_id": r.engine_id,
                    "lesson_id": r.lesson_id,
                    "progress": r.progress,
                    "completed": bool(r.completed),
                    "updated_at": r.updated_at.isoformat() if r.updated_at else None,
                }
                for r in recs
            ]
        finally:
            db.close()

    def touch_activity(self, user_id: int, engine_id: str) -> bool:
        """记录/更新用户访问某术数体系（用于「最近学习」）"""
        db: Session = SessionLocal()
        try:
            rec = (
                db.query(DBLearningActivity)
                .filter(
                    DBLearningActivity.user_id == user_id,
                    DBLearningActivity.engine_id == engine_id,
                )
                .first()
            )
            now = datetime.utcnow()
            if rec:
                rec.visit_count = (rec.visit_count or 0) + 1
                rec.last_visited_at = now
                rec.updated_at = now
            else:
                rec = DBLearningActivity(
                    user_id=user_id,
                    engine_id=engine_id,
                    visit_count=1,
                    last_visited_at=now,
                )
                db.add(rec)
            db.commit()
            return True
        except Exception as e:
            logger.error(f"[learning] touch_activity 失败: {e}")
            db.rollback()
            return False
        finally:
            db.close()

    def get_recent_engines(self, user_id: int, limit: int = 10) -> list:
        """返回用户最近访问的术数体系（按最后访问时间倒序），附带学习进度

        最多 limit 条（默认 10）。
        """
        db: Session = SessionLocal()
        try:
            recs = (
                db.query(DBLearningActivity)
                .filter(DBLearningActivity.user_id == user_id)
                .order_by(DBLearningActivity.last_visited_at.desc())
                .limit(limit)
                .all()
            )
        finally:
            db.close()

        result = []
        for r in recs:
            engine = knowledge_base.get_engine(r.engine_id)
            if not engine:
                continue
            engine = dict(engine)
            engine["progress"] = self.get_engine_progress(user_id, r.engine_id)
            engine["last_visited_at"] = r.last_visited_at.isoformat() if r.last_visited_at else None
            engine["visit_count"] = r.visit_count or 0
            result.append(engine)
        return result

    def get_my_engines(self, user_id: int) -> list:
        """「我的课程」：返回该用户所有产生过学习进度的术数体系（整体 progress > 0）

        按进度从高到低排序。
        """
        engines = self.list_engines(user_id=user_id)
        my = [e for e in engines if (e.get("progress") or {}).get("progress", 0) > 0]
        my.sort(key=lambda e: (e.get("progress") or {}).get("progress", 0), reverse=True)
        return my

    def reset_progress(self, user_id: int, engine_id: Optional[str] = None) -> bool:
        """清空学习进度（重置）"""
        db: Session = SessionLocal()
        try:
            q = db.query(DBLearningProgress).filter(DBLearningProgress.user_id == user_id)
            if engine_id:
                q = q.filter(DBLearningProgress.engine_id == engine_id)
            q.delete(synchronize_session=False)
            db.commit()
            return True
        except Exception as e:
            logger.error(f"[learning] reset_progress 失败: {e}")
            db.rollback()
            return False
        finally:
            db.close()


learning_manager = LearningManager()
