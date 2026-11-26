"""解读业务的增量表，随既有 Base.metadata.create_all 创建。"""
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String, Text

from zhouyi.foundation.database import Base


class ReadingSession(Base):
    __tablename__ = "ziwei_reading_sessions"
    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey("divination_records.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(120), nullable=False, default="命盘解读")
    status = Column(String(12), nullable=False, default="open")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    # 原子租约防止同一会话同时向模型发送两个不同的历史窗口。
    active_turn = Column(String(36))
    lease_until = Column(DateTime)


class ReadingMessage(Base):
    __tablename__ = "ziwei_reading_messages"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("ziwei_reading_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    turn = Column(String(36), index=True, nullable=False)
    role = Column(String(12), nullable=False)
    content = Column(Text, nullable=False, default="")
    status = Column(String(20), nullable=False)
    model = Column(String(100))
    usage = Column(JSON)
    sources = Column(JSON)
    context_hash = Column(String(64), index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class ReadingReport(Base):
    __tablename__ = "ziwei_reading_reports"
    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey("divination_records.id", ondelete="CASCADE"), index=True, nullable=False)
    chart_snapshot = Column(JSON, nullable=False)
    versions = Column(JSON, nullable=False)
    markdown = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class KnowledgeSearch(Base):
    __tablename__ = "ziwei_knowledge_searches"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    query = Column(String(200), nullable=False)
    source_ids = Column(JSON, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
