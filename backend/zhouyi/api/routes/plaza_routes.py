"""广场社区 API 路由

接口清单：
  # 话题分类
  GET    /plaza/topics                         话题分类列表
  # 公告 / 活动
  GET    /plaza/announcements                  公告/活动列表
  # 帖子
  GET    /plaza/posts                          帖子列表（分页+搜索+排序）
  GET    /plaza/posts/{post_id}                帖子详情
  POST   /plaza/posts                          发帖
  DELETE /plaza/posts/{post_id}                删除自己的帖子
  # 评论
  GET    /plaza/posts/{post_id}/comments       评论列表
  POST   /plaza/posts/{post_id}/comments       发评论
  DELETE /plaza/comments/{comment_id}          删除自己的评论
  # 点赞 / 收藏
  POST   /plaza/like                           点赞/取消点赞（帖子或评论）
  POST   /plaza/favorite                       收藏/取消收藏
  GET    /plaza/favorites                      我收藏的帖子
  # 排行榜
  GET    /plaza/ranking/hot_posts              热门帖子榜
  GET    /plaza/ranking/active_users           活跃用户榜
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import Optional, List

from zhouyi.features.plaza import plaza_manager
from zhouyi.auth.authentication import get_optional_user
from zhouyi.auth.models import User

router = APIRouter(tags=["plaza"])


# ============================================================
# 请求 / 响应 Schema
# ============================================================

class CreatePostRequest(BaseModel):
    topic_code: str = Field(..., max_length=32, description="话题分类编码")
    title: str = Field(..., min_length=2, max_length=128, description="帖子标题")
    content: str = Field(..., min_length=5, description="帖子正文")
    engine_type: Optional[str] = Field(None, max_length=32, description="关联术数引擎")
    content_images: Optional[List[str]] = Field(default_factory=list, description="图片URL数组")
    attach_record_id: Optional[int] = Field(None, description="关联排盘记录ID")
    attach_record_data: Optional[dict] = Field(None, description="排盘结果快照数据")
    tags: Optional[List[str]] = Field(default_factory=list, description="标签数组")
    author_name_override: Optional[str] = Field(None, max_length=64, description="游客发帖时自定义昵称")


class CreateCommentRequest(BaseModel):
    content: str = Field(..., min_length=1, description="评论内容")
    parent_id: Optional[int] = Field(None, description="上级评论ID（回复楼中楼）")
    reply_to_user_id: Optional[int] = Field(None, description="回复目标用户ID")
    reply_to_user_name: Optional[str] = Field(None, max_length=64, description="回复目标用户名")
    author_name_override: Optional[str] = Field(None, max_length=64, description="游客评论时自定义昵称")


class ToggleLikeRequest(BaseModel):
    target_type: str = Field(..., pattern="^(post|comment)$", description="目标类型：post/comment")
    target_id: int = Field(..., gt=0, description="目标ID")


class ToggleFavoriteRequest(BaseModel):
    post_id: int = Field(..., gt=0)


# ============================================================
# 话题分类
# ============================================================

@router.get("/plaza/topics")
def list_topics():
    """话题分类列表（13术数体系 + 综合讨论 + 全部）"""
    topics = plaza_manager.list_topics()
    return {"topics": topics, "total": len(topics)}


# ============================================================
# 公告 / 活动
# ============================================================

@router.get("/plaza/announcements")
def list_announcements(
    announce_type: Optional[str] = Query(None, description="notice/activity/update"),
    limit: int = Query(10, ge=1, le=50),
):
    items = plaza_manager.list_announcements(announce_type=announce_type, limit=limit)
    return {"items": items, "total": len(items)}


# ============================================================
# 帖子
# ============================================================

@router.get("/plaza/posts")
def list_posts(
    topic_code: str = Query("all", description="话题编码，默认全部"),
    keyword: Optional[str] = Query(None, description="搜索关键词（标题/正文/标签）"),
    engine_type: Optional[str] = Query(None),
    sort_by: str = Query("latest", pattern="^(latest|hot|essence)$", description="排序：最新/热门/精华"),
    user_id: Optional[int] = Query(None, description="按作者ID筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """帖子列表（分页 + 搜索 + 排序）"""
    viewer_id = current_user.id if current_user else 0
    # 如果按作者筛选未提供，但当前登录，支持查看自己帖子（通过 /my/posts 也可）
    result = plaza_manager.list_posts(
        topic_code=topic_code, keyword=keyword, engine_type=engine_type,
        sort_by=sort_by, user_id=user_id,
        page=page, page_size=page_size,
    )
    # 注入点赞/收藏状态（需要知道 viewer_id）
    if viewer_id and result["items"]:
        post_ids = [p["id"] for p in result["items"]]
        _enrich_user_interaction(result["items"], viewer_id, post_ids)
    return result


def _enrich_user_interaction(items: list, viewer_id: int, post_ids: list):
    """二次查询当前用户对列表中帖子的点赞/收藏状态"""
    # 简单做法：逐个查询 get_post 的内部状态太重，改用 plaza_manager 内部方法
    from zhouyi.foundation.database import SessionLocal, DBPlazaLike, DBPlazaFavorite
    db = SessionLocal()
    try:
        liked_set = {r[0] for r in db.query(DBPlazaLike.target_id)
                     .filter(DBPlazaLike.user_id == viewer_id,
                             DBPlazaLike.target_type == "post",
                             DBPlazaLike.target_id.in_(post_ids)).all()}
        fav_set = {r[0] for r in db.query(DBPlazaFavorite.post_id)
                   .filter(DBPlazaFavorite.user_id == viewer_id,
                           DBPlazaFavorite.post_id.in_(post_ids)).all()}
        for p in items:
            p["is_liked"] = p["id"] in liked_set
            p["is_favorited"] = p["id"] in fav_set
    finally:
        db.close()


@router.get("/plaza/posts/{post_id}")
def get_post(
    post_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """帖子详情（浏览量自动+1，附带点赞/收藏状态）"""
    viewer_id = current_user.id if current_user else 0
    post = plaza_manager.get_post(post_id, viewer_user_id=viewer_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在或已删除")
    return post


@router.post("/plaza/posts")
def create_post(
    req: CreatePostRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """发布新帖子。已登录使用 JWT 用户信息；未登录使用演示用户 + 自定义昵称。"""
    if current_user:
        user_id = current_user.id
        author_name = current_user.username
        author_avatar = current_user.username[:1].upper()
    else:
        user_id = 0
        author_name = (req.author_name_override or "游客").strip() or "游客"
        author_avatar = author_name[:1].upper() if author_name else "游"

    result = plaza_manager.create_post(
        user_id=user_id,
        author_name=author_name,
        author_avatar=author_avatar,
        topic_code=req.topic_code,
        title=req.title,
        content=req.content,
        engine_type=req.engine_type,
        content_images=req.content_images,
        attach_record_id=req.attach_record_id,
        attach_record_data=req.attach_record_data,
        tags=req.tags,
    )
    if not result:
        raise HTTPException(status_code=400, detail="发帖失败，请检查必填字段")
    return {"message": "发布成功", "post": result}


@router.delete("/plaza/posts/{post_id}")
def delete_post(
    post_id: int,
    current_user: User = Depends(get_optional_user),
):
    """删除自己的帖子（软删除）"""
    if not current_user:
        raise HTTPException(status_code=401, detail="需要登录")
    ok = plaza_manager.delete_post(post_id, user_id=current_user.id)
    if not ok:
        raise HTTPException(status_code=403, detail="删除失败：不是帖子作者或帖子不存在")
    return {"message": "删除成功"}


# ============================================================
# 评论
# ============================================================

@router.get("/plaza/posts/{post_id}/comments")
def list_comments(
    post_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    result = plaza_manager.list_comments(post_id, page=page, page_size=page_size)
    return result


@router.post("/plaza/posts/{post_id}/comments")
def create_comment(
    post_id: int,
    req: CreateCommentRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """发评论。已登录/未登录（游客）均可。"""
    if current_user:
        user_id = current_user.id
        author_name = current_user.username
        author_avatar = current_user.username[:1].upper()
    else:
        user_id = 0
        author_name = (req.author_name_override or "游客").strip() or "游客"
        author_avatar = author_name[:1].upper() if author_name else "游"

    result = plaza_manager.create_comment(
        post_id=post_id,
        user_id=user_id,
        author_name=author_name,
        author_avatar=author_avatar,
        content=req.content,
        parent_id=req.parent_id,
        reply_to_user_id=req.reply_to_user_id,
        reply_to_user_name=req.reply_to_user_name,
    )
    if not result:
        raise HTTPException(status_code=400, detail="评论失败：帖子不存在或内容为空")
    return {"message": "评论成功", "comment": result}


@router.delete("/plaza/comments/{comment_id}")
def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_optional_user),
):
    """删除自己的评论"""
    if not current_user:
        raise HTTPException(status_code=401, detail="需要登录")
    ok = plaza_manager.delete_comment(comment_id, user_id=current_user.id)
    if not ok:
        raise HTTPException(status_code=403, detail="删除失败：不是评论作者或评论不存在")
    return {"message": "删除成功"}


# ============================================================
# 点赞 / 收藏
# ============================================================

@router.post("/plaza/like")
def toggle_like(
    req: ToggleLikeRequest,
    current_user: User = Depends(get_optional_user),
):
    """点赞 / 取消点赞。切换操作，返回当前状态。"""
    if not current_user:
        raise HTTPException(status_code=401, detail="需要登录后才能点赞")
    result = plaza_manager.toggle_like(
        user_id=current_user.id, target_type=req.target_type, target_id=req.target_id,
    )
    if "error" in result and result["error"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/plaza/favorite")
def toggle_favorite(
    req: ToggleFavoriteRequest,
    current_user: User = Depends(get_optional_user),
):
    """收藏 / 取消收藏。切换操作。"""
    if not current_user:
        raise HTTPException(status_code=401, detail="需要登录后才能收藏")
    result = plaza_manager.toggle_favorite(user_id=current_user.id, post_id=req.post_id)
    if "error" in result and result["error"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/plaza/favorites")
def list_favorites(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_optional_user),
):
    """我收藏的帖子列表"""
    if not current_user:
        raise HTTPException(status_code=401, detail="需要登录")
    return plaza_manager.list_my_favorites(
        user_id=current_user.id, page=page, page_size=page_size,
    )


# ============================================================
# 排行榜
# ============================================================

@router.get("/plaza/ranking/hot_posts")
def hot_posts(limit: int = Query(10, ge=1, le=50)):
    """热门帖子榜"""
    items = plaza_manager.get_hot_posts(limit=limit)
    return {"items": items, "total": len(items)}


@router.get("/plaza/ranking/active_users")
def active_users(limit: int = Query(10, ge=1, le=50)):
    """活跃用户榜"""
    items = plaza_manager.get_active_users(limit=limit)
    return {"items": items, "total": len(items)}
