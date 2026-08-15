"""
基础服务层 (Foundation Layer)
所有术数引擎共享的底层能力
"""

from zhouyi.utils.logger import logger


def init_foundation():
    """初始化基础服务层"""
    logger.info("初始化基础服务层 ...")

    # 1) 数据库初始化 (SQLite / MySQL)
    from zhouyi.foundation.database import init_database
    init_database()

    # 2) 术数基础引擎
    from zhouyi.foundation.calendar_engine import init as init_calendar
    from zhouyi.foundation.wuxing_engine import init as init_wuxing
    from zhouyi.foundation.tiangan_dizhi_engine import init as init_ganzhi
    from zhouyi.foundation.bagua_engine import init as init_bagua

    init_calendar()
    init_wuxing()
    init_ganzhi()
    init_bagua()
    logger.info("基础服务层初始化完成")
