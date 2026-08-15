"""
干支推算

年柱: 以立春为分界
月柱: 以节气为分界, 五虎遁推月干
日柱: 基于儒略日计算
时柱: 根据时辰定地支, 五鼠遁推时干
"""

from datetime import datetime
from typing import Tuple

from zhouyi.foundation.calendar_engine.solar_terms import get_current_term


# 天干
TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]

# 地支
DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

# 六十甲子
LIU_SHI_JIA_ZI = [
    TIAN_GAN[i % 10] + DI_ZHI[i % 12]
    for i in range(60)
]

# 五虎遁: 年干 -> 正月(寅月)天干起始
WU_HU_DUN = {
    "甲": "丙", "己": "丙",
    "乙": "戊", "庚": "戊",
    "丙": "庚", "辛": "庚",
    "丁": "壬", "壬": "壬",
    "戊": "甲", "癸": "甲",
}

# 五鼠遁: 日干 -> 子时天干起始
WU_SHU_DUN = {
    "甲": "甲", "己": "甲",
    "乙": "丙", "庚": "丙",
    "丙": "戊", "辛": "戊",
    "丁": "庚", "壬": "庚",
    "戊": "壬", "癸": "壬",
}

# 时辰地支对应表
HOUR_TO_BRANCH = [
    (23, 1, "子"), (1, 3, "丑"), (3, 5, "寅"), (5, 7, "卯"),
    (7, 9, "辰"), (9, 11, "巳"), (11, 13, "午"), (13, 15, "未"),
    (15, 17, "申"), (17, 19, "酉"), (19, 21, "戌"), (21, 23, "亥"),
]


def get_year_ganzhi(year: int, dt: datetime = None) -> str:
    """
    年柱干支 (以立春为分界)
    """
    if dt is None:
        dt = datetime(year, 2, 4)  # 近似立春

    # 检查是否在立春之前
    term = get_current_term(dt)
    if term.name == "小寒" or term.name == "大寒":
        # 立春前, 年柱为前一年
        year = year - 1

    gan = TIAN_GAN[(year - 4) % 10]
    zhi = DI_ZHI[(year - 4) % 12]
    return gan + zhi


def get_month_ganzhi(year: int, month: int, day: int, dt: datetime = None) -> str:
    """
    月柱干支 (以节气为分界, 五虎遁推月干)
    """
    if dt is None:
        dt = datetime(year, month, day)

    # 获取月支 (以节为分界)
    from zhouyi.foundation.calendar_engine.solar_terms import get_month_branch
    month_branch = get_month_branch(dt)

    # 获取年干
    year_gan = get_year_ganzhi(year, dt)[:1]

    # 五虎遁: 年干 -> 正月天干
    start_gan = WU_HU_DUN.get(year_gan, "丙")

    # 月支顺序: 寅卯辰巳午未申酉戌亥子丑
    month_branches = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]
    month_idx = month_branches.index(month_branch) if month_branch in month_branches else 0

    gan_idx = TIAN_GAN.index(start_gan)
    month_gan = TIAN_GAN[(gan_idx + month_idx) % 10]

    return month_gan + month_branch


def get_day_ganzhi(year: int, month: int, day: int) -> str:
    """
    日柱干支 (基于儒略日)
    """
    # 计算儒略日
    jd = _to_julian_day(year, month, day)

    # 天干 = (JD + 9) % 10
    gan = TIAN_GAN[int(jd + 9) % 10]
    # 地支 = (JD + 1) % 12
    zhi = DI_ZHI[int(jd + 1) % 12]

    return gan + zhi


def get_hour_ganzhi(day_gan: str, hour: int, minute: int = 0) -> str:
    """
    时柱干支 (五鼠遁推时干)
    """
    # 确定时辰地支
    branch = None
    for h_start, h_end, b in HOUR_TO_BRANCH:
        if h_start <= h_end:
            if h_start <= hour < h_end:
                branch = b
                break
        else:
            # 子时跨日 (23-1)
            if hour >= h_start or hour < h_end:
                branch = b
                break

    if branch is None:
        branch = "子"

    # 五鼠遁: 日干 -> 子时天干
    start_gan = WU_SHU_DUN.get(day_gan, "甲")

    gan_idx = TIAN_GAN.index(start_gan)
    branch_idx = DI_ZHI.index(branch)
    hour_gan = TIAN_GAN[(gan_idx + branch_idx) % 10]

    return hour_gan + branch


def get_four_pillars(year: int, month: int, day: int, hour: int, minute: int = 0) -> dict:
    """
    排四柱 (年柱/月柱/日柱/时柱)
    """
    dt = datetime(year, month, day, hour, minute)

    year_gz = get_year_ganzhi(year, dt)
    month_gz = get_month_ganzhi(year, month, day, dt)
    day_gz = get_day_ganzhi(year, month, day)
    hour_gz = get_hour_ganzhi(day_gz[:1], hour, minute)

    return {
        "year": year_gz,
        "month": month_gz,
        "day": day_gz,
        "hour": hour_gz,
    }


def _to_julian_day(year: int, month: int, day: int) -> float:
    """公历日期转儒略日"""
    if month <= 2:
        year -= 1
        month += 12

    A = year // 100
    B = 2 - A + A // 4

    jd = int(365.25 * (year + 4716)) + int(30.6001 * (month + 1)) + day + B - 1524.5
    return jd


def get_shengxiao(year: int, dt: datetime = None) -> str:
    """生肖 (以立春为界)"""
    animals = ["鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪"]
    if dt is None:
        dt = datetime(year, 2, 4)

    term = get_current_term(dt)
    if term.name in ("小寒", "大寒"):
        year = year - 1

    return animals[(year - 4) % 12]
