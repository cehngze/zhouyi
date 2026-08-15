"""客户管理 — 命理师场景的客户档案"""

import sqlite3
from typing import Optional

from zhouyi.config import DATABASE_URL


class CustomerManager:
    """客户管理器 (命理师场景)"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or DATABASE_URL.replace("sqlite:///", "")

    def add_customer(self, user_id: int, name: str, gender: str = "",
                     birth_date: str = "", birth_time: str = "",
                     birth_place: str = "", contact: str = "",
                     notes: str = "", tags: str = "") -> int:
        """添加客户"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO customers
                (user_id, name, gender, birth_date, birth_time, birth_place,
                 contact, notes, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, name, gender, birth_date, birth_time,
              birth_place, contact, notes, tags))
        customer_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return customer_id

    def list_customers(self, user_id: int, limit: int = 50) -> list:
        """客户列表"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM customers WHERE user_id = ?
            ORDER BY created_at DESC LIMIT ?
        """, (user_id, limit))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_customer_records(self, user_id: int, customer_name: str) -> list:
        """获取客户的排盘历史"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT r.* FROM divination_records r
            WHERE r.user_id = ? AND r.tags LIKE ?
            ORDER BY r.created_at DESC
        """, (user_id, f"%{customer_name}%"))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def delete_customer(self, customer_id: int, user_id: int) -> bool:
        """删除客户"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM customers WHERE id = ? AND user_id = ?
        """, (customer_id, user_id))
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return success


customer_manager = CustomerManager()
