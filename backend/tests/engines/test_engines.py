"""术数引擎测试"""

import pytest

from zhouyi.engines.registry import engine_registry
from zhouyi.engines.base import EngineInput


class TestEngineRegistry:

    def test_register_all(self):
        """测试引擎注册"""
        engine_registry.register_all()
        assert len(engine_registry.engines) == 12

    def test_engine_ids(self):
        """测试引擎ID"""
        engine_registry.register_all()
        expected_ids = {
            "zhouyi", "bazi", "ziwei", "qimen",
            "number", "name", "face_palm", "fengshui",
            "liuyao", "daliuren", "xiaoliuren", "meihua",
        }
        assert set(engine_registry.engines.keys()) == expected_ids


class TestZhouyiEngine:

    def test_cast_coins(self):
        """测试周易金钱卦"""
        engine = engine_registry.get("zhouyi")
        assert engine is not None

        result = engine.cast(EngineInput(data={
            "method": "coins",
            "coins_result": [7, 8, 9, 6, 7, 8],
        }))
        assert result.engine_id == "zhouyi"
        assert "yao" in result.raw_data
        assert len(result.raw_data["yao"]) == 6

    def test_cast_number(self):
        """测试数字起卦"""
        engine = engine_registry.get("zhouyi")
        result = engine.cast(EngineInput(data={
            "method": "number",
            "num1": 3,
            "num2": 5,
        }))
        assert "ben_gua" in result.raw_data


class TestBaziEngine:

    def test_cast(self):
        """测试八字排盘"""
        engine = engine_registry.get("bazi")
        result = engine.cast(EngineInput(data={
            "year": 1990,
            "month": 6,
            "day": 15,
            "hour": 12,
            "gender": "male",
        }))
        assert "pillars" in result.raw_data
        assert len(result.raw_data["pillars"]["year"]) == 2


class TestXiaoliurenEngine:

    def test_cast(self):
        """测试小六壬"""
        engine = engine_registry.get("xiaoliuren")
        result = engine.cast(EngineInput(data={
            "lunar_month": 3,
            "lunar_day": 15,
            "shichen": 1,
        }))
        assert "month_gong" in result.raw_data
        assert "day_gong" in result.raw_data
        assert "time_gong" in result.raw_data


class TestMeihuaEngine:

    def test_cast_number(self):
        """测试梅花易数数字起卦"""
        engine = engine_registry.get("meihua")
        result = engine.cast(EngineInput(data={
            "method": "number",
            "num1": 3,
            "num2": 5,
        }))
        assert "ti_gua" in result.raw_data
        assert "yong_gua" in result.raw_data
        assert "relation_main" in result.raw_data
