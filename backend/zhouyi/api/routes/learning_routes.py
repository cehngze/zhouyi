"""课堂/学习 API 路由 — 天玑课堂

接口清单：
  GET  /learning/engines                术数体系列表（带学习进度）
  GET  /learning/engines/{engine_id}    单体系详情
  GET  /learning/engines/{engine_id}/courses   5大板块课程 + 每课时进度
  GET  /learning/engines/{engine_id}/courses/{course_id}/lessons/{lesson_id}   单课时详情
  GET  /learning/recent                 最近学习（用户最近访问的体系，最多 limit 条）
  GET  /learning/my-engines             我的课程（用户所有产生过学习进度的体系，progress>0）
  POST /learning/activity               记录访问某体系（用于最近学习）
  POST /learning/progress               更新课时进度
  POST /learning/progress/complete      标记完成
  POST /learning/progress/incomplete    撤销完成
  GET  /learning/progress               查询进度列表（批量）
  DELETE /learning/progress             清空进度
  GET  /learning/glossary               术语词典
  GET  /learning/cases                  案例库
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Optional

from zhouyi.features.learning import learning_manager
from zhouyi.auth.authentication import get_optional_user
from zhouyi.auth.models import User
from zhouyi.auth.permissions import permission_checker
from zhouyi.auth.payment import is_paid_engine

router = APIRouter(tags=["learning"])

# 演示用户 ID：user_id=0 表示未登录/演示模式（进度仍会被保存）
DEMO_USER_ID = 0


def _check_learning_access(current_user: Optional[User], engine_id: str) -> None:
    """付费板块需要登录且已购买（或管理员），免费板块开放访问"""
    if not is_paid_engine(engine_id):
        return
    if current_user is None:
        raise HTTPException(status_code=401, detail="请先登录后学习付费课程")
    if not permission_checker.can_access_engine_learning(current_user, engine_id):
        raise HTTPException(status_code=403, detail="该板块为付费课程，请先购买")


class UpdateProgressRequest(BaseModel):
    engine_id: str
    lesson_id: str
    progress: float = 0.0
    completed: int = 0


class ActivityRequest(BaseModel):
    engine_id: str


class LessonActionRequest(BaseModel):
    engine_id: str
    lesson_id: str


# ============================================================
# 课程 / 课时查询
# ============================================================

@router.get("/learning/engines")
def list_engines(
    section: Optional[str] = Query(None, description="命理术数/风水阳宅/周易预测"),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """术数体系列表（含学习进度统计）"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    engines = learning_manager.list_engines(section=section, user_id=user_id)
    return {"engines": engines, "total": len(engines)}


@router.get("/learning/recent")
def get_recent(
    limit: int = Query(10, ge=1, le=50, description="最多返回条数，默认10"),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """最近学习：用户最近访问过的术数体系（按时间倒序，最多 limit 条）"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    engines = learning_manager.get_recent_engines(user_id=user_id, limit=limit)
    return {"engines": engines, "total": len(engines)}


@router.get("/learning/my-engines")
def get_my_engines(
    current_user: Optional[User] = Depends(get_optional_user),
):
    """我的课程：用户所有产生过学习进度的术数体系（整体 progress > 0）"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    engines = learning_manager.get_my_engines(user_id=user_id)
    return {"engines": engines, "total": len(engines)}


@router.get("/learning/engines/{engine_id}")
def get_engine(
    engine_id: str,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """单体系详情"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    engine = learning_manager.get_engine(engine_id, user_id=user_id)
    if not engine:
        raise HTTPException(status_code=404, detail="术数体系不存在")
    return engine


@router.get("/learning/engines/{engine_id}/courses")
def get_engine_courses(
    engine_id: str,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """取 5 大板块课程及每课时完成情况"""
    _check_learning_access(current_user, engine_id)
    user_id = current_user.id if current_user else DEMO_USER_ID
    courses = learning_manager.get_engine_courses(engine_id, user_id=user_id)
    if not courses:
        raise HTTPException(status_code=404, detail="术数体系不存在")
    return {"engine_id": engine_id, "courses": courses}


@router.get("/learning/engines/{engine_id}/courses/{course_id}/lessons/{lesson_id}")
def get_lesson(
    engine_id: str,
    course_id: str,
    lesson_id: str,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """单课时详情 + 学习进度"""
    _check_learning_access(current_user, engine_id)
    user_id = current_user.id if current_user else DEMO_USER_ID
    lesson = learning_manager.get_lesson(engine_id, course_id, lesson_id, user_id=user_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="课时不存在")
    return lesson


# ============================================================
# 学习进度
# ============================================================

@router.post("/learning/progress")
def update_progress(
    req: UpdateProgressRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """更新/插入某课时的学习进度"""
    if not req.engine_id or not req.lesson_id:
        raise HTTPException(status_code=400, detail="engine_id / lesson_id 不能为空")
    user_id = current_user.id if current_user else DEMO_USER_ID
    ok = learning_manager.update_progress(
        user_id=user_id,
        engine_id=req.engine_id,
        lesson_id=req.lesson_id,
        progress=req.progress,
        completed=req.completed,
    )
    if not ok:
        raise HTTPException(status_code=500, detail="保存学习进度失败")
    return {"message": "保存成功"}


@router.post("/learning/activity")
def touch_activity(
    req: ActivityRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """记录用户访问某术数体系（用于「最近学习」）"""
    if not req.engine_id:
        raise HTTPException(status_code=400, detail="engine_id 不能为空")
    user_id = current_user.id if current_user else DEMO_USER_ID
    ok = learning_manager.touch_activity(user_id=user_id, engine_id=req.engine_id)
    if not ok:
        raise HTTPException(status_code=500, detail="记录访问失败")
    return {"message": "已记录"}


@router.post("/learning/progress/complete")
def mark_completed(
    req: LessonActionRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """标记某课时为已完成"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    ok = learning_manager.mark_completed(user_id, req.engine_id, req.lesson_id)
    if not ok:
        raise HTTPException(status_code=500, detail="标记失败")
    return {"message": "已标记完成"}


@router.post("/learning/progress/incomplete")
def mark_incomplete(
    req: LessonActionRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """撤销某课时的完成标记"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    ok = learning_manager.mark_incomplete(user_id, req.engine_id, req.lesson_id)
    if not ok:
        raise HTTPException(status_code=500, detail="撤销失败")
    return {"message": "已撤销完成标记"}


@router.get("/learning/progress")
def list_progress(
    engine_id: Optional[str] = Query(None),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """批量查询该用户的学习进度（扁平化列表）"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    data = learning_manager.list_progress(user_id=user_id, engine_id=engine_id)
    return {"progress": data, "total": len(data)}


@router.delete("/learning/progress")
def reset_progress(
    engine_id: Optional[str] = Query(None),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """清空学习进度（重置全部或某体系）"""
    user_id = current_user.id if current_user else DEMO_USER_ID
    ok = learning_manager.reset_progress(user_id=user_id, engine_id=engine_id)
    if not ok:
        raise HTTPException(status_code=500, detail="重置失败")
    return {"message": "已清空进度"}


# ============================================================
# 百科 / 案例
# ============================================================

@router.get("/learning/glossary")
def get_glossary():
    """精选 40 条高频术语词典"""
    return {"glossary": learning_manager.get_glossary()}


@router.get("/learning/cases")
def get_cases(
    engine_id: Optional[str] = Query(None),
):
    """案例库（可按体系过滤）"""
    cases = learning_manager.get_cases(engine_id=engine_id)
    return {"cases": cases, "total": len(cases)}
