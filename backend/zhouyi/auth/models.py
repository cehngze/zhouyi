"""
用户权限模型
定义前端三级用户 + 后台两级管理员的权限层级
"""

from enum import Enum
from pydantic import BaseModel
from typing import Optional


class PermissionLevel(str, Enum):
    """权限等级"""
    FREE = "free"              # 普通用户(免费)
    PAID = "paid"              # 普通付费用户
    MASTER = "master"          # 高级付费用户(命理师)
    ADMIN = "admin"            # 普通管理员
    SUPER_ADMIN = "super_admin"  # 总管理员


class User(BaseModel):
    """用户模型"""
    id: int
    username: str
    email: Optional[str] = None
    phone: Optional[str] = None
    password_hash: str = ""
    permission_level: PermissionLevel = PermissionLevel.FREE
    subscription_expires: Optional[str] = None  # 订阅到期时间
    purchased_engines: list = []  # 已购买的术数板块(命理师)


# 权限矩阵
PERMISSION_MATRIX = {
    PermissionLevel.FREE: {
        "divination": True,          # 排盘
        "professional_terms": True,   # 专业术语
        "popular_explanation": False, # 通俗解读
        "learning": False,            # 学习功能
        "records_basic": True,        # 基础记录
        "records_full": False,        # 完整记录
        "export": False,              # 数据导出
        "cloud_sync": False,          # 云同步
        "cross_compare": False,       # 多体系对比
        "customer_mgmt": False,       # 客户管理
        "batch_cast": False,          # 批量排盘
        "view_user_data": False,      # 查看用户数据
        "manage_content": False,      # 内容管理
        "manage_admins": False,       # 管理管理员
        "system_config": False,       # 系统配置
        "payment_mgmt": False,        # 付费管理
    },
    PermissionLevel.PAID: {
        "divination": True,
        "professional_terms": True,
        "popular_explanation": True,
        "learning": False,
        "records_basic": True,
        "records_full": True,
        "export": True,
        "cloud_sync": True,
        "cross_compare": True,
        "customer_mgmt": False,
        "batch_cast": False,
        "view_user_data": False,
        "manage_content": False,
        "manage_admins": False,
        "system_config": False,
        "payment_mgmt": False,
    },
    PermissionLevel.MASTER: {
        "divination": True,
        "professional_terms": True,
        "popular_explanation": True,
        "learning": True,  # 已购板块
        "records_basic": True,
        "records_full": True,
        "export": True,
        "cloud_sync": True,
        "cross_compare": True,
        "customer_mgmt": True,
        "batch_cast": True,
        "view_user_data": False,
        "manage_content": False,
        "manage_admins": False,
        "system_config": False,
        "payment_mgmt": False,
    },
    PermissionLevel.ADMIN: {
        "divination": True,
        "professional_terms": True,
        "popular_explanation": True,
        "learning": True,
        "records_basic": True,
        "records_full": True,
        "export": True,
        "cloud_sync": True,
        "cross_compare": True,
        "customer_mgmt": True,
        "batch_cast": True,
        "view_user_data": True,    # 脱敏
        "manage_content": True,    # 知识库维护
        "manage_admins": False,
        "system_config": False,
        "payment_mgmt": False,
    },
    PermissionLevel.SUPER_ADMIN: {
        "divination": True,
        "professional_terms": True,
        "popular_explanation": True,
        "learning": True,
        "records_basic": True,
        "records_full": True,
        "export": True,
        "cloud_sync": True,
        "cross_compare": True,
        "customer_mgmt": True,
        "batch_cast": True,
        "view_user_data": True,
        "manage_content": True,
        "manage_admins": True,
        "system_config": True,
        "payment_mgmt": True,
    },
}
