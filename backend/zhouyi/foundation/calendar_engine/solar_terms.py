"""
节气计算

使用寿星天文算法 (VSOP87 简化版)
二十四节气精确到分钟
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List

from zhouyi.utils.logger import logger


# 二十四节气名称 (从立春开始)
SOLAR_TERMS = [
    "立春", "雨水", "惊蛰", "春分", "清明", "谷雨",
    "立夏", "小满", "芒种", "夏至", "小暑", "大暑",
    "立秋", "处暑", "白露", "秋分", "寒露", "霜降",
    "立冬", "小雪", "大雪", "冬至", "小寒", "大寒",
]

# 节气对应月支 (从立春=寅月开始)
TERM_TO_MONTH_BRANCH = {
    "立春": "寅", "惊蛰": "卯", "清明": "辰",
    "立夏": "巳", "芒种": "午", "小暑": "未",
    "立秋": "申", "白露": "酉", "寒露": "戌",
    "立冬": "亥", "大雪": "子", "小寒": "丑",
}

# 节气 (节) 用于月柱分界
JIE_TERMS = ["立春", "惊蛰", "清明", "立夏", "芒种", "小暑",
             "立秋", "白露", "寒露", "立冬", "大雪", "小寒"]

# 中气 (气)
QI_TERMS = ["雨水", "春分", "谷雨", "小满", "夏至", "大暑",
            "处暑", "秋分", "霜降", "小雪", "冬至", "大寒"]


@dataclass
class SolarTerm:
    """节气信息"""
    name: str           # 节气名称
    datetime: datetime  # 精确时刻
    is_jie: bool        # 是否为节 (用于月柱分界)


class SolarTermCalculator:
    """节气计算器"""

    # 节气近似公式常数 C (21世纪)
    _C_21 = {
        "小寒": 5.4055, "大寒": 20.12,
        "立春": 3.87, "雨水": 18.73,
        "惊蛰": 5.63, "春分": 20.646,
        "清明": 4.81, "谷雨": 20.1,
        "立夏": 5.52, "小满": 21.04,
        "芒种": 5.678, "夏至": 21.37,
        "小暑": 7.108, "大暑": 22.83,
        "立秋": 7.5, "处暑": 23.13,
        "白露": 7.646, "秋分": 23.042,
        "寒露": 8.318, "霜降": 23.438,
        "立冬": 7.438, "小雪": 22.36,
        "大雪": 7.18, "冬至": 22.6,
    }

    # 20世纪常数
    _C_20 = {
        "小寒": 6.11, "大寒": 20.84,
        "立春": 4.6295, "雨水": 19.4599,
        "惊蛰": 6.3826, "春分": 21.4155,
        "清明": 5.59, "谷雨": 20.888,
        "立夏": 6.318, "小满": 21.86,
        "芒种": 6.5, "夏至": 22.20,
        "小暑": 7.928, "大暑": 23.65,
        "立秋": 8.35, "处暑": 23.95,
        "白露": 8.44, "秋分": 23.822,
        "寒露": 9.098, "霜降": 24.218,
        "立冬": 8.218, "小雪": 23.08,
        "大雪": 7.9, "冬至": 22.60,
    }

    def get_solar_terms(self, year: int) -> List[SolarTerm]:
        """获取某一年的全部24节气"""
        terms = []
        for i, name in enumerate(SOLAR_TERMS):
            dt = self._calculate_term(year, name)
            is_jie = name in JIE_TERMS
            terms.append(SolarTerm(name=name, datetime=dt, is_jie=is_jie))
        return terms

    def get_term(self, year: int, term_name: str) -> SolarTerm:
        """获取特定节气"""
        dt = self._calculate_term(year, term_name)
        return SolarTerm(
            name=term_name,
            datetime=dt,
            is_jie=term_name in JIE_TERMS,
        )

    def get_current_term(self, dt: datetime) -> SolarTerm:
        """获取某时刻所在的节气区间"""
        year = dt.year
        terms = self.get_solar_terms(year)
        # 也需要看前一年年末和后一年年初
        prev_terms = self.get_solar_terms(year - 1)
        terms = prev_terms[-2:] + terms + self.get_solar_terms(year + 1)[:2]

        current = None
        for term in terms:
            if term.datetime <= dt:
                current = term
            else:
                break
        return current

    def get_month_branch(self, dt: datetime) -> str:
        """根据日期获取月支 (以节为分界)"""
        current = self.get_current_term(dt)
        return TERM_TO_MONTH_BRANCH.get(current.name, "寅")

    # sxtwl jqIndex → 节气名称映射
    # sxtwl 的 jqIndex 从冬至(0)开始, 与 SOLAR_TERMS (从立春开始) 顺序不同
    _JQ_INDEX_TO_NAME = [
        "冬至", "小寒", "大寒", "立春", "雨水", "惊蛰",
        "春分", "清明", "谷雨", "立夏", "小满", "芒种",
        "夏至", "小暑", "大暑", "立秋", "处暑", "白露",
        "秋分", "寒露", "霜降", "立冬", "小雪", "大雪",
    ]

    def _calculate_term(self, year: int, term_name: str) -> datetime:
        """计算节气的精确时刻

        优先使用 sxtwl 天文算法, 不可用时回退到近似公式
        """
        # 优先: sxtwl 天文精确计算
        try:
            import sxtwl
            for j in sxtwl.getJieQiByYear(year):
                idx = j.jqIndex
                if 0 <= idx < len(self._JQ_INDEX_TO_NAME):
                    name = self._JQ_INDEX_TO_NAME[idx]
                    if name == term_name:
                        dd = sxtwl.JD2DD(j.jd)
                        return datetime(
                            int(dd.Y), int(dd.M), int(dd.D),
                            int(dd.h), int(dd.m), int(dd.s),
                        )
            # 该节气可能跨年 (如冬至在年末, 小寒大寒在下年初)
            for j in sxtwl.getJieQiByYear(year + 1):
                idx = j.jqIndex
                if 0 <= idx < len(self._JQ_INDEX_TO_NAME):
                    name = self._JQ_INDEX_TO_NAME[idx]
                    if name == term_name:
                        dd = sxtwl.JD2DD(j.jd)
                        return datetime(
                            int(dd.Y), int(dd.M), int(dd.D),
                            int(dd.h), int(dd.m), int(dd.s),
                        )
        except (ImportError, Exception) as e:
            logger.debug(f"sxtwl 不可用, 回退到近似公式: {e}")

        # 回退: 近似公式 [Y*D + C] - L
        y = year % 100
        D = 0.2422
        if year >= 2000:
            C = self._C_21.get(term_name, 0)
        else:
            C = self._C_20.get(term_name, 0)
        L = (y // 4) if year >= 2000 else ((y - 1) // 4)
        day = int(y * D + C) - L

        month_map = {
            "小寒": 1, "大寒": 1, "立春": 2, "雨水": 2,
            "惊蛰": 3, "春分": 3, "清明": 4, "谷雨": 4,
            "立夏": 5, "小满": 5, "芒种": 6, "夏至": 6,
            "小暑": 7, "大暑": 7, "立秋": 8, "处暑": 8,
            "白露": 9, "秋分": 9, "寒露": 10, "霜降": 10,
            "立冬": 11, "小雪": 11, "大雪": 12, "冬至": 12,
        }
        month = month_map.get(term_name, 1)
        if day < 1:
            day = 28
        elif day > 28:
            day = min(day, 28)

        return datetime(year, month, day, 12, 0, 0)


# 单例
calculator = SolarTermCalculator()


def get_solar_terms(year: int) -> List[SolarTerm]:
    """获取某年全部节气"""
    return calculator.get_solar_terms(year)


def get_current_term(dt: datetime) -> SolarTerm:
    """获取当前节气"""
    return calculator.get_current_term(dt)


def get_month_branch(dt: datetime) -> str:
    """获取月支"""
    return calculator.get_month_branch(dt)
