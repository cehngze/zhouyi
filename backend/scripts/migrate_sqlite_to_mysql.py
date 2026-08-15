"""SQLite → MySQL 数据迁移脚本

按源库现有表结构全量复制到 MySQL（纯 SQLAlchemy Core 反射实现，
不依赖 zhouyi 包，避免触发应用级数据库绑定）。

用法（在 backend 目录下）：
  PowerShell:
    $env:MYSQL_HOST='127.0.0.1'
    $env:MYSQL_PORT='3306'
    $env:MYSQL_USER='root'
    $env:MYSQL_PASSWORD='你的密码'
    $env:MYSQL_DATABASE='zhouyi'
    ..\\..\\myenv\\python.exe scripts\\migrate_sqlite_to_mysql.py

说明：
- 目标 MySQL 建议使用空库；已有相同主键/唯一键数据时会冲突报错。
- 表结构与数据均从源 SQLite 读取，迁移后可在 config 中切 DB_BACKEND=mysql 验证。
"""

import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from sqlalchemy import MetaData, Table, create_engine, insert, select
from sqlalchemy.exc import SQLAlchemyError


BACKEND_DIR = Path(__file__).resolve().parent.parent
SOURCE_DB = BACKEND_DIR / "zhouyi.db"
sys.path.insert(0, str(BACKEND_DIR))

# 目标库表结构使用项目的 ORM 模型（已做 MySQL/SQLite 双后端兼容），
# 避免用 SQLite 反射出的 DDL 在 MySQL 上建表失败（如 TEXT 默认值问题）。
os.environ.setdefault("DB_BACKEND", "sqlite")
from zhouyi.foundation.database import Base  # noqa: E402


def build_mysql_url() -> str:
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "zhouyi")
    charset = os.getenv("MYSQL_CHARSET", "utf8mb4")
    return (
        f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        f"?charset={charset}"
    )


def main() -> int:
    src_url = os.getenv("SOURCE_SQLITE_URL", f"sqlite:///{SOURCE_DB.as_posix()}")
    dst_url = os.getenv("TARGET_MYSQL_URL", build_mysql_url())

    if not SOURCE_DB.exists():
        print(f"未找到源 SQLite 库: {SOURCE_DB}")
        return 1

    print(f"源库: {src_url}")
    print(f"目标库: {dst_url.split('@')[-1] if '@' in dst_url else dst_url}")

    src = create_engine(src_url)
    dst = create_engine(dst_url, pool_pre_ping=True)

    tables = list(Base.metadata.sorted_tables)

    if not tables:
        print("ORM 未定义任何表，退出")
        return 1

    try:
        # 1) 建表（按外键依赖顺序）
        Base.metadata.create_all(bind=dst, checkfirst=True)
        for table in tables:
            print(f"建表就绪: {table.name}")

        # 2) 逐表复制数据
        for table in tables:
            src_table = Table(table.name, MetaData(), autoload_with=src)
            with src.connect() as conn:
                rows = conn.execute(select(src_table)).mappings().all()
            if not rows:
                print(f"  复制 {table.name}: 0 行（跳过）")
                continue
            with dst.begin() as conn:
                conn.execute(insert(table), [dict(r) for r in rows])
            print(f"  复制 {table.name}: {len(rows)} 行 ✓")

        print("\n迁移完成。")
        print("后续步骤：")
        print("  1. 在 .env 中设置 DB_BACKEND=mysql 及 MYSQL_* 配置")
        print("  2. 重启后端，观察日志出现「已连接 MySQL」")
        print("  3. 用账号登录验证数据完整性后，再停用/备份 SQLite")
        return 0
    except SQLAlchemyError as e:
        print(f"迁移失败: {e}")
        return 1
    finally:
        src.dispose()
        dst.dispose()


if __name__ == "__main__":
    sys.exit(main())
