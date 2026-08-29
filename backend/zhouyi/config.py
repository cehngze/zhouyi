"""
项目配置
"""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# 后端根目录 (backend/)
BASE_DIR = Path(__file__).resolve().parent.parent

# 项目根目录 (zy_project/)
PROJECT_DIR = BASE_DIR.parent

# 数据目录
DATA_DIR = BASE_DIR / "data"

# 前端构建产物目录（生产环境）
FRONTEND_DIST_DIR = PROJECT_DIR / "frontend" / "dist"

# 媒体课程上传目录与限制
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_MAX_BYTES = {
    "video": 300 * 1024 * 1024,
    "audio": 200 * 1024 * 1024,
    "ebook": 100 * 1024 * 1024,
    "image": 20 * 1024 * 1024,
    "html": 100 * 1024 * 1024,
    "file": 100 * 1024 * 1024,
}
UPLOAD_ALLOWED_EXT = {
    "video": {".mp4", ".webm", ".mov", ".mkv", ".avi"},
    "audio": {".mp3", ".wav", ".m4a", ".flac", ".aac"},
    "ebook": {".pdf", ".epub", ".txt", ".mobi", ".docx"},
    "image": {".jpg", ".jpeg", ".png", ".webp", ".gif"},
    "html": {".html", ".htm", ".zip"},
}

# 各术数数据目录
ENGINE_DATA_DIRS = {
    "foundation": DATA_DIR / "foundation",
    "zhouyi": DATA_DIR / "zhouyi",
    "bazi": DATA_DIR / "bazi",
    "ziwei": DATA_DIR / "ziwei",
    "qimen": DATA_DIR / "qimen",
    "number": DATA_DIR / "number",
    "name": DATA_DIR / "name",
    "face_palm": DATA_DIR / "face_palm",
    "fengshui": DATA_DIR / "fengshui",
    "liuyao": DATA_DIR / "liuyao",
    "daliuren": DATA_DIR / "daliuren",
    "xiaoliuren": DATA_DIR / "xiaoliuren",
    "meihua": DATA_DIR / "meihua",
}

# ============================================
# 数据库配置 (支持 SQLite / MySQL 切换)
# ============================================
# 方式一：通过环境变量统一指定 (优先级最高)
#   SQLite: DATABASE_URL="sqlite:///./zhouyi.db"
#   MySQL:  DATABASE_URL="mysql+pymysql://root:password@127.0.0.1:3306/zhouyi?charset=utf8mb4"
# ============================================
# 方式二：分拆配置项 (若 DATABASE_URL 为空则使用)
#   数据库后端：sqlite / mysql
#   SQLite 为当前默认；切 MySQL 时设置 DB_BACKEND=mysql 及 MYSQL_* 变量
# ============================================
DB_BACKEND = os.getenv("DB_BACKEND", "sqlite")

# MySQL 配置
# 通过环境变量覆盖；密码请勿硬编码，生产使用强密码
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "zhouyi")
MYSQL_CHARSET = os.getenv("MYSQL_CHARSET", "utf8mb4")

# 构造最终 DATABASE_URL
if DB_BACKEND.lower() == "mysql":
    _default_db_url = (
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}"
        f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
        f"?charset={MYSQL_CHARSET}"
    )
else:
    _default_db_url = f"sqlite:///{BASE_DIR / 'zhouyi.db'}"

DATABASE_URL = os.getenv("DATABASE_URL", _default_db_url)

# SQLAlchemy 连接池配置
SQLALCHEMY_POOL_SIZE = int(os.getenv("SQLALCHEMY_POOL_SIZE", "10"))
SQLALCHEMY_MAX_OVERFLOW = int(os.getenv("SQLALCHEMY_MAX_OVERFLOW", "20"))
SQLALCHEMY_POOL_RECYCLE = int(os.getenv("SQLALCHEMY_POOL_RECYCLE", "3600"))

# 服务器配置
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", 8000))
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# JWT 配置
# 生产环境建议通过环境变量 JWT_SECRET_KEY 提供固定强随机密钥；
# 若未设置，则每次启动生成随机密钥（旧令牌立即失效），不使用任何硬编码常量。
import secrets as _secrets
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET_KEY:
    JWT_SECRET_KEY = _secrets.token_urlsafe(48)
    print("[SECURITY] JWT_SECRET_KEY 未显式设置，已生成随机临时密钥（重启即失效，生产请通过环境变量固定）")
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30  # 30 分钟（缩短时效，降低令牌泄露影响）
JWT_REFRESH_TOKEN_EXPIRE_DAYS = 30

# Swagger/OpenAPI 文档开关（生产默认关闭，避免 API 结构公开）
DOCS_ENABLED = os.getenv("DOCS_ENABLED", "False").lower() == "true"

# CORS 白名单（逗号分隔，带凭证时不允许通配符）
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173,"
        "http://127.0.0.1:4173,http://localhost:4173",
    ).split(",")
    if o.strip()
]

# 权限等级
PERMISSION_LEVELS = {
    "free": 0,        # 普通用户（免费）
    "paid": 1,        # 普通付费用户
    "master": 2,      # 高级付费用户（命理师）
    "admin": 3,       # 普通管理员
    "super_admin": 4,  # 总管理员
}

# 解读内容层级
INTERPRETATION_LEVELS = {
    "free": "professional",      # 仅专业术语
    "paid": "popular",           # 专业术语 + 通俗解读
    "master": "educational",     # 专业术语 + 通俗解读 + 教学解析
    "admin": "educational",
    "super_admin": "educational",
}

# 术数引擎列表
ENGINE_IDS = [
    "zhouyi", "bazi", "ziwei", "qimen",
    "number", "name", "face_palm", "fengshui",
    "liuyao", "daliuren", "xiaoliuren", "meihua",
]

# API 配置
API_V1_PREFIX = "/api/v1"
API_TITLE = "周易综合术数平台 API"
API_VERSION = "4.0.0"
