"""广场社区 — 帖子/评论/点赞/收藏/话题/公告

职责：
  1. 帖子 CRUD：发布、查询（按话题/搜索/排序）、详情、删除
  2. 评论：多层级（parent_id）、发布、列表
  3. 点赞/取消点赞（去重，帖子+评论通用）
  4. 收藏/取消收藏（帖子）
  5. 话题分类查询
  6. 排行榜：热门帖子、活跃用户
  7. 公告/活动列表
  8. 支持演示用户(user_id=0)，未登录也能浏览、发帖（署名"游客"）
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import or_, and_, desc, asc, func
from sqlalchemy.orm import Session

from zhouyi.foundation.database import (
    SessionLocal,
    DBPlazaTopic, DBPlazaPost, DBPlazaComment,
    DBPlazaLike, DBPlazaFavorite, DBPlazaAnnouncement,
    json_dumps, json_loads,
)
from zhouyi.utils.logger import logger


class PlazaManager:
    """广场管理器（单例）"""

    # ==================================================
    # 话题分类
    # ==================================================
    def list_topics(self) -> List[Dict[str, Any]]:
        db: Session = SessionLocal()
        try:
            rows = (
                db.query(DBPlazaTopic)
                .filter(DBPlazaTopic.is_active == 1)
                .order_by(asc(DBPlazaTopic.sort_order), asc(DBPlazaTopic.id))
                .all()
            )
            return [self._topic_to_dict(r) for r in rows]
        finally:
            db.close()

    def _topic_to_dict(self, r: DBPlazaTopic) -> Dict[str, Any]:
        return {
            "id": r.id,
            "topic_code": r.topic_code,
            "topic_name": r.topic_name,
            "topic_icon": r.topic_icon or "",
            "description": r.description or "",
            "sort_order": r.sort_order,
        }

    # ==================================================
    # 帖子查询
    # ==================================================
    def list_posts(
        self,
        topic_code: str = "all",
        keyword: Optional[str] = None,
        engine_type: Optional[str] = None,
        sort_by: str = "latest",     # latest / hot / essence
        page: int = 1,
        page_size: int = 20,
        user_id: Optional[int] = None,   # 按作者筛选
    ) -> Dict[str, Any]:
        """帖子分页列表"""
        db: Session = SessionLocal()
        try:
            q = db.query(DBPlazaPost).filter(DBPlazaPost.status == "published")
            if topic_code and topic_code != "all":
                q = q.filter(DBPlazaPost.topic_code == topic_code)
            if engine_type:
                q = q.filter(DBPlazaPost.engine_type == engine_type)
            if user_id is not None:
                q = q.filter(DBPlazaPost.user_id == user_id)
            if keyword:
                kw = f"%{keyword}%"
                q = q.filter(or_(
                    DBPlazaPost.title.like(kw),
                    DBPlazaPost.content.like(kw),
                    DBPlazaPost.tags.like(kw),
                ))
            # 排序：置顶优先 → 排序规则
            order_cols = [desc(DBPlazaPost.is_pinned)]
            if sort_by == "hot":
                order_cols += [desc(DBPlazaPost.like_count + DBPlazaPost.comment_count + DBPlazaPost.view_count), desc(DBPlazaPost.created_at)]
            elif sort_by == "essence":
                q = q.filter(DBPlazaPost.is_essence == 1)
                order_cols += [desc(DBPlazaPost.created_at)]
            else:  # latest
                order_cols += [desc(DBPlazaPost.created_at)]
            q = q.order_by(*order_cols)

            total = q.count()
            offset = max(0, (page - 1) * page_size)
            rows = q.offset(offset).limit(page_size).all()
            return {
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size if page_size > 0 else 0,
                "items": [self._post_to_dict(r, user_id=0) for r in rows],
            }
        finally:
            db.close()

    def get_post(self, post_id: int, viewer_user_id: int = 0) -> Optional[Dict[str, Any]]:
        """帖子详情 + 自动+1 浏览量 + 查看者点赞/收藏状态"""
        db: Session = SessionLocal()
        try:
            r = (
                db.query(DBPlazaPost)
                .filter(DBPlazaPost.id == post_id, DBPlazaPost.status == "published")
                .first()
            )
            if not r:
                return None
            # 浏览量 +1
            try:
                r.view_count = (r.view_count or 0) + 1
                db.commit()
            except Exception:
                db.rollback()
            return self._post_to_dict(r, user_id=viewer_user_id, db=db)
        finally:
            db.close()

    def _post_to_dict(self, r: DBPlazaPost, user_id: int = 0, db: Optional[Session] = None) -> Dict[str, Any]:
        def _has_target(target_type: str, target_id: int) -> bool:
            sess = db or SessionLocal()
            try:
                return (
                    sess.query(DBPlazaLike.id)
                    .filter(
                        DBPlazaLike.user_id == user_id,
                        DBPlazaLike.target_type == target_type,
                        DBPlazaLike.target_id == target_id,
                    )
                    .first()
                ) is not None
            finally:
                if not db:
                    sess.close()

        is_favorited = False
        if user_id and db:
            is_favorited = (
                db.query(DBPlazaFavorite.id)
                .filter(DBPlazaFavorite.user_id == user_id, DBPlazaFavorite.post_id == r.id)
                .first()
            ) is not None
        elif user_id:
            sess = SessionLocal()
            try:
                is_favorited = (
                    sess.query(DBPlazaFavorite.id)
                    .filter(DBPlazaFavorite.user_id == user_id, DBPlazaFavorite.post_id == r.id)
                    .first()
                ) is not None
            finally:
                sess.close()

        return {
            "id": r.id,
            "user_id": r.user_id,
            "author_name": r.author_name,
            "author_avatar": r.author_avatar or (r.author_name[:1].upper() if r.author_name else "游"),
            "topic_code": r.topic_code,
            "engine_type": r.engine_type,
            "title": r.title,
            "content": r.content,
            "content_images": json_loads(r.content_images) or [],
            "attach_record_id": r.attach_record_id,
            "attach_record_data": json_loads(r.attach_record_data),
            "view_count": r.view_count or 0,
            "like_count": r.like_count or 0,
            "comment_count": r.comment_count or 0,
            "favorite_count": r.favorite_count or 0,
            "is_pinned": bool(r.is_pinned),
            "is_essence": bool(r.is_essence),
            "tags": [t for t in (r.tags or "").split(",") if t],
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
            # 当前用户交互状态
            "is_liked": _has_target("post", r.id) if user_id else False,
            "is_favorited": is_favorited if user_id else False,
        }

    # ==================================================
    # 帖子发布 / 删除
    # ==================================================
    def create_post(
        self,
        user_id: int,
        author_name: str,
        topic_code: str,
        title: str,
        content: str,
        author_avatar: Optional[str] = None,
        engine_type: Optional[str] = None,
        content_images: Optional[List[str]] = None,
        attach_record_id: Optional[int] = None,
        attach_record_data: Optional[Any] = None,
        tags: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        if not title or not title.strip():
            return None
        if not content or not content.strip():
            return None
        db: Session = SessionLocal()
        try:
            post = DBPlazaPost(
                user_id=user_id or 0,
                author_name=(author_name or "游客").strip()[:64],
                author_avatar=(author_avatar or "")[:8],
                topic_code=(topic_code or "general").strip()[:32],
                engine_type=(engine_type or "").strip()[:32] or None,
                title=title.strip()[:128],
                content=content.strip(),
                content_images=json_dumps(content_images or []),
                attach_record_id=attach_record_id,
                attach_record_data=json_dumps(attach_record_data) if attach_record_data else None,
                tags=",".join((t or "").strip() for t in (tags or []) if t)[:255] or None,
                view_count=0, like_count=0, comment_count=0, favorite_count=0,
                is_pinned=0, is_essence=0,
                status="published",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            db.add(post)
            db.commit()
            db.refresh(post)
            return self._post_to_dict(post, user_id=user_id, db=db)
        except Exception as e:
            logger.error(f"[plaza] create_post 失败: {e}")
            db.rollback()
            return None
        finally:
            db.close()

    def delete_post(self, post_id: int, user_id: int) -> bool:
        """软删除：status 置为 deleted。需要是作者本人"""
        db: Session = SessionLocal()
        try:
            r = db.query(DBPlazaPost).filter(DBPlazaPost.id == post_id).first()
            if not r:
                return False
            if r.user_id != user_id:
                return False
            r.status = "deleted"
            r.updated_at = datetime.utcnow()
            db.commit()
            return True
        except Exception as e:
            logger.error(f"[plaza] delete_post 失败: {e}")
            db.rollback()
            return False
        finally:
            db.close()

    # ==================================================
    # 评论
    # ==================================================
    def list_comments(self, post_id: int, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        db: Session = SessionLocal()
        try:
            q = (
                db.query(DBPlazaComment)
                .filter(
                    DBPlazaComment.post_id == post_id,
                    DBPlazaComment.status == "published",
                )
                .order_by(asc(DBPlazaComment.parent_id), asc(DBPlazaComment.created_at))
            )
            total = q.count()
            offset = max(0, (page - 1) * page_size)
            rows = q.offset(offset).limit(page_size).all()
            return {
                "total": total,
                "page": page,
                "page_size": page_size,
                "items": [self._comment_to_dict(r) for r in rows],
            }
        finally:
            db.close()

    def _comment_to_dict(self, r: DBPlazaComment) -> Dict[str, Any]:
        return {
            "id": r.id,
            "post_id": r.post_id,
            "user_id": r.user_id,
            "author_name": r.author_name,
            "author_avatar": r.author_avatar or (r.author_name[:1].upper() if r.author_name else "游"),
            "parent_id": r.parent_id or 0,
            "reply_to_user_id": r.reply_to_user_id,
            "reply_to_user_name": r.reply_to_user_name or "",
            "content": r.content,
            "like_count": r.like_count or 0,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }

    def create_comment(
        self,
        post_id: int,
        user_id: int,
        author_name: str,
        content: str,
        author_avatar: Optional[str] = None,
        parent_id: Optional[int] = None,
        reply_to_user_id: Optional[int] = None,
        reply_to_user_name: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        if not content or not content.strip():
            return None
        db: Session = SessionLocal()
        try:
            post = db.query(DBPlazaPost).filter(DBPlazaPost.id == post_id).first()
            if not post:
                return None
            c = DBPlazaComment(
                post_id=post_id,
                user_id=user_id or 0,
                author_name=(author_name or "游客").strip()[:64],
                author_avatar=(author_avatar or "")[:8],
                parent_id=parent_id or None,
                reply_to_user_id=reply_to_user_id,
                reply_to_user_name=(reply_to_user_name or "").strip()[:64] or None,
                content=content.strip(),
                like_count=0,
                status="published",
                created_at=datetime.utcnow(),
            )
            db.add(c)
            post.comment_count = (post.comment_count or 0) + 1
            db.commit()
            db.refresh(c)
            return self._comment_to_dict(c)
        except Exception as e:
            logger.error(f"[plaza] create_comment 失败: {e}")
            db.rollback()
            return None
        finally:
            db.close()

    def delete_comment(self, comment_id: int, user_id: int) -> bool:
        db: Session = SessionLocal()
        try:
            c = db.query(DBPlazaComment).filter(DBPlazaComment.id == comment_id).first()
            if not c or c.user_id != user_id:
                return False
            c.status = "deleted"
            post = db.query(DBPlazaPost).filter(DBPlazaPost.id == c.post_id).first()
            if post and (post.comment_count or 0) > 0:
                post.comment_count -= 1
            db.commit()
            return True
        except Exception as e:
            logger.error(f"[plaza] delete_comment 失败: {e}")
            db.rollback()
            return False
        finally:
            db.close()

    # ==================================================
    # 点赞 / 取消点赞
    # ==================================================
    def toggle_like(
        self,
        user_id: int,
        target_type: str,    # "post" | "comment"
        target_id: int,
    ) -> Dict[str, Any]:
        """返回 { liked: bool, like_count: int }"""
        if user_id <= 0:
            return {"liked": False, "like_count": 0, "error": "需要登录"}
        if target_type not in ("post", "comment"):
            return {"liked": False, "like_count": 0, "error": "无效目标类型"}
        db: Session = SessionLocal()
        try:
            existing = (
                db.query(DBPlazaLike)
                .filter(
                    DBPlazaLike.user_id == user_id,
                    DBPlazaLike.target_type == target_type,
                    DBPlazaLike.target_id == target_id,
                )
                .first()
            )
            if existing:
                # 取消点赞
                db.delete(existing)
                liked = False
                delta = -1
            else:
                db.add(DBPlazaLike(
                    user_id=user_id, target_type=target_type, target_id=target_id,
                    created_at=datetime.utcnow(),
                ))
                liked = True
                delta = 1

            if target_type == "post":
                post = db.query(DBPlazaPost).filter(DBPlazaPost.id == target_id).first()
                if post:
                    post.like_count = max(0, (post.like_count or 0) + delta)
                    count = post.like_count
                else:
                    count = 0
            else:  # comment
                comment = db.query(DBPlazaComment).filter(DBPlazaComment.id == target_id).first()
                if comment:
                    comment.like_count = max(0, (comment.like_count or 0) + delta)
                    count = comment.like_count
                else:
                    count = 0
            db.commit()
            return {"liked": liked, "like_count": count}
        except Exception as e:
            logger.error(f"[plaza] toggle_like 失败: {e}")
            db.rollback()
            return {"liked": False, "like_count": 0, "error": str(e)}
        finally:
            db.close()

    # ==================================================
    # 收藏 / 取消收藏
    # ==================================================
    def toggle_favorite(self, user_id: int, post_id: int) -> Dict[str, Any]:
        if user_id <= 0:
            return {"favorited": False, "favorite_count": 0, "error": "需要登录"}
        db: Session = SessionLocal()
        try:
            existing = (
                db.query(DBPlazaFavorite)
                .filter(DBPlazaFavorite.user_id == user_id, DBPlazaFavorite.post_id == post_id)
                .first()
            )
            if existing:
                db.delete(existing)
                favorited = False
                delta = -1
            else:
                db.add(DBPlazaFavorite(user_id=user_id, post_id=post_id, created_at=datetime.utcnow()))
                favorited = True
                delta = 1
            post = db.query(DBPlazaPost).filter(DBPlazaPost.id == post_id).first()
            if post:
                post.favorite_count = max(0, (post.favorite_count or 0) + delta)
                count = post.favorite_count
            else:
                count = 0
            db.commit()
            return {"favorited": favorited, "favorite_count": count}
        except Exception as e:
            logger.error(f"[plaza] toggle_favorite 失败: {e}")
            db.rollback()
            return {"favorited": False, "favorite_count": 0, "error": str(e)}
        finally:
            db.close()

    def list_my_favorites(self, user_id: int, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        if user_id <= 0:
            return {"total": 0, "items": [], "page": page, "page_size": page_size, "total_pages": 0}
        db: Session = SessionLocal()
        try:
            q = (
                db.query(DBPlazaPost)
                .join(DBPlazaFavorite, DBPlazaFavorite.post_id == DBPlazaPost.id)
                .filter(DBPlazaFavorite.user_id == user_id, DBPlazaPost.status == "published")
                .order_by(desc(DBPlazaFavorite.created_at))
            )
            total = q.count()
            offset = max(0, (page - 1) * page_size)
            rows = q.offset(offset).limit(page_size).all()
            return {
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size if page_size > 0 else 0,
                "items": [self._post_to_dict(r, user_id=user_id, db=db) for r in rows],
            }
        finally:
            db.close()

    # ==================================================
    # 排行榜 / 热门
    # ==================================================
    def get_hot_posts(self, limit: int = 10) -> List[Dict[str, Any]]:
        """热门帖子榜（按综合热度：点赞×2 + 评论×3 + 浏览 + 收藏×2）"""
        db: Session = SessionLocal()
        try:
            rows = (
                db.query(DBPlazaPost)
                .filter(DBPlazaPost.status == "published")
                .order_by(desc(
                    (DBPlazaPost.like_count * 2) +
                    (DBPlazaPost.comment_count * 3) +
                    DBPlazaPost.view_count +
                    (DBPlazaPost.favorite_count * 2)
                ))
                .limit(limit)
                .all()
            )
            return [self._post_to_dict(r) for r in rows]
        finally:
            db.close()

    def get_active_users(self, limit: int = 10) -> List[Dict[str, Any]]:
        """活跃用户榜（发帖数+评论数排名）"""
        db: Session = SessionLocal()
        try:
            # 发帖统计
            post_cnt = (
                db.query(DBPlazaPost.user_id, DBPlazaPost.author_name, func.count(DBPlazaPost.id).label("cnt"))
                .filter(DBPlazaPost.status == "published")
                .group_by(DBPlazaPost.user_id, DBPlazaPost.author_name)
            ).subquery()
            # 评论统计
            cmt_cnt = (
                db.query(DBPlazaComment.user_id, DBPlazaComment.author_name, func.count(DBPlazaComment.id).label("cnt"))
                .filter(DBPlazaComment.status == "published")
                .group_by(DBPlazaComment.user_id, DBPlazaComment.author_name)
            ).subquery()
            # 汇总
            rows = (
                db.query(
                    post_cnt.c.user_id,
                    post_cnt.c.author_name,
                    func.coalesce(post_cnt.c.cnt, 0).label("post_count"),
                    func.coalesce(cmt_cnt.c.cnt, 0).label("comment_count"),
                )
                .outerjoin(cmt_cnt, and_(post_cnt.c.user_id == cmt_cnt.c.user_id))
                .order_by(desc(func.coalesce(post_cnt.c.cnt, 0) * 2 + func.coalesce(cmt_cnt.c.cnt, 0)))
                .limit(limit)
                .all()
            )
            res = []
            for r in rows:
                uid = r.user_id or 0
                res.append({
                    "user_id": uid,
                    "username": r.author_name or "游客",
                    "avatar": (r.author_name or "游")[:1].upper(),
                    "post_count": int(r.post_count or 0),
                    "comment_count": int(r.comment_count or 0),
                    "score": int(r.post_count or 0) * 2 + int(r.comment_count or 0),
                })
            return res
        except Exception as e:
            logger.warning(f"[plaza] get_active_users 失败: {e}")
            return []
        finally:
            db.close()

    # ==================================================
    # 公告 / 活动
    # ==================================================
    def list_announcements(self, announce_type: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        db: Session = SessionLocal()
        try:
            q = db.query(DBPlazaAnnouncement).filter(DBPlazaAnnouncement.is_active == 1)
            if announce_type:
                q = q.filter(DBPlazaAnnouncement.announce_type == announce_type)
            now = datetime.utcnow()
            q = q.filter(
                or_(DBPlazaAnnouncement.start_at.is_(None), DBPlazaAnnouncement.start_at <= now),
                or_(DBPlazaAnnouncement.end_at.is_(None), DBPlazaAnnouncement.end_at >= now),
            )
            rows = q.order_by(desc(DBPlazaAnnouncement.priority), desc(DBPlazaAnnouncement.created_at)).limit(limit).all()
            return [
                {
                    "id": r.id,
                    "title": r.title,
                    "content": r.content or "",
                    "banner_image": r.banner_image or "",
                    "link_url": r.link_url or "",
                    "announce_type": r.announce_type,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ]
        finally:
            db.close()


# 单例实例
plaza_manager = PlazaManager()
