"""用户中心 — 注册登录、个人资料、数据统计"""

import sqlite3
from typing import Optional

from zhouyi.auth.models import PermissionLevel, User
from zhouyi.auth.authentication import auth_service
from zhouyi.auth.payment import payment_manager
from zhouyi.config import DATABASE_URL


class UserCenter:
    """用户中心"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or DATABASE_URL.replace("sqlite:///", "")

    def get_user_stats(self, user_id: int) -> dict:
        """获取用户数据统计"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*) FROM divination_records WHERE user_id = ?
        """, (user_id,))
        total_records = cursor.fetchone()[0]

        cursor.execute("""
            SELECT engine_type, COUNT(*) as cnt
            FROM divination_records WHERE user_id = ?
            GROUP BY engine_type ORDER BY cnt DESC
        """, (user_id,))
        engine_stats = {row[0]: row[1] for row in cursor.fetchall()}

        conn.close()

        return {
            "total_records": total_records,
            "engine_usage": engine_stats,
        }

    def update_profile(self, user_id: int, **kwargs) -> bool:
        """更新个人资料"""
        allowed_fields = ["email", "phone"]
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        if not updates:
            return False

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [user_id]
        cursor.execute(f"""
            UPDATE users SET {set_clause}, updated_at = datetime('now')
            WHERE id = ?
        """, values)
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return success


user_center = UserCenter()
