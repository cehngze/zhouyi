"""
天干地支引擎
天干地支的推算与关系判断

天干五合: 甲己合土、乙庚合金、丙辛合水、丁壬合木、戊癸合火
地支六合: 子丑合、寅亥合、卯戌合、辰酉合、巳申合、午未合
地支三合: 申子辰合水、亥卯未合木、寅午戌合火、巳酉丑合金
地支六冲: 子午冲、丑未冲、寅申冲、卯酉冲、辰戌冲、巳亥冲
地支三刑: 寅巳申、丑戌未等
地支相害: 子未害、丑午害等
"""

from zhouyi.utils.logger import logger


def init():
    """初始化天干地支引擎"""
    logger.info("  天干地支引擎就绪")


# 天干
TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]

# 天干阴阳
GAN_YIN_YANG = {
    "甲": "阳", "丙": "阳", "戊": "阳", "庚": "阳", "壬": "阳",
    "乙": "阴", "丁": "阴", "己": "阴", "辛": "阴", "癸": "阴",
}

# 地支
DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

# 地支阴阳
ZHI_YIN_YANG = {
    "子": "阳", "寅": "阳", "辰": "阳", "午": "阳", "申": "阳", "戌": "阳",
    "丑": "阴", "卯": "阴", "巳": "阴", "未": "阴", "酉": "阴", "亥": "阴",
}

# 六十甲子
LIU_SHI_JIA_ZI = [
    TIAN_GAN[i % 10] + DI_ZHI[i % 12]
    for i in range(60)
]

# 天干五合
TIAN_GAN_HE = {
    ("甲", "己"): "土", ("乙", "庚"): "金",
    ("丙", "辛"): "水", ("丁", "壬"): "木",
    ("戊", "癸"): "火",
}

# 地支六合
LIU_HE = {
    ("子", "丑"): "土", ("寅", "亥"): "木",
    ("卯", "戌"): "火", ("辰", "酉"): "金",
    ("巳", "申"): "水", ("午", "未"): "土",
}

# 地支三合
SAN_HE = {
    ("申", "子", "辰"): "水",
    ("亥", "卯", "未"): "木",
    ("寅", "午", "戌"): "火",
    ("巳", "酉", "丑"): "金",
}

# 地支六冲
LIU_CHONG = {
    ("子", "午"): True, ("丑", "未"): True,
    ("寅", "申"): True, ("卯", "酉"): True,
    ("辰", "戌"): True, ("巳", "亥"): True,
}

# 地支三刑
SAN_XING = {
    ("寅", "巳", "申"): "无恩之刑",
    ("丑", "戌", "未"): "恃势之刑",
    ("子", "卯"): "无礼之刑",
    ("辰", "午", "酉", "亥"): "自刑",
}

# 地支相害
XIANG_HAI = {
    ("子", "未"): True, ("丑", "午"): True,
    ("寅", "巳"): True, ("卯", "辰"): True,
    ("申", "亥"): True, ("酉", "戌"): True,
}

# 地支会局
HUI_JU = {
    ("寅", "卯", "辰"): "木",
    ("巳", "午", "未"): "火",
    ("申", "酉", "戌"): "金",
    ("亥", "子", "丑"): "水",
}

# 六十甲子纳音 (部分, 完整需预建数据表)
NAYIN = {
    "甲子乙丑": "海中金", "丙寅丁卯": "炉中火",
    "戊辰己巳": "大林木", "庚午辛未": "路旁土",
    "壬申癸酉": "剑锋金", "甲戌乙亥": "山头火",
    "丙子丁丑": "涧下水", "戊寅己卯": "城头土",
    "庚辰辛巳": "白蜡金", "壬午癸未": "杨柳木",
    "甲申乙酉": "泉中水", "丙戌丁亥": "屋上土",
    "戊子己丑": "霹雳火", "庚寅辛卯": "松柏木",
    "壬辰癸巳": "长流水", "甲午乙未": "砂石金",
    "丙申丁酉": "山下火", "戊戌己亥": "平地木",
    "庚子辛丑": "壁上土", "壬寅癸卯": "金箔金",
    "甲辰乙巳": "覆灯火", "丙午丁未": "天河水",
    "戊申己酉": "大驿土", "庚戌辛亥": "钗钏金",
    "壬子癸丑": "桑柘木", "甲寅乙卯": "大溪水",
    "丙辰丁巳": "沙中土", "戊午己未": "天上火",
    "庚申辛酉": "石榴木", "壬戌癸亥": "大海水",
}


def get_nayin(ganzhi: str) -> str:
    """
    获取六十甲子纳音
    输入: 如 "甲子" / "乙丑"
    """
    for key, value in NAYIN.items():
        if ganzhi in key:
            return value
    return ""


def check_gan_he(gan1: str, gan2: str) -> str:
    """
    检查天干五合
    返回: 合化后的五行, 若不合返回 ""
    """
    pair = tuple(sorted([gan1, gan2]))
    for (a, b), wx in TIAN_GAN_HE.items():
        if pair == tuple(sorted([a, b])):
            return wx
    return ""


def check_liu_he(zhi1: str, zhi2: str) -> str:
    """
    检查地支六合
    返回: 合化后的五行, 若不合返回 ""
    """
    pair = tuple(sorted([zhi1, zhi2]))
    for (a, b), wx in LIU_HE.items():
        if pair == tuple(sorted([a, b])):
            return wx
    return ""


def check_san_he(zhi1: str, zhi2: str, zhi3: str) -> str:
    """
    检查地支三合
    返回: 合化后的五行, 若不合返回 ""
    """
    triple = tuple(sorted([zhi1, zhi2, zhi3]))
    for key, wx in SAN_HE.items():
        if triple == tuple(sorted(key)):
            return wx
    return ""


def check_chong(zhi1: str, zhi2: str) -> bool:
    """检查地支六冲"""
    pair = tuple(sorted([zhi1, zhi2]))
    for key in LIU_CHONG:
        if pair == tuple(sorted(key)):
            return True
    return False


def check_hai(zhi1: str, zhi2: str) -> bool:
    """检查地支相害"""
    pair = tuple(sorted([zhi1, zhi2]))
    for key in XIANG_HAI:
        if pair == tuple(sorted(key)):
            return True
    return False


def check_hui_ju(zhi1: str, zhi2: str, zhi3: str) -> str:
    """
    检查地支会局
    返回: 会局五行, 若不合返回 ""
    """
    triple = tuple(sorted([zhi1, zhi2, zhi3]))
    for key, wx in HUI_JU.items():
        if triple == tuple(sorted(key)):
            return wx
    return ""


def get_xun_shou(ganzhi: str) -> str:
    """
    获取旬首 (六甲旬首)
    用于奇门遁甲和空亡判断
    """
    # 六甲旬首
    xun_shou_map = {
        "甲子": "甲子", "甲戌": "甲戌", "甲申": "甲申",
        "甲午": "甲午", "甲辰": "甲辰", "甲寅": "甲寅",
    }

    # 找到该干支所属的旬
    idx = LIU_SHI_JIA_ZI.index(ganzhi) if ganzhi in LIU_SHI_JIA_ZI else -1
    if idx < 0:
        return ""

    xun_idx = (idx // 10) * 10
    return LIU_SHI_JIA_ZI[xun_idx]


def get_kong_wang(ganzhi: str) -> tuple:
    """
    获取空亡地支
    根据日柱所属旬确定空亡
    返回: (空亡地支1, 空亡地支2)
    """
    xun = get_xun_shou(ganzhi)
    xun_zhi = xun[1]  # 旬首地支

    # 旬首地支之后两个地支为空亡
    zhi_idx = DI_ZHI.index(xun_zhi)
    kong1 = DI_ZHI[(zhi_idx + 1) % 12]  # 实际是向后数, 需要修正
    kong2 = DI_ZHI[(zhi_idx + 2) % 12]

    # 修正: 空亡 = 旬首地支的前两位
    kong1 = DI_ZHI[(zhi_idx - 2) % 12]
    kong2 = DI_ZHI[(zhi_idx - 1) % 12]

    return (kong1, kong2)
