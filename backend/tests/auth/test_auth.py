"""权限服务层测试"""

import pytest

from zhouyi.auth.models import PermissionLevel, User, PERMISSION_MATRIX
from zhouyi.auth.permissions import permission_checker


class TestPermissionModel:

    def test_permission_levels(self):
        """测试权限等级"""
        assert PermissionLevel.FREE.value == "free"
        assert PermissionLevel.PAID.value == "paid"
        assert PermissionLevel.MASTER.value == "master"
        assert PermissionLevel.ADMIN.value == "admin"
        assert PermissionLevel.SUPER_ADMIN.value == "super_admin"

    def test_permission_matrix(self):
        """测试权限矩阵"""
        # 普通用户: 无通俗解读
        assert PERMISSION_MATRIX[PermissionLevel.FREE]["popular_explanation"] is False
        # 付费用户: 有通俗解读
        assert PERMISSION_MATRIX[PermissionLevel.PAID]["popular_explanation"] is True
        # 命理师: 有学习功能
        assert PERMISSION_MATRIX[PermissionLevel.MASTER]["learning"] is True
        # 普通管理员: 可查看用户数据
        assert PERMISSION_MATRIX[PermissionLevel.ADMIN]["view_user_data"] is True
        # 总管理员: 可管理管理员
        assert PERMISSION_MATRIX[PermissionLevel.SUPER_ADMIN]["manage_admins"] is True


class TestPermissionChecker:

    def test_get_interpretation_level(self):
        """测试解读层级"""
        free_user = User(id=1, username="test", permission_level=PermissionLevel.FREE)
        paid_user = User(id=2, username="test", permission_level=PermissionLevel.PAID)
        master_user = User(id=3, username="test", permission_level=PermissionLevel.MASTER)

        assert permission_checker.get_interpretation_level(free_user) == "professional"
        assert permission_checker.get_interpretation_level(paid_user) == "popular"
        assert permission_checker.get_interpretation_level(master_user) == "educational"

    def test_has_permission(self):
        """测试权限检查"""
        free_user = User(id=1, username="test", permission_level=PermissionLevel.FREE)
        paid_user = User(id=2, username="test", permission_level=PermissionLevel.PAID)

        assert permission_checker.has_permission(free_user, "divination") is True
        assert permission_checker.has_permission(free_user, "popular_explanation") is False
        assert permission_checker.has_permission(paid_user, "popular_explanation") is True
