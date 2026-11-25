"""
统一数据库层 (SQLAlchemy ORM)
- 支持 SQLite / MySQL 双后端切换
- MySQL 与 SQLite 语法差异在此层统一处理 (AUTOINCREMENT → AUTO_INCREMENT、TEXT 类型兼容等)
- 优雅降级：MySQL 连接失败时自动回退到 SQLite，并给出提示
"""

import json
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Text, DateTime,
    ForeignKey, Boolean, Index, event, text,
)
from sqlalchemy.types import JSON as SAJSON
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import SQLAlchemyError

from zhouyi.config import (
    DATABASE_URL, DB_BACKEND, MYSQL_DATABASE, BASE_DIR,
    SQLALCHEMY_POOL_SIZE, SQLALCHEMY_MAX_OVERFLOW, SQLALCHEMY_POOL_RECYCLE,
)
from zhouyi.utils.logger import logger


# ============================================
# SQLAlchemy Engine / Session
# ============================================

def _build_sqlite_engine():
    """构建 SQLite Engine（降级用）"""
    # 显式配置了 sqlite 的 DATABASE_URL 时优先使用；否则回退默认路径
    sqlite_url = (
        DATABASE_URL
        if DATABASE_URL.startswith("sqlite")
        else f"sqlite:///{BASE_DIR / 'zhouyi.db'}"
    )
    kwargs = {"echo": False, "future": True, "connect_args": {"check_same_thread": False}}
    eng = create_engine(sqlite_url, **kwargs)

    # SQLite WAL + 外键
    @event.listens_for(eng, "connect")
    def _fk_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
        except Exception:
            pass
        cursor.close()

    return eng, sqlite_url


def _build_mysql_engine(url):
    """构建 MySQL Engine"""
    kwargs = {
        "echo": False, "future": True,
        "pool_size": SQLALCHEMY_POOL_SIZE,
        "max_overflow": SQLALCHEMY_MAX_OVERFLOW,
        "pool_recycle": SQLALCHEMY_POOL_RECYCLE,
        "pool_pre_ping": True,
    }
    if "charset" not in url.lower():
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}charset=utf8mb4"
    eng = create_engine(url, **kwargs)
    return eng, url


# ============================================
# 自动建库（MySQL 模式）+ 连接可用探测
# ============================================
_MYSQL_READY = False
_USES_MYSQL = False

if DB_BACKEND.lower() == "mysql":
    try:
        import pymysql  # noqa: 提前验证可用
        from zhouyi.config import MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_CHARSET
        # 1) 直连 MySQL Server 尝试建库
        try:
            _conn = pymysql.connect(
                host=MYSQL_HOST, port=MYSQL_PORT,
                user=MYSQL_USER, password=MYSQL_PASSWORD,
                charset=MYSQL_CHARSET,
                connect_timeout=5,
            )
            with _conn.cursor() as _cur:
                _cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}` "
                    f"DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                )
            _conn.commit()
            _conn.close()
            logger.info(f"[MySQL] 数据库 {MYSQL_DATABASE} 已就绪")
            _MYSQL_READY = True
        except Exception as _e:
            logger.warning(f"[MySQL] 连接/建库失败: {_e}")
    except ImportError:
        logger.error("[MySQL] PyMySQL 未安装，请先 pip install pymysql cryptography")
else:
    logger.info("[DB] 配置为 SQLite 模式")

# 2) 创建 Engine（MySQL 探测失败时自动降级到 SQLite）
if DB_BACKEND.lower() == "mysql" and _MYSQL_READY:
    try:
        engine, _ENGINE_URL = _build_mysql_engine(DATABASE_URL)
        # 探测连接是否真正可用
        with engine.connect() as _c:
            _c.execute(text("SELECT 1"))
        _USES_MYSQL = True
        logger.info(f"[DB] 已连接 MySQL: {_ENGINE_URL.split('@')[-1] if '@' in _ENGINE_URL else _ENGINE_URL}")
    except Exception as _e:
        logger.warning(f"[MySQL] 连接测试失败，自动降级到 SQLite: {_e}")
        engine, _ENGINE_URL = _build_sqlite_engine()
else:
    engine, _ENGINE_URL = _build_sqlite_engine()

if not _USES_MYSQL:
    logger.info(f"[DB] 使用 SQLite: {_ENGINE_URL}")

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

# ============================================
# ORM 基类
# ============================================
Base = declarative_base()


# 兼容字段：JSON/SQLite 直接存 TEXT，MySQL 用 JSON 类型
def _json_column(default_factory=None):
    """跨后端 JSON 列：SQLite 存 TEXT(JSON 字符串), MySQL 用原生 JSON"""
    if DATABASE_URL.startswith("mysql"):
        return Column(SAJSON, nullable=True)
    return Column(Text, nullable=True)


# ============================================
# ORM Models
# ============================================

class DBUser(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(128), unique=True, nullable=True, index=True)
    phone = Column(String(32), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    permission_level = Column(String(32), default="free", nullable=False)
    subscription_expires = Column(DateTime, nullable=True)   # 订阅到期时间
    purchased_engines = Column(Text, nullable=True, default="[]")  # JSON 数组：已购术数板块
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DBDivinationRecord(Base):
    """排盘记录表

    注：user_id 不设外键约束，支持演示用户(user_id=0)和未登录场景
    customer_id 关联 DBCustomer.id，可空（不绑定档案的排盘）
    """
    __tablename__ = "divination_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)  # 0=演示用户
    customer_id = Column(Integer, nullable=True, index=True)  # 关联档案，可空
    engine_type = Column(String(32), nullable=False, index=True)
    input_data = Column(Text, nullable=False)      # JSON String
    result_data = Column(Text, nullable=True)      # JSON String
    analysis_data = Column(Text, nullable=True)    # JSON String
    report_data = Column(Text, nullable=True)      # JSON String
    question = Column(String(512), nullable=True)
    tags = Column(String(255), nullable=True)
    is_favorite = Column(Integer, default=0)       # 0/1
    is_public = Column(Integer, default=0, nullable=False)  # 0 私密 / 1 分享到云案例
    feedback = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class DBCustomer(Base):
    """客户管理表（命理师场景）

    注：user_id 不设外键约束，支持演示用户(user_id=0)和未登录场景
    """
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)  # 0=演示用户
    name = Column(String(64), nullable=True)
    gender = Column(String(8), nullable=True)
    birth_date = Column(String(32), nullable=True)
    birth_time = Column(String(32), nullable=True)
    birth_place = Column(String(128), nullable=True)
    contact = Column(String(128), nullable=True)
    notes = Column(Text, nullable=True)
    tags = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class DBPayment(Base):
    """付费记录表"""
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    payment_type = Column(String(32), nullable=False)
    amount = Column(Float, nullable=True)
    status = Column(String(32), default="pending")
    start_date = Column(String(32), nullable=True)
    end_date = Column(String(32), nullable=True)
    engine_id = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class DBLearningProgress(Base):
    """学习进度表

    注：user_id 不设外键约束，支持演示用户(user_id=0)和未登录场景
    lesson_id 采用 "{course_id}:{lesson_index}" 字符串格式，可直接关联 KnowledgeBase 课程
    """
    __tablename__ = "learning_progress"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)  # 0=演示用户
    engine_id = Column(String(32), nullable=False, index=True)
    lesson_id = Column(String(64), nullable=False, index=True)
    progress = Column(Float, default=0.0)       # 0.0 ~ 1.0
    completed = Column(Integer, default=0)      # 0 / 1
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DBLearningActivity(Base):
    """学习历史/最近访问表

    记录用户最近访问过哪些术数体系（点击进入课程即记一笔），
    用于课堂页「最近学习」一级导航。user_id=0 表示演示用户。
    """
    __tablename__ = "learning_activity"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)  # 0=演示用户
    engine_id = Column(String(32), nullable=False, index=True)
    visit_count = Column(Integer, default=1)      # 累计访问次数
    last_visited_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================
# 广场社区模块
# ============================================

class DBPlazaTopic(Base):
    """话题分类表"""
    __tablename__ = "plaza_topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    topic_code = Column(String(32), unique=True, nullable=False, index=True)  # 如 zhouyi、bazi、all
    topic_name = Column(String(64), nullable=False)  # 如 周易占卜、四柱八字、全部
    topic_icon = Column(String(16), nullable=True)   # emoji 图标
    description = Column(String(255), nullable=True)
    sort_order = Column(Integer, default=0)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


class DBPlazaPost(Base):
    """广场帖子表

    注：user_id 不设外键约束，支持演示用户(user_id=0)场景
    """
    __tablename__ = "plaza_posts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)  # 0=演示用户
    author_name = Column(String(64), nullable=False)       # 发布时快照用户名
    author_avatar = Column(String(8), nullable=True)       # 首字母/emoji
    topic_code = Column(String(32), nullable=False, index=True)   # 所属话题分类
    engine_type = Column(String(32), nullable=True, index=True)   # 关联术数引擎（可选）
    title = Column(String(128), nullable=False)
    content = Column(Text, nullable=False)
    content_images = Column(Text, nullable=True, default="[]")    # JSON 数组：图片URL列表
    attach_record_id = Column(Integer, nullable=True)              # 关联排盘记录 ID（可选）
    attach_record_data = Column(Text, nullable=True)               # 排盘结果快照（JSON）
    view_count = Column(Integer, default=0)
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    favorite_count = Column(Integer, default=0)
    is_pinned = Column(Integer, default=0)      # 0/1 是否置顶
    is_essence = Column(Integer, default=0)     # 0/1 是否精华
    status = Column(String(16), default="published")   # published/deleted/hidden
    tags = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DBPlazaComment(Base):
    """帖子评论表"""
    __tablename__ = "plaza_comments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    post_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)  # 0=演示用户
    author_name = Column(String(64), nullable=False)
    author_avatar = Column(String(8), nullable=True)
    parent_id = Column(Integer, nullable=True, index=True)  # 上级评论ID，0为顶层
    reply_to_user_id = Column(Integer, nullable=True)
    reply_to_user_name = Column(String(64), nullable=True)
    content = Column(Text, nullable=False)
    like_count = Column(Integer, default=0)
    status = Column(String(16), default="published")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class DBPlazaLike(Base):
    """帖子/评论点赞表（用于去重）"""
    __tablename__ = "plaza_likes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    target_type = Column(String(16), nullable=False, index=True)  # post / comment
    target_id = Column(Integer, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (Index("idx_like_user_target", "user_id", "target_type", "target_id", unique=True),)


class DBPlazaFavorite(Base):
    """帖子收藏表"""
    __tablename__ = "plaza_favorites"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    post_id = Column(Integer, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (Index("idx_fav_user_post", "user_id", "post_id", unique=True),)


class DBPlazaAnnouncement(Base):
    """广场公告/活动表"""
    __tablename__ = "plaza_announcements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(128), nullable=False)
    content = Column(Text, nullable=True)
    banner_image = Column(String(255), nullable=True)
    link_url = Column(String(255), nullable=True)
    announce_type = Column(String(16), default="notice")  # notice/activity/update
    priority = Column(Integer, default=0)
    is_active = Column(Integer, default=1)
    start_at = Column(DateTime, nullable=True)
    end_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class DBRefreshToken(Base):
    """refresh token 表：支持吊销与轮换"""
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    jti = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    revoked = Column(Integer, default=0, nullable=False)  # 0 有效 / 1 已吊销
    created_at = Column(DateTime, default=datetime.utcnow)


class DBCoursePricing(Base):
    """课堂课程定价表（管理员可在后台动态修改）"""
    __tablename__ = "course_pricing"

    engine_id = Column(String(32), primary_key=True)
    name = Column(String(64), nullable=False)
    price = Column(Float, nullable=False, default=0.0)
    is_free = Column(Integer, nullable=False, default=1)  # 1 免费 / 0 付费
    updated_by = Column(String(64), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DBMediaCourse(Base):
    """媒体课程表（视频/音频/电子书/图片，由管理后台上传）"""
    __tablename__ = "media_courses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(128), nullable=False)
    description = Column(Text, nullable=True)
    course_type = Column(String(16), nullable=False)  # video/audio/ebook/image
    file_url = Column(String(512), nullable=False)
    cover_url = Column(String(512), nullable=True)
    price = Column(Float, nullable=False, default=0.0)
    is_free = Column(Integer, nullable=False, default=1)
    is_active = Column(Integer, nullable=False, default=1)
    sort_order = Column(Integer, nullable=False, default=0)
    parts = Column(Text, nullable=True)  # JSON: [{kind,url|content,title}]
    created_by = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================
# 初始化
# ============================================

def _migrate_user_columns(eng):
    """为已有 users 表追加新列（SQLite ALTER TABLE 兼容）"""
    from sqlalchemy import text, inspect
    insp = inspect(eng)
    if "users" not in insp.get_table_names():
        return
    existing = {c["name"] for c in insp.get_columns("users")}
    with eng.connect() as conn:
        if "subscription_expires" not in existing:
            conn.execute(text("ALTER TABLE users ADD COLUMN subscription_expires DATETIME"))
        if "purchased_engines" not in existing:
            conn.execute(text("ALTER TABLE users ADD COLUMN purchased_engines TEXT DEFAULT '[]'"))
        conn.commit()


def _migrate_record_columns(eng):
    """为已有 divination_records 表追加 is_public 列（SQLite ALTER TABLE 兼容）"""
    from sqlalchemy import text, inspect
    insp = inspect(eng)
    if "divination_records" not in insp.get_table_names():
        return
    existing = {c["name"] for c in insp.get_columns("divination_records")}
    if "is_public" not in existing:
        with eng.connect() as conn:
            conn.execute(
                text("ALTER TABLE divination_records ADD COLUMN is_public INTEGER DEFAULT 0")
            )
            conn.commit()


def _migrate_media_course_columns(eng):
    """media_courses 增加 parts 列，并把旧单文件课程迁移为三分类 + 单内容块"""
    from sqlalchemy import text, inspect
    from sqlalchemy.orm import Session
    insp = inspect(eng)
    if "media_courses" not in insp.get_table_names():
        return
    existing = {c["name"] for c in insp.get_columns("media_courses")}
    if "parts" not in existing:
        with eng.connect() as conn:
            conn.execute(text("ALTER TABLE media_courses ADD COLUMN parts TEXT"))
            conn.commit()

    session = Session(bind=eng)
    try:
        changed = False
        for row in session.query(DBMediaCourse).all():
            if row.parts:
                continue
            old_type = row.course_type or "ebook"
            if old_type == "html":
                part = {"kind": "html", "url": row.file_url, "title": ""}
                row.course_type = "ebook"
            elif old_type == "image":
                part = {"kind": "image", "url": row.file_url, "title": ""}
                row.course_type = "ebook"
            elif old_type in ("video", "audio"):
                part = {"kind": old_type, "url": row.file_url, "title": ""}
                row.course_type = old_type
            else:
                part = {"kind": "text", "content": row.description or row.title, "title": ""}
                row.course_type = "ebook"
            row.parts = json.dumps([part], ensure_ascii=False)
            changed = True
        if changed:
            session.commit()
            logger.info("[Media] 旧媒体课程已迁移为三分类多内容块结构")
    except Exception as e:
        logger.warning(f"[Media] 课程数据迁移跳过: {e}")
        session.rollback()
    finally:
        session.close()


def _init_plaza_seed_data(eng):
    """初始化广场模块种子数据：话题分类 + 示例公告"""
    from sqlalchemy.orm import Session
    session = Session(bind=eng)
    try:
        # 1. 话题分类（与 13 引擎对应 + 综合讨论）
        topics = [
            ("all", "全部", "🌐", "浏览广场全部动态", 0),
            ("zhouyi", "周易占卜", "🀄", "卦象、爻辞、动爻解读", 1),
            ("bazi", "四柱八字", "🎂", "命理、格局、大运流年", 2),
            ("ziwei", "紫微斗数", "⭐", "十二宫、十四主星", 3),
            ("qimen", "奇门遁甲", "🛡️", "遁甲排盘、八门九星", 4),
            ("liuyao", "六爻预测", "📜", "纳甲、世应、六亲", 5),
            ("daliuren", "大六壬", "🎯", "天地盘、九宗门", 6),
            ("xiaoliuren", "小六壬", "🔮", "马前课、六宫吉凶", 7),
            ("meihua", "梅花易数", "🌸", "体用、互变、万物类象", 8),
            ("number", "数字能量", "🔢", "灵数、八星、八十一数", 10),
            ("name", "姓名解析", "📝", "五格、三才、生肖宜忌", 11),
            ("face_palm", "面相手相", "👁️", "五官、手纹、十二宫", 12),
            ("fengshui", "风水阳宅", "🏠", "八宅、玄空、阳宅三要", 13),
            ("general", "综合讨论", "💬", "心得交流、互助问答", 99),
        ]
        existing_codes = {r[0] for r in session.query(DBPlazaTopic.topic_code).all()}
        for code, name, icon, desc, order in topics:
            if code in existing_codes:
                continue
            session.add(DBPlazaTopic(
                topic_code=code, topic_name=name, topic_icon=icon,
                description=desc, sort_order=order, is_active=1,
                created_at=datetime.utcnow(),
            ))
        # 2. 示例公告
        ann_count = session.query(DBPlazaAnnouncement).count()
        if ann_count == 0:
            now = datetime.utcnow()
            session.add_all([
                DBPlazaAnnouncement(
                    title="🎉 周易综合术数平台正式上线！",
                    content="欢迎各位易友入驻！平台已开放 13 大术数体系排盘、天玑课堂、社区广场。欢迎分享排盘心得、交流案例。",
                    announce_type="notice", priority=10, is_active=1,
                    created_at=now,
                ),
                DBPlazaAnnouncement(
                    title="📚 天玑课堂开放学习",
                    content="周易占卜、小六壬、四柱八字 三大体系课程已全面上线，零基础也能入门，立即前往课堂板块开始学习！",
                    announce_type="activity", priority=5, is_active=1,
                    created_at=now,
                ),
            ])
        session.commit()
    except Exception as e:
        logger.warning(f"[Plaza] 种子数据初始化跳过: {e}")
        session.rollback()
    finally:
        session.close()


# 名人库种子数据：明代及以后（八字历法引擎支持 ≥1472 年）
# (姓名, 性别, 出生日期, 出生地, 流派, 简介)
FAMOUS_SEED = [
    ("王阳明", "男", "1472-10-31", "浙江余姚", "文人", "明代思想家、心学集大成者，龙场悟道，提出知行合一。"),
    ("李时珍", "男", "1518-07-03", "湖北蕲春", "文人", "明代医药学家，《本草纲目》作者。"),
    ("张居正", "男", "1525-05-24", "湖北江陵", "名臣", "明代内阁首辅，万历新政主导者。"),
    ("戚继光", "男", "1528-11-12", "山东蓬莱", "名臣", "明代抗倭名将，著名军事家。"),
    ("朱厚熜", "男", "1507-09-16", "湖北钟祥", "帝王", "明世宗，嘉靖帝。"),
    ("朱翊钧", "男", "1563-09-04", "北京", "帝王", "明神宗，万历帝。"),
    ("徐霞客", "男", "1587-01-05", "江苏江阴", "文人", "明代旅行家、地理学家，《徐霞客游记》作者。"),
    ("玄烨", "男", "1654-05-04", "北京", "帝王", "清圣祖，康熙帝，在位六十一年。"),
    ("胤禛", "男", "1678-12-13", "北京", "帝王", "清世宗，雍正帝。"),
    ("弘历", "男", "1711-09-25", "北京", "帝王", "清高宗，乾隆帝。"),
    ("纪晓岚", "男", "1724-08-03", "河北献县", "文人", "清代学者，《四库全书》总纂官。"),
    ("林则徐", "男", "1785-08-30", "福建福州", "名臣", "清代名臣，虎门销烟。"),
    ("曾国藩", "男", "1811-11-26", "湖南湘乡", "名臣", "晚清名臣，湘军创始人。"),
    ("左宗棠", "男", "1812-11-10", "湖南湘阴", "名臣", "晚清名臣，收复新疆。"),
    ("李鸿章", "男", "1823-02-15", "安徽合肥", "名臣", "晚清重臣，洋务运动领袖。"),
    ("慈禧太后", "女", "1835-11-29", "北京", "女性", "晚清实际统治者。"),
    ("孙中山", "男", "1866-11-12", "广东香山", "革命家", "中国民主革命先行者。"),
    ("梁启超", "男", "1873-02-23", "广东新会", "文人", "近代思想家、维新派领袖。"),
    ("秋瑾", "女", "1875-11-08", "浙江绍兴", "革命家", "近代女革命家，鉴湖女侠。"),
    ("鲁迅", "男", "1881-09-25", "浙江绍兴", "文人", "现代文学家、思想家。"),
]


def _init_famous_seed_data(eng):
    """初始化名人库：以 user_id=0 的共享档案承载（幂等）"""
    from sqlalchemy.orm import Session
    session = Session(bind=eng)
    try:
        existing_names = {
            r[0] for r in session.query(DBCustomer.name).filter(DBCustomer.user_id == 0).all()
        }
        added = 0
        for name, gender, birth_date, birth_place, school, intro in FAMOUS_SEED:
            if name in existing_names:
                continue
            session.add(DBCustomer(
                user_id=0,
                name=name,
                gender=gender,
                birth_date=birth_date,
                birth_time="",
                birth_place=birth_place,
                contact="",
                notes=f"{intro}（生辰为史料记载，时辰不详，仅供参考）",
                tags=f"名人库,{school}",
            ))
            added += 1
        session.commit()
        if added:
            logger.info(f"[Famous] 名人库种子数据新增 {added} 条")
    except Exception as e:
        logger.warning(f"[Famous] 种子数据初始化跳过: {e}")
        session.rollback()
    finally:
        session.close()


def _init_course_pricing_seed(eng):
    """初始化课堂定价（幂等）：付费板块来自 payment 默认价，其余免费"""
    from sqlalchemy.orm import Session
    from zhouyi.config import ENGINE_IDS
    from zhouyi.utils.constants import ENGINE_NAMES
    from zhouyi.auth.payment import ENGINE_LEARNING_PRICES

    session = Session(bind=eng)
    try:
        existing = {r[0] for r in session.query(DBCoursePricing.engine_id).all()}
        added = 0
        for eid in ENGINE_IDS:
            if eid in existing:
                continue
            paid = ENGINE_LEARNING_PRICES.get(eid)
            session.add(DBCoursePricing(
                engine_id=eid,
                name=paid["name"] if paid else ENGINE_NAMES.get(eid, eid) + "教学",
                price=paid["price"] if paid else 0.0,
                is_free=0 if paid else 1,
            ))
            added += 1
        session.commit()
        if added:
            logger.info(f"[Pricing] 课堂定价种子数据新增 {added} 条")
    except Exception as e:
        logger.warning(f"[Pricing] 定价种子数据初始化跳过: {e}")
        session.rollback()
    finally:
        session.close()


def init_database():
    """初始化数据库：自动建表 + 迁移 + 种子数据"""
    from zhouyi.features.ziwei_ai import models  # noqa: F401 注册增量表
    try:
        # 对于 SQLite: 设置 WAL 模式、外键约束 已在 engine create 时通过事件添加
        Base.metadata.create_all(bind=engine)
        _migrate_user_columns(engine)
        _migrate_record_columns(engine)
        _migrate_media_course_columns(engine)
        _init_plaza_seed_data(engine)
        _init_famous_seed_data(engine)
        _init_course_pricing_seed(engine)
        logger.info(f"数据库初始化成功: {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")
    except SQLAlchemyError as e:
        logger.error(f"数据库初始化失败: {e}")
        raise


def get_db():
    """FastAPI 依赖注入用：获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# JSON 辅助函数：统一 JSON 序列化/反序列化
def json_dumps(data) -> Optional[str]:
    if data is None:
        return None
    return json.dumps(data, ensure_ascii=False, default=str)


def json_loads(text):
    if text is None:
        return None
    if isinstance(text, (dict, list)):
        return text
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return None
