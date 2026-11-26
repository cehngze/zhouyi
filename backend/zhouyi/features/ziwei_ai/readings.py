"""命盘所有权、解读会话、流式消息和报告共用的数据访问层。"""
import asyncio
import hashlib
import json
from datetime import datetime, timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import or_, select, update

from zhouyi.engines.base import EngineInput
from zhouyi.engines.ziwei.engine import ZiweiEngine
from zhouyi.foundation.database import DBDivinationRecord, SessionLocal, json_loads
from zhouyi.features.ziwei_ai.context import PROMPT_VERSION
from zhouyi.features.ziwei_ai.models import ReadingMessage, ReadingSession
from zhouyi.features.ziwei_ai.provider import ModelError, check_citations, model_events


def own_record(db, record_id, user):
    row = db.scalar(select(DBDivinationRecord).where(DBDivinationRecord.id == record_id,
                    DBDivinationRecord.user_id == user.id, DBDivinationRecord.engine_type == "ziwei"))
    if row is None:
        raise HTTPException(404, "紫微命盘不存在或无权访问")
    return row


def verified_chart(record):
    inputs = json_loads(record.input_data)
    result = json_loads(record.result_data)
    saved = result.get("source_chart") if isinstance(result, dict) else None
    if not isinstance(inputs, dict) or not isinstance(saved, dict):
        raise HTTPException(422, "此记录缺少原生命盘，请重新排盘")
    # 通用记录保存接口接受客户端快照。通过原生服务重新取事实，防止人为编辑的星曜进入规则和 AI。
    try:
        chart = ZiweiEngine().cast(EngineInput(data=inputs)).raw_data["source_chart"]
    except (ValueError, TypeError) as err:
        raise HTTPException(422, "历史出生资料不能用于当前排盘") from err
    except RuntimeError as err:
        raise HTTPException(503, "本地紫微计算服务不可用") from err
    keys = ("year", "month", "day", "hour", "gender")
    birth = saved.get("birthInfo")
    if not isinstance(birth, dict) or any(birth.get(k) != chart["birthInfo"].get(k) for k in keys):
        raise HTTPException(409, "历史命盘与记录中的排盘资料不一致")
    return chart, inputs.get("school_config") or {}


def own_session(db, session_id, user):
    row = db.get(ReadingSession, session_id)
    if not row:
        raise HTTPException(404, "解读会话不存在或无权访问")
    record = own_record(db, row.record_id, user)
    if row.active_turn and row.lease_until and row.lease_until < datetime.utcnow():
        expired = row.active_turn
        reclaimed = db.execute(update(ReadingSession).where(ReadingSession.id == row.id,
                               ReadingSession.active_turn == expired, ReadingSession.lease_until < datetime.utcnow())
                               .values(active_turn=None, lease_until=None))
        if reclaimed.rowcount:
            db.execute(update(ReadingMessage).where(ReadingMessage.turn == expired, ReadingMessage.status == "pending")
                       .values(status="interrupted"))
        db.commit()
    return row, record


def message_rows(db, sid):
    return db.scalars(select(ReadingMessage).where(ReadingMessage.session_id == sid)
                      .order_by(ReadingMessage.id)).all()


def session_view(row, messages=None):
    item = {"id": row.id, "record_id": row.record_id, "title": row.title, "status": row.status,
            "created_at": row.created_at}
    if messages is not None:
        item["messages"] = [{"id": m.id, "role": m.role, "content": m.content, "status": m.status,
                              "sources": m.sources or [], "model": m.model, "usage": m.usage} for m in messages]
    return item


def begin_turn(db, row, question, messages, refs, config, previous_id):
    now = datetime.utcnow()
    turn = str(uuid4())
    # 秒级读超时 + 90 秒总时限小于租期；异常退出的进程不会永久锁死会话。
    writable = db.execute(update(ReadingSession).where(ReadingSession.id == row.id,
        ReadingSession.status == "open", or_(ReadingSession.active_turn.is_(None), ReadingSession.lease_until < now))
        .values(active_turn=turn, lease_until=now + timedelta(minutes=3)))
    if writable.rowcount != 1:
        raise HTTPException(409, "会话已结束或已有回答正在生成")
    latest = db.scalar(select(ReadingMessage.id).where(ReadingMessage.session_id == row.id)
                       .order_by(ReadingMessage.id.desc()).limit(1))
    if latest != previous_id:
        db.rollback()
        raise HTTPException(409, "会话有新消息，请刷新后重试")
    db.execute(update(ReadingMessage).where(ReadingMessage.session_id == row.id, ReadingMessage.status == "pending")
               .values(status="interrupted"))
    digest = hashlib.sha256(json.dumps([PROMPT_VERSION, config[2], messages], sort_keys=True,
                                       ensure_ascii=False).encode()).hexdigest()
    cached = db.scalar(select(ReadingMessage).join(ReadingSession, ReadingSession.id == ReadingMessage.session_id)
        .where(ReadingSession.record_id == row.record_id, ReadingMessage.context_hash == digest,
               ReadingMessage.status == "complete", ReadingMessage.role == "assistant")
        .order_by(ReadingMessage.id.desc()).limit(1))
    replay = (cached.content, cached.model) if cached else None
    db.add(ReadingMessage(session_id=row.id, turn=turn, role="user", content=question, status="pending"))
    db.add(ReadingMessage(session_id=row.id, turn=turn, role="assistant", content="", status="pending",
                          sources=refs, model=config[2], context_hash=digest))
    if previous_id is None:
        row.title = question[:64]
    db.commit()
    return turn, replay


def finish_turn(sid, turn, status, text, usage, model):
    with SessionLocal.begin() as db:
        changed = db.execute(update(ReadingSession).where(ReadingSession.id == sid, ReadingSession.active_turn == turn)
                             .values(active_turn=None, lease_until=None))
        if changed.rowcount != 1:
            return
        db.execute(update(ReadingMessage).where(ReadingMessage.turn == turn, ReadingMessage.role == "user")
                   .values(status=status))
        db.execute(update(ReadingMessage).where(ReadingMessage.turn == turn, ReadingMessage.role == "assistant")
                   .values(status=status, content=text, usage=usage, model=model))


def event(name, payload):
    return "event: " + name + "\ndata: " + json.dumps(payload, ensure_ascii=False) + "\n\n"


async def stream_answer(sid, turn, messages, sources, config, replay):
    answer, pending = "", ""
    usage = {}
    model = config[2]
    state = "interrupted"
    try:
        if replay is not None:
            answer, model = replay
            usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
            yield event("delta", {"text": answer})
        else:
            async with asyncio.timeout(90):
                async for kind, part in model_events(messages, config):
                    if kind == "model":
                        model = part
                        continue
                    if kind == "usage":
                        usage = part
                        continue
                    pending += part
                    if len(answer) + len(pending) > 24000:
                        raise ModelError("回答超过长度限制")
                    # 在发给浏览器之前核验整段出处；跨流分片的引用也要完整验证。
                    while "\n" in pending:
                        line, pending = pending.split("\n", 1)
                        check_citations(line, sources)
                        answer += line + "\n"
                        yield event("delta", {"text": line + "\n"})
            if pending:
                check_citations(pending, sources)
                answer += pending
                yield event("delta", {"text": pending})
        finish_turn(sid, turn, "complete", answer, usage, model)
        state = "complete"
        yield event("done", {"usage": usage or None, "cached": replay is not None, "sources": sources})
    except (ModelError, TimeoutError) as exc:
        detail = exc.detail if isinstance(exc, ModelError) else "DeepSeek 回答超时"
        finish_turn(sid, turn, "failed", detail, usage, model)
        state = "failed"
        yield event("error", {"detail": detail})
    finally:
        if state == "interrupted":
            finish_turn(sid, turn, state, "输出中断，请重新提问", usage, model)
