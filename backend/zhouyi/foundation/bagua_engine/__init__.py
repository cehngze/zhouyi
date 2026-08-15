"""
八卦引擎
先天后天八卦、方位、五行属性

先天八卦数: 乾1 兑2 离3 震4 巽5 坎6 艮7 坤8
后天八卦数(洛书): 坎1 坤2 震3 巽4 中5 乾6 兑7 艮8 离9
"""

from zhouyi.utils.logger import logger


def init():
    """初始化八卦引擎"""
    logger.info("  八卦引擎就绪")


# 八卦
BAGUA = ["乾", "兑", "离", "震", "巽", "坎", "艮", "坤"]

# 卦象 (从下到上, 1=阳爻, 0=阴爻)
BAGUA_YAO = {
    "乾": [1, 1, 1],  # ☰
    "兑": [1, 1, 0],  # ☱
    "离": [1, 0, 1],  # ☲
    "震": [1, 0, 0],  # ☳
    "巽": [0, 1, 1],  # ☴
    "坎": [0, 1, 0],  # ☵
    "艮": [0, 0, 1],  # ☶
    "坤": [0, 0, 0],  # ☷
}

# 八卦符号
BAGUA_SYMBOL = {
    "乾": "☰", "兑": "☱", "离": "☲", "震": "☳",
    "巽": "☴", "坎": "☵", "艮": "☶", "坤": "☷",
}

# 先天八卦数
XIANTIAN_NUM = {
    "乾": 1, "兑": 2, "离": 3, "震": 4,
    "巽": 5, "坎": 6, "艮": 7, "坤": 8,
}

# 后天八卦数 (洛书)
HOUTIAN_NUM = {
    "坎": 1, "坤": 2, "震": 3, "巽": 4,
    "中": 5, "乾": 6, "兑": 7, "艮": 8, "离": 9,
}

# 后天八卦方位
HOUTIAN_FANGWEI = {
    "坎": "北", "艮": "东北", "震": "东", "巽": "东南",
    "离": "南", "坤": "西南", "兑": "西", "乾": "西北",
}

# 八卦五行
BAGUA_WUXING = {
    "乾": "金", "兑": "金",
    "震": "木", "巽": "木",
    "坎": "水", "离": "火",
    "坤": "土", "艮": "土",
}

# 八卦阴阳
BAGUA_YIN_YANG = {
    "乾": "阳", "震": "阳", "坎": "阳", "艮": "阳",
    "坤": "阴", "巽": "阴", "离": "阴", "兑": "阴",
}

# 64卦名 (上卦×下卦)  — 共 64 卦，两字名（周易序卦传）
HEXAGRAM_NAMES = {
    ("乾", "乾"): "乾",
    ("坤", "坤"): "坤",
    ("坎", "震"): "屯",
    ("艮", "坎"): "蒙",
    ("坎", "乾"): "需",
    ("乾", "坎"): "讼",
    ("坤", "坎"): "师",
    ("坎", "坤"): "比",
    ("巽", "乾"): "小畜",
    ("乾", "兑"): "履",
    ("坤", "乾"): "泰",
    ("乾", "坤"): "否",
    ("乾", "离"): "同人",
    ("离", "乾"): "大有",
    ("坤", "艮"): "谦",
    ("震", "坤"): "豫",
    ("兑", "震"): "随",
    ("艮", "巽"): "蛊",
    ("坤", "兑"): "临",
    ("巽", "坤"): "观",
    ("离", "震"): "噬嗑",
    ("艮", "离"): "贲",
    ("艮", "坤"): "剥",
    ("坤", "震"): "复",
    ("乾", "震"): "无妄",
    ("艮", "乾"): "大畜",
    ("艮", "震"): "颐",
    ("兑", "巽"): "大过",
    ("坎", "坎"): "坎",
    ("离", "离"): "离",
    ("兑", "艮"): "咸",
    ("震", "巽"): "恒",
    ("乾", "艮"): "遁",
    ("震", "乾"): "大壮",
    ("离", "坤"): "晋",
    ("坤", "离"): "明夷",
    ("巽", "离"): "家人",
    ("离", "兑"): "睽",
    ("坎", "艮"): "蹇",
    ("震", "坎"): "解",
    ("艮", "兑"): "损",
    ("巽", "震"): "益",
    ("兑", "乾"): "夬",
    ("乾", "巽"): "姤",
    ("兑", "坤"): "萃",
    ("坤", "巽"): "升",
    ("兑", "坎"): "困",
    ("坎", "巽"): "井",
    ("兑", "离"): "革",
    ("离", "巽"): "鼎",
    ("震", "震"): "震",
    ("艮", "艮"): "艮",
    ("巽", "艮"): "渐",
    ("震", "兑"): "归妹",
    ("震", "离"): "丰",
    ("离", "艮"): "旅",
    ("巽", "巽"): "巽",
    ("兑", "兑"): "兑",
    ("巽", "坎"): "涣",
    ("坎", "兑"): "节",
    ("巽", "兑"): "中孚",
    ("震", "艮"): "小过",
    ("坎", "离"): "既济",
    ("离", "坎"): "未济",
}

# 八宫归属 (每宫八卦)
BA_GONG = {
    "乾": ["乾", "夬", "大有", "大壮", "小畜", "需", "大畜", "泰"],
    "兑": ["履", "兑", "睽", "归妹", "中孚", "节", "损", "临"],
    "离": ["同人", "革", "离", "丰", "家人", "既济", "贲", "明夷"],
    "震": ["无妄", "随", "噬嗑", "震", "益", "屯", "颐", "复"],
    "巽": ["姤", "大过", "鼎", "恒", "巽", "井", "蛊", "升"],
    "坎": ["讼", "困", "未济", "解", "涣", "坎", "蒙", "师"],
    "艮": ["遁", "咸", "旅", "小过", "渐", "蹇", "艮", "谦"],
    "坤": ["否", "萃", "晋", "豫", "观", "比", "剥", "坤"],
}


def get_hexagram(upper: str, lower: str) -> str:
    """
    根据上卦和下卦获取64卦名
    """
    return HEXAGRAM_NAMES.get((upper, lower), f"{upper}{lower}")


def get_hexagram_by_yao(yao: list) -> str:
    """
    根据六爻获取卦名
    输入: [初爻, 二爻, 三爻, 四爻, 五爻, 上爻] (1=阳, 0=阴)
    """
    lower = _yao_to_trigram(yao[:3])
    upper = _yao_to_trigram(yao[3:6])
    return get_hexagram(upper, lower)


def _yao_to_trigram(yao3: list) -> str:
    """三爻转八卦"""
    for gua, yao_pattern in BAGUA_YAO.items():
        if yao3 == yao_pattern:
            return gua
    return "乾"


def get_bagua_num(gua: str, system: str = "xiantian") -> int:
    """
    获取八卦数
    system: "xiantian" (先天) 或 "houtian" (后天)
    """
    if system == "xiantian":
        return XIANTIAN_NUM.get(gua, 0)
    else:
        return HOUTIAN_NUM.get(gua, 0)


def get_bagua_by_num(num: int, system: str = "xiantian") -> str:
    """
    根据数获取八卦
    """
    if system == "xiantian":
        for gua, n in XIANTIAN_NUM.items():
            if n == num:
                return gua
    else:
        for gua, n in HOUTIAN_NUM.items():
            if n == num:
                return gua
    return "乾"


def get_bagua_wuxing(gua: str) -> str:
    """获取八卦五行"""
    return BAGUA_WUXING.get(gua, "")


def get_bagua_fangwei(gua: str) -> str:
    """获取八卦方位"""
    return HOUTIAN_FANGWEI.get(gua, "")


def generate_bian_gua(yao: list, dong_yao_indices: list) -> list:
    """
    生成变卦 (动爻变)
    输入: 原卦六爻, 动爻索引列表
    返回: 变卦六爻
    """
    bian = yao.copy()
    for idx in dong_yao_indices:
        bian[idx] = 1 - bian[idx]  # 阴阳互变
    return bian


def generate_hu_gua(yao: list) -> list:
    """
    生成互卦
    取2,3,4爻为下互卦, 取3,4,5爻为上互卦
    """
    lower = [yao[1], yao[2], yao[3]]  # 二三四爻
    upper = [yao[2], yao[3], yao[4]]  # 三四五爻
    return lower + upper


def generate_cuo_gua(yao: list) -> list:
    """
    生成错卦 (全爻互变)
    """
    return [1 - y for y in yao]


def generate_zong_gua(yao: list) -> list:
    """
    生成综卦 (上下倒置)
    """
    return yao[::-1]

# ===== 64 卦完整数据加载 (来自 data/zhouyi/hexagrams_64.json) =====
# 对外提供快速查表: HEXAGRAM_BY_NUMBER / HEXAGRAM_BY_NAME / HEXAGRAM_BY_YAO
# 数据结构 = hexagrams_64.json 中每个元素 (number/name/upper/lower/binary/gua_ci/yao_ci/da_xiang/xiao_xiang/summary/popular/...)

from typing import Dict, Tuple, List, Any as _Any

HEXAGRAM_BY_NUMBER: "Dict[int, dict]" = {}
HEXAGRAM_BY_NAME: "Dict[str, dict]" = {}
HEXAGRAM_BY_YAO: "Dict[Tuple[int, ...], dict]" = {}


def _load_hexagrams_db() -> bool:
    """从 data/zhouyi/hexagrams_64.json 加载 64 卦完整数据。失败返回 False（不抛）。"""
    global HEXAGRAM_BY_NUMBER, HEXAGRAM_BY_NAME, HEXAGRAM_BY_YAO
    if HEXAGRAM_BY_NUMBER:
        return True
    try:
        import json as _json
        from pathlib import Path as _Path
        # 基于 zhouyi/config.py 的 ENGINE_DATA_DIRS["zhouyi"] 定位
        _root = _Path(__file__).resolve().parents[3]  # backend/
        _p = _root / "data" / "zhouyi" / "hexagrams_64.json"
        if not _p.exists():
            return False
        with open(_p, encoding="utf-8") as _f:
            _arr = _json.load(_f).get("hexagrams", [])
        if len(_arr) != 64:
            return False
        _by_num, _by_name, _by_yao = {}, {}, {}
        for _h in _arr:
            _by_num[_h["number"]] = _h
            _by_name[_h["name"]] = _h
            _by_yao[tuple(_h["binary"])] = _h
        HEXAGRAM_BY_NUMBER, HEXAGRAM_BY_NAME, HEXAGRAM_BY_YAO = _by_num, _by_name, _by_yao
        return True
    except Exception:
        return False


# 启动时尝试加载一次；失败也不影响旧接口 (HEXAGRAM_NAMES 仍可用)
_hexagrams_loaded = _load_hexagrams_db()


def get_hexagram_info(yao: List[int]) -> dict:
    """根据 6 爻数组返回该卦完整信息 (失败时返回最小兼容 dict)。"""
    if not _hexagrams_loaded:
        _load_hexagrams_db()
    return HEXAGRAM_BY_YAO.get(tuple(yao), {
        "number": 0, "name": get_hexagram_by_yao(yao),
        "gua_ci": "", "yao_ci": [""] * 6, "da_xiang": "",
    })


def get_hexagram_info_by_name(name: str) -> dict:
    """按两字卦名查完整信息。"""
    if not _hexagrams_loaded:
        _load_hexagrams_db()
    return HEXAGRAM_BY_NAME.get(name, {"name": name, "gua_ci": "", "yao_ci": [""] * 6, "da_xiang": ""})


def get_hexagram_info_by_number(number: int) -> dict:
    """按周易卦序 (1..64) 查完整信息。"""
    if not _hexagrams_loaded:
        _load_hexagrams_db()
    return HEXAGRAM_BY_NUMBER.get(number, {"number": number, "name": "", "gua_ci": "", "yao_ci": [""] * 6, "da_xiang": ""})

