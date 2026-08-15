"""付费管理

订阅制(普通付费用户): 月/季/年
板块购买制(命理师): 按术数体系单独购买学习内容, 永久解锁
命理师会员制: 包含订阅 + 已购学习板块 + 客户管理 + 批量排盘

数据访问统一走 SQLAlchemy ORM（SQLite / MySQL 双后端均可用）。
"""

import json
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from zhouyi.utils.logger import logger
from zhouyi.auth.models import User
from zhouyi.foundation.database import SessionLocal, DBUser, DBPayment, DBCoursePricing


# 订阅方案
SUBSCRIPTION_PLANS = {
    "monthly": {"name": "月度订阅", "duration_days": 30, "price": 29.0},
    "quarterly": {"name": "季度订阅", "duration_days": 90, "price": 79.0},
    "yearly": {"name": "年度订阅", "duration_days": 365, "price": 299.0},
}

# 板块购买价格（有定价的板块 = 付费学习目录；其余板块暂免费开放）
ENGINE_LEARNING_PRICES = {
    "zhouyi": {"name": "周易占卜教学", "price": 199.0},
    "bazi": {"name": "四柱八字教学", "price": 399.0},
    "ziwei": {"name": "紫微斗数教学", "price": 399.0},
    "qimen": {"name": "奇门遁甲教学", "price": 499.0},
    "number": {"name": "数字能量教学", "price": 199.0},
    "name": {"name": "姓名解析教学", "price": 199.0},
    "liuyao": {"name": "六爻预测教学", "price": 299.0},
    "daliuren": {"name": "大六壬教学", "price": 499.0},
    "meihua": {"name": "梅花易数教学", "price": 199.0},
}


def _default_price_map() -> dict:
    """代码内默认定价（数据库为空时的兜底，与种子数据一致）"""
    from zhouyi.config import ENGINE_IDS
    from zhouyi.utils.constants import ENGINE_NAMES
    result = {}
    for eid in ENGINE_IDS:
        paid = ENGINE_LEARNING_PRICES.get(eid)
        result[eid] = {
            "name": paid["name"] if paid else (ENGINE_NAMES.get(eid, eid) + "教学"),
            "price": paid["price"] if paid else 0.0,
            "is_free": 0 if paid else 1,
        }
    return result


def get_engine_price_map() -> dict:
    """读取当前课堂定价（管理员可在后台修改，数据库优先）"""
    db = SessionLocal()
    try:
        rows = db.execute(select(DBCoursePricing)).scalars().all()
        if rows:
            return {
                r.engine_id: {
                    "name": r.name,
                    "price": r.price or 0.0,
                    "is_free": r.is_free,
                }
                for r in rows
            }
    except SQLAlchemyError as e:
        logger.error(f"读取课堂定价失败: {e}")
    finally:
        db.close()
    return _default_price_map()


def is_paid_engine(engine_id: str) -> bool:
    """该板块当前是否为付费课程"""
    return get_engine_price_map().get(engine_id, {}).get("is_free") == 0


def get_engine_price(engine_id: str) -> Optional[dict]:
    """单个板块当前定价信息"""
    return get_engine_price_map().get(engine_id)


class PaymentManager:
    """付费管理器（统一 ORM 数据访问）"""

    # ---------------- 数据访问 ----------------

    @staticmethod
    def _get_user(db, user_id: int) -> Optional[DBUser]:
        return db.execute(
            select(DBUser).where(DBUser.id == user_id)
        ).scalars().first()

    @staticmethod
    def _has_paid_purchase(db, user_id: int, payment_type: str,
                           engine_id: str = None) -> bool:
        stmt = select(DBPayment.id).where(
            DBPayment.user_id == user_id,
            DBPayment.payment_type == payment_type,
            DBPayment.status == "paid",
        )
        if engine_id is not None:
            stmt = stmt.where(DBPayment.engine_id == engine_id)
        return db.execute(stmt).first() is not None

    @staticmethod
    def _to_user_dict(row: DBUser) -> dict:
        try:
            purchased = json.loads(row.purchased_engines) if row.purchased_engines else []
        except (json.JSONDecodeError, TypeError):
            purchased = []
        return {
            "id": row.id,
            "username": row.username,
            "email": row.email,
            "phone": row.phone,
            "permission_level": row.permission_level,
            "subscription_expires": (
                row.subscription_expires.isoformat()
                if row.subscription_expires else None
            ),
            "purchased_engines": purchased,
        }

    # ---------------- 订阅 ----------------

    def subscribe(self, user_id: int, plan: str) -> dict:
        """订阅(普通付费用户)，写入 payments 并同步 users.subscription_expires"""
        plan_info = SUBSCRIPTION_PLANS.get(plan)
        if not plan_info:
            return {"success": False, "message": f"未知订阅方案: {plan}"}

        start_date = datetime.now()
        end_date = start_date + timedelta(days=plan_info["duration_days"])

        db = SessionLocal()
        try:
            row = self._get_user(db, user_id)
            if not row:
                return {"success": False, "message": "用户不存在"}

            db.add(DBPayment(
                user_id=user_id,
                payment_type="subscription",
                amount=plan_info["price"],
                status="paid",
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
            ))

            # 免费用户升为付费；绝不覆盖更高的等级
            if row.permission_level in ("free",):
                row.permission_level = "paid"
            row.subscription_expires = end_date
            db.commit()
            db.refresh(row)
            user_dict = self._to_user_dict(row)
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"订阅失败: {e}")
            return {"success": False, "message": "订阅失败，请稍后重试"}
        finally:
            db.close()

        logger.info(f"用户 {user_id} 订阅 {plan_info['name']}, 到期: {end_date}")
        return {
            "success": True,
            "plan": plan_info["name"],
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "price": plan_info["price"],
            "user": user_dict,
        }

    # ---------------- 板块购买 ----------------

    def purchase_engine_learning(self, user_id: int, engine_id: str) -> dict:
        """购买术数板块学习内容(命理师)，永久解锁。

        同时写 payments 与 users.purchased_engines，保证权限判定闭环。
        """
        engine_info = get_engine_price(engine_id)
        if not engine_info or engine_info["is_free"]:
            return {"success": False, "message": f"未知或不可购买的术数板块: {engine_id}"}

        db = SessionLocal()
        try:
            row = self._get_user(db, user_id)
            if not row:
                return {"success": False, "message": "用户不存在"}

            if self._has_paid_purchase(db, user_id, "engine_learning", engine_id):
                return {"success": False, "message": "已购买此板块"}

            db.add(DBPayment(
                user_id=user_id,
                payment_type="engine_learning",
                amount=engine_info["price"],
                status="paid",
                engine_id=engine_id,
                start_date=datetime.now().isoformat(),
            ))

            try:
                purchased = json.loads(row.purchased_engines) if row.purchased_engines else []
            except (json.JSONDecodeError, TypeError):
                purchased = []
            if engine_id not in purchased:
                purchased.append(engine_id)
            row.purchased_engines = json.dumps(purchased, ensure_ascii=False)

            # 免费/付费用户升级为命理师；绝不覆盖管理员等级
            if row.permission_level in ("free", "paid"):
                row.permission_level = "master"
            db.commit()
            db.refresh(row)
            user_dict = self._to_user_dict(row)
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"购买板块失败: {e}")
            return {"success": False, "message": "购买失败，请稍后重试"}
        finally:
            db.close()

        logger.info(f"用户 {user_id} 购买 {engine_info['name']}")
        return {
            "success": True,
            "engine_id": engine_id,
            "engine_name": engine_info["name"],
            "price": engine_info["price"],
            "permanent": True,
            "user": user_dict,
        }

    # ---------------- 查询 ----------------

    def check_subscription_status(self, user_id: int) -> dict:
        """检查订阅状态"""
        db = SessionLocal()
        try:
            stmt = (
                select(DBPayment.end_date)
                .where(
                    DBPayment.user_id == user_id,
                    DBPayment.payment_type == "subscription",
                    DBPayment.status == "paid",
                    DBPayment.end_date > datetime.now().isoformat(),
                )
                .order_by(DBPayment.end_date.desc())
                .limit(1)
            )
            end_date = db.execute(stmt).scalars().first()
        except SQLAlchemyError as e:
            logger.error(f"查询订阅状态失败: {e}")
            return {"active": False}
        finally:
            db.close()

        if end_date:
            return {"active": True, "end_date": end_date}
        return {"active": False}

    def get_purchased_engines(self, user_id: int) -> list:
        """获取已购买的术数板块（以 users.purchased_engines 为准）"""
        db = SessionLocal()
        try:
            row = self._get_user(db, user_id)
            if not row:
                return []
            try:
                return json.loads(row.purchased_engines) if row.purchased_engines else []
            except (json.JSONDecodeError, TypeError):
                return []
        finally:
            db.close()

    @staticmethod
    def get_plans() -> dict:
        """订阅方案 + 板块价格目录（前端购买入口用）"""
        price_map = get_engine_price_map()
        return {
            "subscription_plans": [
                {"key": key, "name": v["name"], "price": v["price"],
                 "duration_days": v["duration_days"]}
                for key, v in SUBSCRIPTION_PLANS.items()
            ],
            "engine_prices": [
                {"engine_id": eid, "name": v["name"], "price": v["price"]}
                for eid, v in price_map.items()
                if not v["is_free"]
            ],
        }


# 单例
payment_manager = PaymentManager()
