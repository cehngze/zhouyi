"""紫微工作台 API，个人资源鉴权沿用现有 JWT 与命盘归属。"""
from datetime import datetime
import os

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from zhouyi.auth.authentication import get_current_user
from zhouyi.auth.models import User
from zhouyi.foundation.database import get_db
from zhouyi.features.ziwei_ai.context import select_context
from zhouyi.features.ziwei_ai.models import ReadingMessage, ReadingReport, ReadingSession, KnowledgeSearch
from zhouyi.features.ziwei_ai.provider import configuration, ModelError
from zhouyi.features.ziwei_ai.readings import (
    begin_turn, message_rows, own_record, own_session, session_view, stream_answer, verified_chart,
)
from zhouyi.features.ziwei_ai.report import render_report
from zhouyi.features.ziwei_dataset import lookup_chart
from zhouyi.features.ziwei_knowledge import knowledge_context, search_knowledge
from zhouyi.features.ziwei_rules import analyze_rules
from zhouyi.utils.rate_limit import SlidingWindowRateLimiter

router = APIRouter(prefix="/ziwei/interpretation", tags=["ziwei-interpretation"])
ai_limit = SlidingWindowRateLimiter(max_attempts=12, window_seconds=60)


class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=1200)


class ReportOptions(BaseModel):
    session_id: int | None = None


@router.get("/ai-status")
def ai_status(user: User = Depends(get_current_user)):
    """仅查看本机配置状态，不向供应商发出探测请求。"""
    return {"configured": bool(os.getenv("DEEPSEEK_API_KEY", "").strip())}


@router.get("/records/{record_id}/dimensions")
def dimensions(record_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chart, school = verified_chart(own_record(db, record_id, user))
    return lookup_chart(chart, school)


@router.get("/records/{record_id}/rules")
def rules(record_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chart, _ = verified_chart(own_record(db, record_id, user))
    return analyze_rules(chart)


@router.get("/records/{record_id}/palaces/{branch}/evidence")
def palace_evidence(record_id: int, branch: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not 0 <= branch <= 11:
        raise HTTPException(422, "宫位地支序号须为 0—11")
    chart, _ = verified_chart(own_record(db, record_id, user))
    palace = next(p for p in chart["palaces"] if p["branch"] == branch)
    analysis = analyze_rules(chart)
    names = [s["name"] for s in palace["stars"] if s["type"] == "major"]
    topics = [palace["name"], *names]
    topics += ["化"+s["siHua"] for s in palace["stars"] if s.get("siHua")]
    topics += [r["rule_name"] for r in analysis["rules"] if palace["name"] in r["palaces"]]
    return {"palace": palace["name"], "links": [
        {"query": q, "relationship": "keyword_match", "sources": search_knowledge(q, limit=2)["results"]}
        for q in dict.fromkeys(topics)]}


@router.get("/knowledge")
def knowledge(q: str = Query(min_length=1, max_length=200), limit: int = Query(8, ge=1, le=30),
              star: str | None = Query(None, max_length=24), palace: str | None = Query(None, max_length=24),
              pattern: str | None = Query(None, max_length=64),
              sihua: str | None = Query(None, max_length=8), edition: str | None = Query(None, max_length=100),
              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    found = search_knowledge(q, limit=limit, star=star, palace=palace, pattern=pattern, sihua=sihua, edition=edition)
    db.add(KnowledgeSearch(user_id=user.id, query=q, source_ids=[r["source_id"] for r in found["results"]]))
    db.commit()
    return {k: v for k, v in found.items() if k != "results"} | {"items": found["results"]}


@router.get("/knowledge/{source_id}")
def source(source_id: str, user: User = Depends(get_current_user)):
    value = knowledge_context(source_id)
    if value is None:
        raise HTTPException(404, "古籍段落不存在")
    return value


@router.post("/records/{record_id}/sessions", status_code=201)
def new_session(record_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    own_record(db, record_id, user)
    row = ReadingSession(record_id=record_id)
    db.add(row)
    db.commit()
    return session_view(row, [])


@router.get("/records/{record_id}/sessions")
def sessions(record_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    own_record(db, record_id, user)
    rows = db.scalars(select(ReadingSession).where(ReadingSession.record_id == record_id)
                      .order_by(ReadingSession.id.desc()))
    return {"items": [session_view(row) for row in rows]}


@router.get("/sessions/{sid}")
def session(sid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row, _ = own_session(db, sid, user)
    return session_view(row, message_rows(db, sid))


@router.patch("/sessions/{sid}")
def close_session(sid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row, _ = own_session(db, sid, user)
    changed = db.execute(update(ReadingSession).where(ReadingSession.id == sid,
        or_(ReadingSession.active_turn.is_(None), ReadingSession.lease_until < datetime.utcnow()))
        .values(status="closed", active_turn=None, lease_until=None))
    if not changed.rowcount:
        raise HTTPException(409, "请等待本轮回答结束")
    db.commit()
    return session_view(row, message_rows(db, sid))


@router.post("/sessions/{sid}/messages")
def ask(sid: int, body: Ask, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row, record = own_session(db, sid, user)
    question = body.question.strip()
    if not question:
        raise HTTPException(422, "问题不能为空")
    if row.status != "open":
        raise HTTPException(409, "会话已结束")
    try:
        config = configuration()
    except ModelError as exc:
        raise HTTPException(exc.status, exc.detail) from exc
    if not ai_limit.allow(str(user.id)):
        raise HTTPException(429, "模型调用频率受限，请稍后再试", headers={"Retry-After": "60"})
    chart, school = verified_chart(record)
    last_id = db.scalar(select(ReadingMessage.id).where(ReadingMessage.session_id == sid)
                        .order_by(ReadingMessage.id.desc()).limit(1))
    rows = db.scalars(select(ReadingMessage).where(ReadingMessage.session_id == sid, ReadingMessage.status == "complete")
                      .order_by(ReadingMessage.id.desc()).limit(6)).all()
    history = [{"role": m.role, "content": m.content} for m in reversed(rows)]
    data = lookup_chart(chart, school)
    messages, refs = select_context(question, history, chart, data, analyze_rules(chart), search_knowledge)
    # 当前命盘的实际配置与数据集来源口径分别提供，避免合并 QS 与 XD2。
    actual_brightness = school.get("brightnessSchool", "QS")
    if actual_brightness == "default":
        actual_brightness = "QS"
    messages[1]["content"] += f"\n本盘排盘口径 {actual_brightness} / {school.get('leapMonth', 'split')}"
    turn, replay = begin_turn(db, row, question, messages, refs, config, last_id)
    return StreamingResponse(stream_answer(sid, turn, messages, refs, config, replay),
                             media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


def report_view(report):
    return {"id": report.id, "record_id": report.record_id, "versions": report.versions,
            "markdown": report.markdown, "created_at": report.created_at}


@router.post("/records/{record_id}/reports", status_code=201)
def new_report(record_id: int, body: ReportOptions, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record = own_record(db, record_id, user)
    messages = []
    if body.session_id is not None:
        row, _ = own_session(db, body.session_id, user)
        if row.record_id != record_id:
            raise HTTPException(409, "会话与报告的命盘不一致")
        messages = message_rows(db, row.id)
    chart, school = verified_chart(record)
    data = lookup_chart(chart, school)
    analysis = analyze_rules(chart)
    sources = {s["source_id"]: s for m in messages if m.status == "complete" for s in (m.sources or [])}
    if not sources:
        result = search_knowledge("命宫", limit=3)
        sources = {s["source_id"]: s for s in result["results"]}
    markdown, versions = render_report(chart, school, data, analysis, list(sources.values()), messages)
    report = ReadingReport(record_id=record_id, markdown=markdown, versions=versions, chart_snapshot=chart)
    db.add(report)
    db.commit()
    return report_view(report)


@router.get("/records/{record_id}/reports")
def reports(record_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    own_record(db, record_id, user)
    rows = db.execute(select(ReadingReport.id, ReadingReport.created_at).where(ReadingReport.record_id == record_id)
                      .order_by(ReadingReport.id.desc()))
    return {"items": [{"id": rid, "created_at": created} for rid, created in rows]}


@router.get("/reports/{report_id}")
def report(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(ReadingReport, report_id)
    if item is None:
        raise HTTPException(404, "报告不存在或无权访问")
    own_record(db, item.record_id, user)
    return report_view(item)
