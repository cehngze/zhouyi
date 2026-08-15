"""
引擎注册表
统一管理所有术数引擎的注册和获取
"""

from typing import Dict, Optional

from zhouyi.utils.logger import logger

from zhouyi.engines.base import DivinationEngine


class EngineRegistry:
    """引擎注册表"""

    def __init__(self):
        self._engines: Dict[str, DivinationEngine] = {}

    def register(self, engine: DivinationEngine):
        """注册引擎"""
        self._engines[engine.id] = engine
        logger.debug(f"注册引擎: {engine.id} ({engine.name})")

    def unregister(self, engine_id: str):
        """注销引擎"""
        if engine_id in self._engines:
            del self._engines[engine_id]

    def get(self, engine_id: str) -> Optional[DivinationEngine]:
        """获取引擎"""
        return self._engines.get(engine_id)

    def list_engines(self) -> Dict[str, DivinationEngine]:
        """列出所有引擎"""
        return self._engines.copy()

    @property
    def engines(self) -> Dict[str, DivinationEngine]:
        """所有引擎"""
        return self._engines

    def register_all(self):
        """注册所有内置引擎"""
        # S1 周易占卜
        from zhouyi.engines.zhouyi.engine import ZhouyiEngine
        self.register(ZhouyiEngine())

        # S2 四柱八字
        from zhouyi.engines.bazi.engine import BaziEngine
        self.register(BaziEngine())

        # S3 紫微斗数
        from zhouyi.engines.ziwei.engine import ZiweiEngine
        self.register(ZiweiEngine())

        # S4 奇门遁甲
        from zhouyi.engines.qimen.engine import QimenEngine
        self.register(QimenEngine())

        # S5 数字能量
        from zhouyi.engines.number.engine import NumberEngine
        self.register(NumberEngine())

        # S6 姓名学
        from zhouyi.engines.name.engine import NameEngine
        self.register(NameEngine())

        # S7 面相手相
        from zhouyi.engines.face_palm.engine import FacePalmEngine
        self.register(FacePalmEngine())

        # S8 风水预测
        from zhouyi.engines.fengshui.engine import FengshuiEngine
        self.register(FengshuiEngine())

        # S9 六爻预测
        from zhouyi.engines.liuyao.engine import LiuyaoEngine
        self.register(LiuyaoEngine())

        # S10 大六壬
        from zhouyi.engines.daliuren.engine import DaliurenEngine
        self.register(DaliurenEngine())

        # S11 小六壬
        from zhouyi.engines.xiaoliuren.engine import XiaoliurenEngine
        self.register(XiaoliurenEngine())

        # S12 梅花易数
        from zhouyi.engines.meihua.engine import MeihuaEngine
        self.register(MeihuaEngine())


# 全局单例
engine_registry = EngineRegistry()
