"""
权限控制
分层权限校验 (前端三级 + 后台两级)

前端校验: 路由守卫 + 组件级权限控制
后端校验: API 中间件 + 数据级权限过滤
引擎校验: 解读内容分层
"""

from typing import Optional

from zhouyi.utils.logger import logger

from zhouyi.auth.models import PermissionLevel, User, PERMISSION_MATRIX


class PermissionChecker:
    """权限检查器"""

    def has_permission(self, user: User, permission: str) -> bool:
        """
        检查用户是否有指定权限
        permission: 如 "popular_explanation", "export", "learning" 等
        """
        matrix = PERMISSION_MATRIX.get(user.permission_level, {})
        has = matrix.get(permission, False)
        return has

    def require_permission(self, user: User, permission: str) -> None:
        """
        要求用户有指定权限, 否则抛出异常
        """
        if not self.has_permission(user, permission):
            raise PermissionError(
                f"权限不足: 需要 '{permission}' 权限, "
                f"当前等级: {user.permission_level.value}"
            )

    def get_interpretation_level(self, user: User) -> str:
        """
        根据用户权限获取解读层级
        free → professional (仅专业术语)
        paid → popular (专业术语 + 通俗解读)
        master/admin/super_admin → educational (专业术语 + 通俗解读 + 教学解析)
        """
        level = user.permission_level
        if level == PermissionLevel.FREE:
            return "professional"
        elif level == PermissionLevel.PAID:
            return "popular"
        else:
            return "educational"

    def can_access_engine_learning(self, user: User, engine_id: str) -> bool:
        """
        检查用户是否可以访问指定引擎的学习内容
        命理师及以上需要已购买该板块
        """
        if not self.has_permission(user, "learning"):
            return False

        if user.permission_level in (PermissionLevel.ADMIN, PermissionLevel.SUPER_ADMIN):
            return True

        # 命理师需要已购买
        return engine_id in (user.purchased_engines or [])

    def is_admin(self, user: User) -> bool:
        """是否管理员"""
        return user.permission_level in (PermissionLevel.ADMIN, PermissionLevel.SUPER_ADMIN)

    def is_super_admin(self, user: User) -> bool:
        """是否总管理员"""
        return user.permission_level == PermissionLevel.SUPER_ADMIN

    def can_view_user_data(self, user: User) -> bool:
        """是否可以查看用户数据"""
        return self.has_permission(user, "view_user_data")

    def can_manage_admins(self, user: User) -> bool:
        """是否可以管理管理员"""
        return self.has_permission(user, "manage_admins")


# 单例
permission_checker = PermissionChecker()
