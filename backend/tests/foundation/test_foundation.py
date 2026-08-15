"""基础服务层测试"""

import pytest
from datetime import datetime

from zhouyi.foundation.calendar_engine.converter import solar_to_lunar, lunar_to_solar
from zhouyi.foundation.calendar_engine.ganzhi import get_four_pillars, get_shengxiao
from zhouyi.foundation.wuxing_engine import get_wuxing, get_relation
from zhouyi.foundation.tiangan_dizhi_engine import get_nayin, check_chong
from zhouyi.foundation.bagua_engine import get_hexagram_by_yao, generate_bian_gua


class TestCalendarEngine:

    def test_solar_to_lunar(self):
        """测试公历转农历"""
        lunar = solar_to_lunar(2026, 8, 7)
        assert lunar is not None
        assert lunar.year > 0

    def test_four_pillars(self):
        """测试四柱排盘"""
        pillars = get_four_pillars(2026, 8, 7, 12, 0)
        assert "year" in pillars
        assert "month" in pillars
        assert "day" in pillars
        assert "hour" in pillars
        assert len(pillars["year"]) == 2  # 天干+地支

    def test_shengxiao(self):
        """测试生肖计算"""
        animal = get_shengxiao(2026)
        assert animal in ["鼠", "牛", "虎", "兔", "龙", "蛇",
                          "马", "羊", "猴", "鸡", "狗", "猪"]


class TestWuxingEngine:

    def test_get_wuxing(self):
        """测试五行属性"""
        assert get_wuxing("甲") == "木"
        assert get_wuxing("子") == "水"
        assert get_wuxing("乾") == "金"

    def test_get_relation(self):
        """测试五行关系"""
        assert get_relation("木", "火") == "生"
        assert get_relation("木", "土") == "克"
        assert get_relation("木", "木") == "比和"


class TestTianganDizhiEngine:

    def test_get_nayin(self):
        """测试纳音"""
        assert get_nayin("甲子") == "海中金"
        assert get_nayin("丙寅") == "炉中火"

    def test_check_chong(self):
        """测试六冲"""
        assert check_chong("子", "午") is True
        assert check_chong("子", "丑") is False


class TestBaguaEngine:

    def test_get_hexagram(self):
        """测试64卦"""
        # 乾卦: [1,1,1,1,1,1]
        gua = get_hexagram_by_yao([1, 1, 1, 1, 1, 1])
        assert "乾" in gua

    def test_bian_gua(self):
        """测试变卦"""
        yao = [1, 1, 1, 1, 1, 1]  # 乾卦
        bian = generate_bian_gua(yao, [0])  # 初爻变
        assert bian == [0, 1, 1, 1, 1, 1]  # 姤卦
