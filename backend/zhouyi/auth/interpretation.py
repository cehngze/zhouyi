"""
解读内容分层机制
同一排盘结果, 根据用户权限返回不同层级内容

free → professional: 仅专业术语
paid → popular: 专业术语 + 通俗解读
master → educational: 专业术语 + 通俗解读 + 教学解析
"""

from zhouyi.utils.logger import logger

from zhouyi.auth.models import PermissionLevel


class InterpretationLayer:
    """解读分层处理器"""

    def process(self, analysis, permission_level: str) -> str:
        """
        根据权限等级组装解读内容

        analysis: 引擎返回的 Analysis 对象
        permission_level: free / paid / master / admin / super_admin
        """
        level = PermissionLevel(permission_level)

        content = analysis.professional or ""

        if level in (PermissionLevel.PAID, PermissionLevel.MASTER,
                     PermissionLevel.ADMIN, PermissionLevel.SUPER_ADMIN):
            if analysis.popular:
                content += "\n\n【通俗解读】\n" + analysis.popular

        if level in (PermissionLevel.MASTER, PermissionLevel.ADMIN,
                     PermissionLevel.SUPER_ADMIN):
            if analysis.educational:
                content += "\n\n【教学解析】\n" + analysis.educational

        return content

    def get_available_levels(self, permission_level: str) -> list:
        """获取用户可查看的解读层级"""
        level = PermissionLevel(permission_level)
        levels = ["professional"]

        if level in (PermissionLevel.PAID, PermissionLevel.MASTER,
                     PermissionLevel.ADMIN, PermissionLevel.SUPER_ADMIN):
            levels.append("popular")

        if level in (PermissionLevel.MASTER, PermissionLevel.ADMIN,
                     PermissionLevel.SUPER_ADMIN):
            levels.append("educational")

        return levels


# 单例
interpretation_layer = InterpretationLayer()
