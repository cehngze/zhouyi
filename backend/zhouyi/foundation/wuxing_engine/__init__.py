"""
五行引擎
统一的五行属性查询与生克计算

五行: 金 木 水 火 土
相生: 木→火→土→金→水→木
相克: 木→土→水→火→金→木
"""

from zhouyi.utils.logger import logger


def init():
    """初始化五行引擎"""
    logger.info("  五行引擎就绪")


# 五行
WUXING = ["金", "木", "水", "火", "土"]

# 天干五行
TIAN_GAN_WUXING = {
    "甲": "木", "乙": "木",
    "丙": "火", "丁": "火",
    "戊": "土", "己": "土",
    "庚": "金", "辛": "金",
    "壬": "水", "癸": "水",
}

# 地支五行
DI_ZHI_WUXING = {
    "寅": "木", "卯": "木",
    "巳": "火", "午": "火",
    "申": "金", "酉": "金",
    "亥": "水", "子": "水",
    "辰": "土", "戌": "土", "丑": "土", "未": "土",
}

# 八卦五行
BAGUA_WUXING = {
    "乾": "金", "兑": "金",
    "震": "木", "巽": "木",
    "坎": "水", "离": "火",
    "坤": "土", "艮": "土",
}

# 方位五行
FANGWEI_WUXING = {
    "东": "木", "南": "火", "西": "金", "北": "水", "中": "土",
}

# 五行相生
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}

# 五行相克
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

# 十二长生
CHANG_SHENG = [
    "长生", "沐浴", "冠带", "临官", "帝旺",
    "衰", "病", "死", "墓", "绝", "胎", "养",
]

# 旺相休囚死 (四季旺衰)
WANG_XIANG_XIU_QIU_SI = {
    "春": {"木": "旺", "火": "相", "水": "休", "金": "囚", "土": "死"},
    "夏": {"火": "旺", "土": "相", "木": "休", "水": "囚", "金": "死"},
    "秋": {"金": "旺", "水": "相", "土": "休", "火": "囚", "木": "死"},
    "冬": {"水": "旺", "木": "相", "金": "休", "土": "囚", "火": "死"},
}


def get_wuxing(obj: str) -> str:
    """
    获取五行属性
    支持天干、地支、八卦、方位
    """
    if obj in TIAN_GAN_WUXING:
        return TIAN_GAN_WUXING[obj]
    if obj in DI_ZHI_WUXING:
        return DI_ZHI_WUXING[obj]
    if obj in BAGUA_WUXING:
        return BAGUA_WUXING[obj]
    if obj in FANGWEI_WUXING:
        return FANGWEI_WUXING[obj]
    return ""


def get_relation(wx1: str, wx2: str) -> str:
    """
    判断两个五行的关系
    返回: "生" / "被生" / "克" / "被克" / "比和"
    """
    if wx1 == wx2:
        return "比和"
    if SHENG.get(wx1) == wx2:
        return "生"
    if SHENG.get(wx2) == wx1:
        return "被生"
    if KE.get(wx1) == wx2:
        return "克"
    if KE.get(wx2) == wx1:
        return "被克"
    return ""


def get_sheng(wx: str) -> str:
    """我生者"""
    return SHENG.get(wx, "")


def get_ke(wx: str) -> str:
    """我克者"""
    return KE.get(wx, "")


def get_sheng_by(wx: str) -> str:
    """生我者"""
    for k, v in SHENG.items():
        if v == wx:
            return k
    return ""


def get_ke_by(wx: str) -> str:
    """克我者"""
    for k, v in KE.items():
        if v == wx:
            return k
    return ""


def get_season_status(wx: str, season: str) -> str:
    """
    获取五行在四季的旺衰状态
    返回: 旺/相/休/囚/死
    """
    return WANG_XIANG_XIU_QIU_SI.get(season, {}).get(wx, "")


def count_wuxing(items: list) -> dict:
    """
    统计五行分布
    输入: 天干地支列表
    返回: {"金": 2, "木": 1, ...}
    """
    result = {w: 0 for w in WUXING}
    for item in items:
        wx = get_wuxing(item)
        if wx:
            result[wx] += 1
    return result


def get_chang_sheng(day_gan: str, branch: str) -> str:
    """
    获取天干在地支上的十二长生状态
    TODO: 实现完整的十二长生推算
    """
    # 简化: 返回查表结果
    return "长生"  # TODO: 实现完整逻辑
