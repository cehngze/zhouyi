"""
公农历转换

核心思路: 使用预计算的农历数据表, 每年一个数据包
支持范围: 1900-2100
"""

from dataclasses import dataclass
from datetime import date
from typing import Optional

from zhouyi.utils.logger import logger


@dataclass
class LunarDate:
    """农历日期"""
    year: int           # 农历年
    month: int          # 农历月 (1-12, 闰月为负数如 -5 表示闰五月)
    day: int            # 农历日 (1-30)
    is_leap_month: bool = False  # 是否闰月
    year_ganzhi: str = ""        # 年柱干支
    animal: str = ""             # 生肖


@dataclass
class SolarDate:
    """公历日期"""
    year: int
    month: int
    day: int


class LunarConverter:
    """公农历转换器"""

    def __init__(self):
        self._lunar_data: Optional[dict] = None
        self._load_data()

    def _load_data(self):
        """加载农历数据表"""
        # TODO: 加载 data/foundation/lunar_data/ 下的农历数据
        # 目前使用 sxtwl 或 lunarcalendar 库作为后备
        logger.debug("农历数据表加载中 ...")
        self._lunar_data = {}

    def solar_to_lunar(self, year: int, month: int, day: int) -> LunarDate:
        """公历转农历"""
        # TODO: 实现基于预计算数据表的转换
        # 临时方案: 使用 sxtwl 库
        try:
            import sxtwl
            day_obj = sxtwl.fromSolar(year, month, day)
            is_leap = day_obj.isLunarLeap()
            lunar_month = day_obj.getLunarMonth()
            if is_leap:
                lunar_month = -lunar_month
            return LunarDate(
                year=day_obj.getLunarYear(),
                month=lunar_month,
                day=day_obj.getLunarDay(),
                is_leap_month=is_leap,
            )
        except ImportError:
            logger.warning("sxtwl 未安装, 尝试 lunarcalendar")
            try:
                from lunarcalendar import Converter, Solar
                solar = Solar(year, month, day)
                lunar = Converter.Solar2Lunar(solar)
                return LunarDate(
                    year=lunar.year,
                    month=lunar.month if not lunar.isleap else -lunar.month,
                    day=lunar.day,
                    is_leap_month=lunar.isleap,
                )
            except ImportError:
                raise RuntimeError("需要安装 sxtwl 或 lunarcalendar: pip install sxtwl lunarcalendar")

    def lunar_to_solar(self, lunar_year: int, lunar_month: int, lunar_day: int, is_leap: bool = False) -> SolarDate:
        """农历转公历"""
        try:
            import sxtwl
            day_obj = sxtwl.fromLunar(lunar_year, abs(lunar_month), lunar_day, is_leap)
            return SolarDate(
                year=day_obj.getSolarYear(),
                month=day_obj.getSolarMonth(),
                day=day_obj.getSolarDay(),
            )
        except ImportError:
            from lunarcalendar import Converter, Lunar
            lunar = Lunar(lunar_year, abs(lunar_month), lunar_day, is_leap)
            solar = Converter.Lunar2Solar(lunar)
            return SolarDate(year=solar.year, month=solar.month, day=solar.day)


# 单例
converter = LunarConverter()


def solar_to_lunar(year: int, month: int, day: int) -> LunarDate:
    """公历转农历 (快捷方法)"""
    return converter.solar_to_lunar(year, month, day)


def lunar_to_solar(lunar_year: int, lunar_month: int, lunar_day: int, is_leap: bool = False) -> SolarDate:
    """农历转公历 (快捷方法)"""
    return converter.lunar_to_solar(lunar_year, lunar_month, lunar_day, is_leap)
