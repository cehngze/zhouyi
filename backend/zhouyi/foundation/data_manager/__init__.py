"""
数据管理层
本地存储、云同步、导入导出
"""

from zhouyi.utils.logger import logger

from zhouyi.foundation.data_manager.storage import LocalStorage
from zhouyi.foundation.data_manager.exporter import DataExporter


def init():
    """初始化数据管理层"""
    logger.info("  数据管理层就绪")
