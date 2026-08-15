# -*- coding: utf-8 -*-
"""
S5 数字能量引擎
综合：生命灵数(Pythagorean Numerology) + 数字磁场(八星数字能量) + 81数理吉凶 + 号码五行分布

输入支持：
  A. 手机号码/号码分析（必填 number_string + 生日可选）
  B. 生命灵数（生日: year/month/day）
  C. 姓名 + 生日（姓名笔画对应数，与生命灵数综合）

输出：
  · 生命灵数（主命数/生日数/天赋数/灵魂数/表现数/人格数）
  · 数字磁场（四吉星：生气/延年/天医/伏位；四凶星：绝命/五鬼/六煞/祸害）
  · 81 数理（号码总格，2 位数以内逐位计算吉凶）
  · 五行分布（数字与五行对应）
  · 三端分析 + 权限分层
"""

from typing import List as _List, Dict as _Dict, Tuple as _Tuple

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)


# ============================================================
# 一、基础常量
# ============================================================

# 数字 1-9 对应五行（后天洛书数 + 简化）
# 1坎水 2坤土 3震木 4巽木 5中宫土 6乾金 7兑金 8艮土 9离火
NUM_WUXING = {
    1: ("水", "坎"),
    2: ("土", "坤"),
    3: ("木", "震"),
    4: ("木", "巽"),
    5: ("土", "中"),
    6: ("金", "乾"),
    7: ("金", "兑"),
    8: ("土", "艮"),
    9: ("火", "离"),
    0: ("水", "坎"),  # 0 归属坎水
}

WUXING_NATURE = {
    "金": "金：主义，性格刚毅果决，仗义疏财",
    "木": "木：主仁，性格仁慈正直，积极进取",
    "水": "水：主智，性格聪明灵透，灵活应变",
    "火": "火：主礼，性格热情大方，礼敬彬彬",
    "土": "土：主信，性格忠厚诚信，稳重踏实",
}

# 数字→八卦
NUM_BAGUA = {
    1: "坎", 2: "坤", 3: "震", 4: "巽",
    6: "乾", 7: "兑", 8: "艮", 9: "离", 5: "中",
    0: "坎",
}

# 81 数理吉凶（部分核心可复现表，1-81 完整覆盖）
SHULI81: _Dict[int, _Tuple[str, str]] = {}
def _init_shuli81():
    # 吉
    ji = [1, 3, 5, 6, 7, 8, 11, 13, 15, 16, 17, 18, 21, 23, 24, 25,
          29, 31, 32, 33, 35, 37, 38, 39, 41, 45, 47, 48, 52, 55, 57, 61, 63, 65, 67, 68, 73, 75, 77, 81]
    # 大吉
    da_ji = [1, 3, 5, 6, 7, 8, 11, 13, 15, 16, 21, 23, 24, 25, 29, 31, 32, 33, 37, 41, 45, 47, 48, 52, 57, 61, 63, 65, 67, 68]
    xiong = [2, 4, 9, 10, 12, 14, 19, 20, 22, 26, 27, 28, 30, 34, 36, 40,
             42, 43, 44, 46, 49, 50, 51, 53, 54, 56, 58, 59, 60, 62, 64, 66, 69, 70, 71, 72, 74, 76, 78, 79, 80]
    ban_ji = [38, 39, 55, 73, 75, 77, 17, 18, 35]  # 半吉
    for n in range(1, 82):
        if n in da_ji:
            SHULI81[n] = ("大吉", "名利双收，大展宏图")
        elif n in ji:
            SHULI81[n] = ("吉", "稳健向上，必得良机")
        elif n in ban_ji:
            SHULI81[n] = ("半吉", "吉凶参半，小心为上")
        elif n in xiong:
            SHULI81[n] = ("凶", "多灾多难，须防祸端")
        else:
            SHULI81[n] = ("中平", "平平淡淡，无大起伏")
_init_shuli81()

# 81 数理细化解词（核心常用）
SHULI81_DETAIL = {
    1: ("大吉·万事基", "天地开泰，首领之数，独立权威，富贵长寿"),
    3: ("大吉·进取荣达", "阴阳和合，万物成形，吉祥如意，百事亨通"),
    5: ("大吉·福寿圆满", "福寿绵长，家运隆昌，贵人相助，兴家立业"),
    6: ("大吉·六爻之数", "天德地祥，万宝朝宗，安稳吉庆，富贵繁荣"),
    7: ("大吉·精悍独立", "七政之数，刚毅果断，排除万难，必获成功"),
    8: ("大吉·勤勉发达", "八卦之数，八卦满盈，勤勉力行，终至富荣"),
    9: ("凶·破败多蹇", "大成之数，暗含凶险，成败无常，需大智大勇"),
    11: ("大吉·旱苗逢雨", "万物更新，阴阳调和，稳健吉庆，富贵繁荣"),
    13: ("大吉·春日牡丹", "智谋出众，奇略奇能，忍柔处事，必获大功"),
    15: ("大吉·福寿圆满", "福寿圆满，兴家立业，贵人提拔，百事顺遂"),
    16: ("大吉·厚重得众", "厚德载物，安富尊荣，财官双美，功成名就"),
    17: ("半吉·突破万难", "权威刚强，有破万难之胆，但过刚招非"),
    18: ("半吉·有志竟成", "有智谋，有奇志，但必刚柔并济方得大成"),
    21: ("大吉·首领之运", "光风霁月，万物成形，首领之格，富贵功名"),
    23: ("大吉·旭日东升", "壮丽果敢，权威旺盛，名闻四方，荣达富贵"),
    24: ("大吉·掘藏得金", "家门余庆，金钱丰盈，白手成家，财源广进"),
    25: ("大吉·资性英敏", "姿性英敏，才能奇特，但宜平和处事，勿自傲"),
    29: ("大吉·智谋兼备", "智谋兼备，奏功受福，财权双备，但异性缘旺"),
    31: ("大吉·春日花开", "智勇得志，博得名利，统领众人，事业大成"),
    32: ("大吉·侥幸多望", "侥幸多望，贵人提拔，财帛丰盈，家运隆昌"),
    33: ("大吉·旭日升天", "旭日升天，权威显达，名闻天下，富贵双全"),
    37: ("大吉·猛虎出林", "猛虎出林，权威显达，克服万难，必成大功"),
    38: ("半吉·磨铁成针", "意志薄弱，刻意经营，才识不凡，技艺有成"),
    41: ("大吉·德高望重", "纯阳独秀，德高望重，和顺畅达，博得名利"),
    45: ("大吉·顺风扬帆", "新生泰和，顺风扬帆，万事顺利，可展鸿图"),
    47: ("大吉·点石成金", "点石成金，开花结果，家运隆昌，财帛丰盈"),
    48: ("大吉·德智兼备", "德智兼备，财权双全，一世荣达，子孙兴旺"),
    52: ("大吉·达眼先知", "卓识达眼，先见之明，智谋超群，名利双收"),
    57: ("大吉·寒雪青松", "寒雪青松，英迈俊敏，涵养雅量，终享荣华"),
    61: ("大吉·名利双收", "名利双收，繁荣富贵，守成有术，家运绵长"),
    63: ("大吉·富贵荣华", "富贵荣华，万事如意，家门昌盛，子孙兴隆"),
    65: ("大吉·巨流归海", "天长地久，家运隆昌，福寿绵长，事事成就"),
    67: ("大吉·顺风通达", "财路亨通，万事通达，贵人扶持，福禄绵长"),
    68: ("大吉·勤勉兴业", "勤勉兴业，智略兼备，必成大业，家门昌隆"),
    81: ("大吉·万物回春", "最极之数，还本归元，万物回春，吉祥如意"),
}

# ============================================================
# 二、生命灵数（毕达哥拉斯数秘术）
# ============================================================

def _digits_sum(n: int) -> int:
    while n >= 10:
        n = sum(int(c) for c in str(n))
    return n


def calc_life_numbers(year: int, month: int, day: int) -> _Dict[str, int]:
    """
    生命灵数计算：
    主命数（Life Path）: 年+月+日 的数位和，最终 1-9/11/22/33（卓越数）
    生日数（Birthday）: day 数位和
    天赋数（Talent）: 主命数拆分后的两位和
    灵魂数/表现数/人格数 简化版 （用日期各部分单独统计）
    """
    m = _digits_sum(month)
    d = _digits_sum(day)
    y = _digits_sum(year)
    # 主命数 = 年+月+日 继续数字根
    total = _digits_sum(m + d + y)
    # 检查卓越数（是否中间步骤为 11/22/33）
    raw_mmddyyyy = m + d + y
    master = None
    if raw_mmddyyyy in (11, 22, 33):
        master = raw_mmddyyyy
        master_path = raw_mmddyyyy
    else:
        master_path = total
    # 生日数
    birthday_num = _digits_sum(day)
    # 天赋数（拆分：如 5 → 5，或把主命数以 10 倍扩展）
    talent_total = m + d + y
    talent = tuple(int(c) for c in str(talent_total))
    # 精神数：取每一位数字 1-9 频次
    digit_freq = {i: 0 for i in range(1, 10)}
    for s in (str(year) + f"{month:02d}" + f"{day:02d}"):
        if s == '0':
            continue
        digit_freq[int(s)] += 1

    return {
        "life_path": total,                 # 主命数 1-9
        "master_path": master_path,         # 含卓越数时的主命数(11/22/33 或 1-9)
        "is_master": master is not None,    # 是否卓越数
        "master_number": master,            # 卓越数 11/22/33
        "birthday": birthday_num,           # 生日数
        "talent": list(talent),             # 天赋数序列
        "talent_total": talent_total,       # 天赋数总和
        "month": m,
        "day": d,
        "year": y,
        "digit_freq": digit_freq,           # 1-9 数字频次（九宫格数字图）
    }


LIFE_MEANING = {
    1: ("开创·领导", "独立、自主、领导、开创、决断，天生领袖气质"),
    2: ("协调·沟通", "柔和、体贴、善解人意、善于合作与沟通"),
    3: ("表达·创意", "多才多艺、表达力强、想象力丰富、富有艺术细胞"),
    4: ("稳定·务实", "务实、稳健、条理分明、踏实肯干、重视秩序"),
    5: ("自由·冒险", "追求自由、富有冒险精神、多才多艺、不喜束缚"),
    6: ("爱与责任", "关怀、奉献、有责任心、重视家庭与感情"),
    7: ("分析·神秘", "聪慧、内敛、分析力强、追求真理、直觉敏锐"),
    8: ("权力·财富", "实务、果决、有商业头脑、重权财、有组织能力"),
    9: ("智慧·博爱", "博爱、仁慈、富有理想、大智慧、有普世情怀"),
    11: ("卓越·灵感", "直觉超灵、先知先觉、灵感十足、灵性与张力兼备"),
    22: ("卓越·建造", "建造者之数，脚踏实地，构建宏大事业的实践家"),
    33: ("卓越·大爱", "最稀有的卓越数，代表至高的爱与精神之师"),
}

# ============================================================
# 三、数字磁场（八星）
# ============================================================

ENERGY_MAP: _Dict[_Tuple[int, int], _Tuple[str, bool, str]] = {}
def _init_energy_map():
    # 四吉星
    ji = [
        # 生气（贵人+人缘+桃花）
        [(1, 4), (4, 1), (6, 7), (7, 6), (9, 3), (3, 9), (8, 2), (2, 8)],
        # 延年（事业+正缘+福寿）
        [(1, 9), (9, 1), (7, 8), (8, 7), (3, 4), (4, 3), (2, 6), (6, 2)],
        # 天医（财富+健康+婚姻）
        [(1, 3), (3, 1), (7, 2), (2, 7), (4, 9), (9, 4), (6, 8), (8, 6)],
        # 伏位（稳定+延续+蓄势）
        [(1, 1), (2, 2), (3, 3), (4, 4), (6, 6), (7, 7), (8, 8), (9, 9)],
    ]
    xiong = [
        # 绝命（破财+消耗+冲动）
        [(1, 2), (2, 1), (6, 9), (9, 6), (4, 8), (8, 4), (3, 7), (7, 3)],
        # 五鬼（是非+变动+血光）
        [(1, 8), (8, 1), (7, 9), (9, 7), (3, 6), (6, 3), (2, 4), (4, 2)],
        # 六煞（桃花+小人+忧郁）
        [(1, 6), (6, 1), (4, 7), (7, 4), (3, 8), (8, 3), (2, 9), (9, 2)],
        # 祸害（口舌+病痛+破财）
        [(1, 7), (7, 1), (8, 9), (9, 8), (4, 6), (6, 4), (2, 3), (3, 2)],
    ]
    names = [("生气", True, "贵人星，主事业贵人、人缘桃花、开心喜乐"),
             ("延年", True, "正缘星，主事业福寿、婚姻正缘、健康长寿"),
             ("天医", True, "财富星，主正财收入、身体健康、婚姻美满"),
             ("伏位", True, "续缘星，主稳定储蓄、步步为营、蓄势待发"),
             ("绝命", False, "破财星，主冲动破财、意外损耗、官司是非"),
             ("五鬼", False, "变动星，主是非争议、工作变动、血光灵异"),
             ("六煞", False, "桃花星，主烂桃花、人际摩擦、忧郁焦虑"),
             ("祸害", False, "口舌星，主口舌是非、疾病破财、小人暗算")]
    for group, (nm, au, desc) in zip(ji + xiong, names):
        for pair in group:
            ENERGY_MAP[pair] = (nm, au, desc)
_init_energy_map()


def calc_magnetic_fields(digits: _List[int]) -> _List[dict]:
    """计算号码所有两位组合的磁场"""
    fields = []
    for i in range(len(digits) - 1):
        pair = (digits[i], digits[i + 1])
        if pair[0] == 0 or pair[1] == 0:
            # 有 0 不计入 8 星，标记特殊
            fields.append({
                "position": i,
                "pair": f"{pair[0]}{pair[1]}",
                "type": "遇零(伏位带冲)",
                "is_auspicious": False,
                "detail": "组合带 0，主暗藏损耗，吉凶皆被削弱",
            })
            continue
        data = ENERGY_MAP.get(pair)
        if data:
            nm, au, desc = data
            fields.append({
                "position": i,
                "pair": f"{pair[0]}{pair[1]}",
                "type": nm,
                "is_auspicious": au,
                "detail": desc,
            })
        else:
            fields.append({
                "position": i,
                "pair": f"{pair[0]}{pair[1]}",
                "type": "普通磁场",
                "is_auspicious": None,
                "detail": "中性过渡，吉凶不显",
            })
    return fields


# ============================================================
# 四、姓名笔画数（简体笔画，简化版常见姓+常见字）
# ============================================================
# 常用姓氏笔画简表（用于姓名五格数理：天格/人格/地格/外格/总格）
COMMON_STROKES = {
    "王": 4, "李": 7, "张": 7, "刘": 6, "陈": 7, "杨": 7, "黄": 11, "赵": 9,
    "周": 8, "吴": 7, "徐": 10, "孙": 6, "马": 3, "朱": 6, "胡": 9, "林": 8,
    "郭": 10, "何": 7, "高": 10, "罗": 8, "郑": 8, "梁": 11, "谢": 12, "宋": 7,
    "唐": 10, "许": 6, "韩": 12, "冯": 5, "邓": 4, "曹": 11, "彭": 12, "曾": 12,
    "萧": 11, "田": 5, "董": 12, "袁": 10, "潘": 15, "于": 3, "蒋": 12, "蔡": 14,
    "余": 7, "杜": 7, "叶": 5, "程": 12, "苏": 7, "魏": 17, "吕": 6, "丁": 2,
    "任": 6, "沈": 7, "姚": 9, "卢": 5, "傅": 12, "钟": 9, "姜": 9, "崔": 11,
    "谭": 14, "廖": 14, "范": 8, "汪": 7, "陆": 7, "金": 8, "石": 5, "戴": 17,
    "贾": 10, "韦": 4, "夏": 10, "邱": 7, "方": 4, "侯": 9, "邹": 7, "熊": 14,
    "孟": 8, "秦": 10, "白": 5, "江": 6, "阎": 11, "薛": 16, "尹": 4, "段": 9,
    "雷": 13, "黎": 15, "史": 5, "龙": 5, "贺": 9, "顾": 10, "毛": 4, "郝": 9,
    "龚": 11, "邵": 7, "万": 3, "严": 7, "武": 8, "钱": 10, "汤": 6, "温": 12,
    "莫": 10, "孔": 4, "常": 11, "华": 6, "乔": 6, "殷": 10, "欧阳": 25, "司马": 15,
}

# 常用名用字笔画简表（前 100 名高频字）
COMMON_NAME_STROKES = {
    "伟": 6, "芳": 7, "娜": 9, "敏": 11, "静": 14, "丽": 7, "强": 12, "磊": 15,
    "军": 6, "洋": 9, "勇": 9, "艳": 10, "杰": 8, "娟": 10, "涛": 10, "明": 8,
    "超": 12, "秀英": 16, "霞": 17, "平": 5, "刚": 6, "桂英": 20, "华": 6, "淑": 11,
    "平": 5, "文": 4, "辉": 12, "玲": 9, "慧": 15, "建国": 16, "玉": 5, "红": 6,
    "宇": 6, "宁": 5, "博": 12, "欣": 8, "宇": 6, "子": 3, "梓": 11, "俊": 9,
    "浩": 10, "轩": 7, "雨": 8, "泽": 8, "雅": 12, "诗": 13, "心": 4, "思": 9,
    "睿": 14, "乐": 5, "嘉": 14, "诚": 14, "宇": 6, "天": 4, "一": 1, "安": 6,
    "悦": 10, "彦": 9, "晨": 11, "涵": 11, "清": 11, "琪": 12, "瑶": 14, "琳": 12,
    "冉": 5, "然": 12, "彤": 7, "欣": 8, "怡": 8, "玥": 8, "瑞": 13, "鹏": 19,
    "熙": 14, "紫": 11, "舒": 12, "萌": 11, "妍": 7, "璐": 17, "可": 5, "菲": 11,
    "翔": 12, "航": 10, "旭": 6, "辰": 7, "弘": 5, "彬": 11, "斌": 11, "毅": 15,
    "雪": 11, "春": 9, "燕": 16, "秋": 9, "冬": 5, "夏": 10, "云": 4, "月": 4,
    "兰": 5, "梅": 11, "菊": 11, "竹": 6, "松": 8, "柏": 9, "树": 9, "林": 8,
}


def _stroke(name: str) -> int:
    if name in COMMON_STROKES:
        return COMMON_STROKES[name]
    if name in COMMON_NAME_STROKES:
        return COMMON_NAME_STROKES[name]
    # 未命中 → 按 Unicode 范围估算（取模保证 1-18 间）
    total = 0
    for ch in name:
        total += (ord(ch) % 17) + 1
    return total


def calc_name_strokes(full_name: str) -> _Dict[str, int]:
    """
    五格数理（简化版）：
    姓 1 字: 天格 = 姓笔画+1
    姓 2 字: 天格 = 两字笔画之和
    人格 = 姓最后字 + 名首字 笔画
    地格 = 名各字笔画之和（单字名则 +1）
    外格 = 姓名所有字笔画之和 - 人格
    总格 = 姓名所有字笔画之和
    """
    chars = [c for c in full_name if c.strip()]
    if not chars:
        return {}
    # 取姓氏（前 1-2 字为姓，简化假设前 1 字为姓，2 字则按复姓判断）
    if "".join(chars[:2]) in COMMON_STROKES:
        surname, given = "".join(chars[:2]), chars[2:]
    else:
        surname, given = chars[0], chars[1:]
    surname_chars = list(surname)
    given_chars = list(given)

    surname_strokes = [_stroke(c) for c in surname_chars]
    given_strokes = [_stroke(c) for c in given_chars] if given_chars else []

    # 天格
    if len(surname_strokes) == 1:
        tian_ge = surname_strokes[0] + 1
    else:
        tian_ge = surname_strokes[0] + surname_strokes[1]

    # 人格
    if surname_strokes and given_strokes:
        ren_ge = surname_strokes[-1] + given_strokes[0]
    else:
        ren_ge = sum(surname_strokes)

    # 地格
    if len(given_strokes) == 1:
        di_ge = given_strokes[0] + 1
    elif len(given_strokes) >= 2:
        di_ge = given_strokes[0] + given_strokes[1]
    else:
        di_ge = 1

    zong_ge = sum(surname_strokes) + sum(given_strokes)
    wai_ge = max(1, zong_ge - ren_ge + 1)  # +1 补外格

    def shuli(n: int) -> _Tuple[int, str, str]:
        m = n % 80 if n % 80 != 0 else 80
        if m == 0:
            m = 80
        jx, comment = SHULI81.get(m, ("中平", ""))
        detail = SHULI81_DETAIL.get(m, (jx, comment))[1]
        return m, jx, detail

    return {
        "surname": surname,
        "given": "".join(given_chars),
        "surname_strokes": surname_strokes,
        "given_strokes": given_strokes,
        "tian_ge": {"num": tian_ge, "shuli81": shuli(tian_ge)[0],
                    "jixiong": shuli(tian_ge)[1], "detail": shuli(tian_ge)[2]},
        "ren_ge": {"num": ren_ge, "shuli81": shuli(ren_ge)[0],
                   "jixiong": shuli(ren_ge)[1], "detail": shuli(ren_ge)[2]},
        "di_ge": {"num": di_ge, "shuli81": shuli(di_ge)[0],
                  "jixiong": shuli(di_ge)[1], "detail": shuli(di_ge)[2]},
        "wai_ge": {"num": wai_ge, "shuli81": shuli(wai_ge)[0],
                   "jixiong": shuli(wai_ge)[1], "detail": shuli(wai_ge)[2]},
        "zong_ge": {"num": zong_ge, "shuli81": shuli(zong_ge)[0],
                    "jixiong": shuli(zong_ge)[1], "detail": shuli(zong_ge)[2]},
    }


# ============================================================
# 五、号码 81 数理（最后 4 位 / 最后 2 位 / 所有位求和）
# ============================================================

def calc_shuli(digits: _List[int]) -> _Dict[str, object]:
    total = sum(digits)
    last2 = int("".join(str(d) for d in digits[-2:])) if len(digits) >= 2 else (
        digits[0] if digits else 0)
    last4 = int("".join(str(d) for d in digits[-4:])) if len(digits) >= 4 else last2
    number_all = int("".join(str(d) for d in digits)) if digits else 0

    def shuli_mod(n: int):
        m = n % 80 if n % 80 != 0 else 80
        if m == 0:
            m = 80
        jx, comment = SHULI81.get(m, ("中平", ""))
        detail = SHULI81_DETAIL.get(m, (jx, comment))[1]
        return {"num": m, "jixiong": jx, "comment": comment, "detail": detail}

    return {
        "total_sum": total,
        "total_sum_shuli": shuli_mod(total),
        "last2": last2,
        "last2_shuli": shuli_mod(last2),
        "last4": last4,
        "last4_shuli": shuli_mod(last4),
        "all_number_shuli": shuli_mod(number_all),
    }


# ============================================================
# 六、五行分布
# ============================================================

def calc_wuxing_dist(digits: _List[int]) -> _Dict[str, object]:
    wx = {"金": 0, "木": 0, "水": 0, "火": 0, "土": 0}
    gua_counts = {}
    for d in digits:
        w, g = NUM_WUXING.get(d, ("土", "中"))
        wx[w] += 1
        gua_counts[g] = gua_counts.get(g, 0) + 1
    total = max(1, len(digits))
    ratios = {k: round(v * 100 / total, 1) for k, v in wx.items()}
    # 取最多两项（强五行）
    sorted_wx = sorted(wx.items(), key=lambda x: -x[1])
    strong = [k for k, v in sorted_wx if v > 0][:2]
    # 最少两项（缺五行）
    weak = [k for k, v in sorted_wx if v == 0]
    return {
        "counts": wx,
        "ratios_pct": ratios,
        "bagua_counts": gua_counts,
        "strong_wuxing": strong,
        "weak_wuxing": weak,
    }


# ============================================================
# 七、数字能量主引擎
# ============================================================

class NumberEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "number"

    @property
    def name(self) -> str:
        return "数字能量"

    @property
    def priority(self) -> str:
        return "P1"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {"name": "number_string", "type": "str", "required": True,
                 "label": "数字",
                 "description": "手机号/车牌号/门牌号等号码（支持多数字）"},
                {"name": "number_type", "type": "enum", "required": True,
                 "options": ["phone", "id_card", "license_plate", "house_number", "other"],
                 "default": "phone",
                 "label": "数字类型",
                 "options_labels": {
                     "phone": "手机号", "id_card": "身份证号",
                     "license_plate": "车牌号", "house_number": "门牌号",
                     "other": "其他"
                 }},
            ]
        }

    # ---------------- cast ----------------
    def cast(self, input_data: EngineInput) -> EngineResult:
        data = input_data.data
        qt = (data.get("question_type") or input_data.question_type or "").strip()

        # 清理号码
        num_str = str(data.get("number_string") or "").replace(" ", "")
        digits = [int(d) for d in num_str if d.isdigit()]
        num_type = data.get("number_type", "phone")

        # 生命灵数
        y = data.get("year")
        m = data.get("month")
        d = data.get("day")
        life_numbers = None
        if y and m and d:
            try:
                life_numbers = calc_life_numbers(int(y), int(m), int(d))
            except Exception:
                life_numbers = None

        # 姓名五格
        name_str = (data.get("name") or "").strip()
        name_strokes = None
        if name_str:
            try:
                name_strokes = calc_name_strokes(name_str)
            except Exception:
                name_strokes = None

        # 数字磁场
        magnetic_fields = calc_magnetic_fields(digits) if digits else []

        # 81数理
        shuli = calc_shuli(digits) if digits else None

        # 五行分布
        wuxing_dist = calc_wuxing_dist(digits) if digits else None

        # 八卦序列
        bagua_seq = [NUM_BAGUA.get(d, "") for d in digits if d != 5] if digits else []

        # 吉磁场 / 凶磁场 统计
        if magnetic_fields:
            ji_count = sum(1 for x in magnetic_fields if x["is_auspicious"] is True)
            xiong_count = sum(1 for x in magnetic_fields if x["is_auspicious"] is False)
            neutral_count = len(magnetic_fields) - ji_count - xiong_count
        else:
            ji_count = xiong_count = neutral_count = 0

        # 尾数
        tail = digits[-1] if digits else None
        tail_wx = NUM_WUXING.get(tail, ("", "")) if tail is not None else ("", "")

        raw = {
            "number_string": num_str,
            "number_type": num_type,
            "digits": digits,
            "bagua_seq": bagua_seq,
            "life_numbers": life_numbers,
            "name_strokes": name_strokes,
            "magnetic_fields": magnetic_fields,
            "shuli": shuli,
            "wuxing_dist": wuxing_dist,
            "ji_count": ji_count,
            "xiong_count": xiong_count,
            "neutral_count": neutral_count,
            "tail": tail,
            "tail_wuxing": tail_wx,
            "question_type": qt,
        }
        return EngineResult(
            engine_id=self.id,
            raw_data=raw,
            chart_data={
                "type": "number_energy",
                "digits": digits,
                "wuxing_dist": wuxing_dist,
                "magnetic_fields": magnetic_fields,
                "digit_freq": (life_numbers or {}).get("digit_freq"),
            },
        )

    # ---------------- analyze ----------------
    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data

        # --- professional ---
        prof: _List[str] = []
        if d["number_string"]:
            type_labels = {"phone": "手机号", "id_card": "身份证号",
                           "license_plate": "车牌号", "house_number": "门牌号",
                           "other": "其他号码"}
            prof.append(f"【号码】{type_labels.get(d['number_type'], d['number_type'])}：{d['number_string']}")
            prof.append(f"  位数: {len(d['digits'])} 位  尾数: {d.get('tail')}({d.get('tail_wuxing',('', ''))[0]}行)")
            prof.append(f"  八卦序列: {' '.join(d['bagua_seq'])}")
            # 数字磁场
            if d["magnetic_fields"]:
                prof.append(f"\n【数字磁场】(吉{d['ji_count']} / 凶{d['xiong_count']} / 中性{d['neutral_count']})")
                for mf in d["magnetic_fields"]:
                    tag = "★" if mf["is_auspicious"] else ("✗" if mf["is_auspicious"] is False else "·")
                    prof.append(f"  {tag} 位置{mf['position']:>2}: {mf['pair']} → {mf['type']}（{mf['detail']}）")
            # 81数理
            if d["shuli"]:
                s = d["shuli"]
                prof.append(f"\n【81数理】")
                prof.append(f"  总位数求和 {s['total_sum']} → 数理 {s['total_sum_shuli']['num']}"
                            f" · {s['total_sum_shuli']['jixiong']}（{s['total_sum_shuli']['detail']}）")
                prof.append(f"  末2位 {s['last2']} → 数理 {s['last2_shuli']['num']}"
                            f" · {s['last2_shuli']['jixiong']}（{s['last2_shuli']['detail']}）")
                prof.append(f"  末4位 {s['last4']} → 数理 {s['last4_shuli']['num']}"
                            f" · {s['last4_shuli']['jixiong']}（{s['last4_shuli']['detail']}）")
                prof.append(f"  整体号码数理 {s['all_number_shuli']['num']}"
                            f" · {s['all_number_shuli']['jixiong']}（{s['all_number_shuli']['detail']}）")
            # 五行分布
            if d["wuxing_dist"]:
                w = d["wuxing_dist"]
                prof.append(f"\n【五行分布】强: {'/'.join(w['strong_wuxing']) or '无'}  "
                            f"缺: {'/'.join(w['weak_wuxing']) or '无'}")
                for wx in ("金", "木", "水", "火", "土"):
                    ratio = w["ratios_pct"].get(wx, 0)
                    bar = "█" * int(ratio // 5) + "░" * (20 - int(ratio // 5))
                    prof.append(f"  {wx} {bar} {w['counts'].get(wx, 0):>2}次 ({ratio}%)")

        # 生命灵数
        if d["life_numbers"]:
            ln = d["life_numbers"]
            prof.append(f"\n【生命灵数】")
            if ln["is_master"]:
                prof.append(f"  主命数 = 卓越数 {ln['master_path']}（{LIFE_MEANING[ln['master_path']][0]}）")
            else:
                prof.append(f"  主命数 {ln['life_path']}（{LIFE_MEANING[ln['life_path']][0]}）")
            prof.append(f"  生日数 {ln['birthday']} · 天赋数 {'+'.join(str(t) for t in ln['talent'])} = {ln['talent_total']}")
            prof.append(f"  年/月/日 数字根: {ln['year']} / {ln['month']} / {ln['day']}")
            # 九宫数字图（数字 1-9 是否出现）
            prof.append("  九宫数字图(出生数字频次):")
            prof.append("    4  9  2      " +
                        "  ".join(f"{ln['digit_freq'][k]}" for k in (4, 9, 2)))
            prof.append("    3  5  7      " +
                        "  ".join(f"{ln['digit_freq'][k]}" for k in (3, 5, 7)))
            prof.append("    8  1  6      " +
                        "  ".join(f"{ln['digit_freq'][k]}" for k in (8, 1, 6)))

        # 姓名五格
        if d["name_strokes"]:
            ns = d["name_strokes"]
            prof.append(f"\n【姓名五格】姓名: {ns['surname']}{ns['given']}")
            prof.append(f"  姓氏笔画: {ns['surname_strokes']}   名字笔画: {ns['given_strokes']}")
            for ge, cn in [("tian_ge", "天格(天运)"), ("ren_ge", "人格(主运)"),
                            ("di_ge", "地格(前运)"), ("wai_ge", "外格(副运)"),
                            ("zong_ge", "总格(后运)")]:
                info = ns[ge]
                prof.append(f"  {cn}: {info['num']}画 → 数理{info['shuli81']}"
                            f" · {info['jixiong']}（{info['detail']}）")

        # 总体评级
        score = self._score_rating(d)
        prof.append(f"\n【综合评分】{score['score']}/100  {score['level']}  {score['comment']}")

        professional = "\n".join(prof)

        # --- popular 通俗解读 ---
        pop: _List[str] = []
        # 总体
        pop.append(f"【总体判断】{score['level']}（{score['score']} 分）：{score['comment']}")
        # 号码吉凶
        if d["number_string"]:
            if d["magnetic_fields"]:
                pop.append(f"\n【号码磁场】吉{d['ji_count']} / 凶{d['xiong_count']} / 中性{d['neutral_count']}")
                top_ji = [x for x in d["magnetic_fields"] if x["is_auspicious"]]
                top_xiong = [x for x in d["magnetic_fields"] if x["is_auspicious"] is False]
                if top_ji:
                    best_parts = [f"{mf['pair']}({mf['type']})" for mf in top_ji[:3]]
                    pop.append(f"  最佳磁场位: {' / '.join(best_parts)}")
                if top_xiong:
                    worst_parts = [f"{mf['pair']}({mf['type']})" for mf in top_xiong[:3]]
                    pop.append(f"  须注意磁场: {' / '.join(worst_parts)}"
                               f"——建议避免相关决策时段启用此号码")
            # 尾数
            if d["tail"] is not None:
                wx, gua = d.get("tail_wuxing") or ("", "")
                pop.append(f"\n【号码尾数】末尾 {d['tail']} → 【{gua}卦·{wx}】")
                pop.append(f"  {WUXING_NATURE.get(wx, '')}")
            # 五行
            if d["wuxing_dist"]:
                w = d["wuxing_dist"]
                if w["weak_wuxing"]:
                    pop.append(f"\n【五行提示】此号码 {'、'.join(w['weak_wuxing'])} 能量偏弱")
                    for item in w["weak_wuxing"]:
                        tips = {"金": "可多用白色金色饰品、西向方位补之",
                                "木": "可多养绿植、穿戴绿色、东向方位补之",
                                "水": "可多喝水、养鱼、北向方位补之",
                                "火": "可多晒太阳、穿戴红色、南向方位补之",
                                "土": "可多亲近大地、穿戴黄色、本地发展"}
                        pop.append(f"    · 补{item}法: {tips.get(item, '')}")
        # 生命灵数通俗
        if d["life_numbers"]:
            ln = d["life_numbers"]
            key = ln["master_path"] if ln["is_master"] else ln["life_path"]
            nm, desc = LIFE_MEANING.get(key, ("", ""))
            pop.append(f"\n【生命灵数】主命数 {key} · {nm}")
            pop.append(f"  {desc}")
            # 高频数（九宫图中 >=2 次的数字）
            freq = ln["digit_freq"]
            hot_nums = [n for n in range(1, 10) if freq.get(n, 0) >= 2]
            if hot_nums:
                pop.append(f"  高频数字(天赋): {hot_nums} → 代表你天然有这些能量")
            cold_nums = [n for n in range(1, 10) if freq.get(n, 0) == 0]
            if cold_nums:
                pop.append(f"  空缺数字(待修行): {cold_nums} → 人生课题")
        # 姓名五格通俗
        if d["name_strokes"]:
            ns = d["name_strokes"]
            pop.append(f"\n【姓名五格】")
            ren_info = ns["ren_ge"]
            zong_info = ns["zong_ge"]
            pop.append(f"  人格(主运·核心性格): {ren_info['num']}画 → {ren_info['jixiong']}（{ren_info['detail']}）")
            pop.append(f"  总格(后运·人生结局): {zong_info['num']}画 → {zong_info['jixiong']}（{zong_info['detail']}）")
        # 问事提示
        if d.get("question_type"):
            pop.append(f"\n【针对性提示 · {d['question_type']}】")
            if "财" in d["question_type"]:
                if d.get("shuli") and "吉" in d["shuli"]["last2_shuli"]["jixiong"]:
                    pop.append("  此号码尾数数理为吉，正财尚可，注意不要频繁转账于月中。")
                else:
                    pop.append("  号码尾数数理偏弱，不宜用此号绑定大额主账户，建议配辅号使用。")
            elif "婚" in d["question_type"] or "姻" in d["question_type"] or "感" in d["question_type"]:
                pop.append("  看数字磁场中『延年』星数，延年旺则婚姻稳定；『天医』则利正缘。")
                if d["magnetic_fields"]:
                    years = [x for x in d["magnetic_fields"] if x["type"] == "延年"]
                    pop.append(f"  本号延年磁场 {len(years)} 组"
                               f"{' → 婚姻有根基' if years else ' → 需经营关系'}")
            elif "事" in d["question_type"] or "业" in d["question_type"]:
                pop.append("  事业看『生气+延年』星，主贵人助力与事业成就。")
                if d["magnetic_fields"]:
                    sheng_ji = sum(1 for x in d["magnetic_fields"] if x["type"] == "生气")
                    yan_nian = sum(1 for x in d["magnetic_fields"] if x["type"] == "延年")
                    pop.append(f"  本号生气{sheng_ji}组 · 延年{yan_nian}组，贵人运{'佳' if sheng_ji else '一般'}")

        popular = "\n".join(pop)

        # --- educational 教学解析 ---
        edu: _List[str] = []
        edu.append(
            "【数字能量基础】数字能量学源于：\n"
            "  ① 毕达哥拉斯数秘术（生命灵数 1-9 + 卓越数 11/22/33）\n"
            "  ② 八星数字磁场（四吉星：生气/延年/天医/伏位；四凶星：绝命/五鬼/六煞/祸害）\n"
            "  ③ 中国 81 数理 + 河洛五行生克（1水2土3木4木5土6金7金8土9火0水）"
        )
        edu.append(
            "【生命灵数起法 · 教学】\n"
            "  主命数 = 出生 年+月+日 的每位相加再相加，直到得到一位数（1-9），\n"
            "  若过程中遇到 11/22/33，则不再简化，称为卓越数，灵性与张力都更强烈。\n"
            "  例：1949-10-01 → 1+9+4+9 + 1+0 + 0+1 = 23+1+1 = 25 → 2+5 = 7 → 主命数 7（分析神秘）。"
        )
        edu.append(
            "【八星磁场口诀 · 教学】\n"
            "  ● 四吉星：\n"
            "    生气(14/67/93/82)·贵人 延年(19/78/34/26)·正缘 天医(13/72/49/68)·财富 伏位(重数)·稳定\n"
            "  ● 四凶星：\n"
            "    绝命(12/69/48/37)·破财 五鬼(18/79/36/24)·变动 六煞(16/47/38/29)·桃花 祸害(17/89/46/23)·口舌\n"
            "  号码中遇到 0 → 『遇零带空』，吉凶能量都被削弱或暗藏损耗。"
        )
        edu.append(
            "【81数理 · 教学】\n"
            "  以号码数值 % 80（0=80）取数理 1-81，八十一为万物归元之大吉。\n"
            "  核心大吉数：1/3/5/6/7/8/11/13/15/16/21/23/24/25/29/31/32/33/37/41/45/47/48/52/57/61/63/65/67/68/81。\n"
            "  手机号通常看最后 2 位、最后 4 位和全号总数理。"
        )
        edu.append(
            "【姓名五格 · 教学】\n"
            "  天格=祖上荫德，人格=主运(自己)，地格=前运(青年)，外格=社交，总格=后运(中晚年)。\n"
            "  单字姓天格=姓+1，单字名地格=名+1；其余为最邻近两字相加。"
        )
        edu.append(
            "【五行与数字 · 教学】\n"
            "  洛书九宫：戴九履一，左三右七，二四为肩，六八为足，五居中央。\n"
            "  → 9离火·1坎水·3震木·7兑金·2坤土·4巽木·6乾金·8艮土·5中宫土"
        )
        educational = "\n".join(edu)

        # --- details ---
        details = {
            "number_string": d["number_string"],
            "number_type": d["number_type"],
            "digits": d["digits"],
            "bagua_seq": d["bagua_seq"],
            "life_numbers": d["life_numbers"],
            "name_strokes": d["name_strokes"],
            "magnetic_fields": d["magnetic_fields"],
            "shuli": d["shuli"],
            "wuxing_dist": d["wuxing_dist"],
            "ji_count": d["ji_count"],
            "xiong_count": d["xiong_count"],
            "neutral_count": d["neutral_count"],
            "tail": d["tail"],
            "tail_wuxing": d["tail_wuxing"],
            "question_type": d["question_type"],
            "score": score,
        }

        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

    def _score_rating(self, d: dict) -> dict:
        score = 60
        # 磁场 40 分
        total = d["ji_count"] + d["xiong_count"] + d["neutral_count"] or 1
        score += int((d["ji_count"] - d["xiong_count"]) / total * 30)
        # 81数理 30 分
        if d.get("shuli"):
            pts = {"大吉": 10, "吉": 7, "半吉": 3, "中平": 0, "凶": -8}
            for key in ("last2_shuli", "last4_shuli", "total_sum_shuli"):
                score += pts.get(d["shuli"][key]["jixiong"], 0)
        # 五行平衡 10 分
        if d.get("wuxing_dist"):
            score -= len(d["wuxing_dist"]["weak_wuxing"]) * 2
            # 只有一种强五行太偏
            if len(d["wuxing_dist"]["strong_wuxing"]) == 1:
                score -= 1
        # 姓名五格 20 分
        if d.get("name_strokes"):
            pts = {"大吉": 5, "吉": 3, "半吉": 1, "中平": 0, "凶": -4}
            for ge in ("ren_ge", "zong_ge", "tian_ge", "di_ge"):
                score += pts.get(d["name_strokes"][ge]["jixiong"], 0)
        # 尾数五行补充
        score = max(0, min(score, 100))
        if score >= 90:
            level = "上上大吉"
            comment = "数字能量极佳，磁场纯净，贵人多助，诸事顺意。"
        elif score >= 75:
            level = "上吉"
            comment = "数字能量上佳，整体磁场吉利，可放心长期使用。"
        elif score >= 60:
            level = "中吉"
            comment = "数字能量中等偏吉，吉中带煞，用事小心趋吉避凶即可。"
        elif score >= 40:
            level = "中平"
            comment = "数字能量中性，吉凶参半，重大决策建议搭配本命卦或八字参考。"
        else:
            level = "偏凶"
            comment = "数字能量偏弱，煞气偏重，建议更换号码或佩戴相应五行饰品化解。"
        return {"score": score, "level": level, "comment": comment}

    # ---------------- interpret ----------------
    def interpret(self, analysis: Analysis,
                  permission_level: str = "free",
                  question_type: str = "") -> Report:
        d = analysis.details or {}
        parts = [analysis.professional or ""]
        if permission_level in ("paid", "master", "admin", "super_admin"):
            if analysis.popular:
                parts.append("\n\n【通俗解读】\n" + analysis.popular)
        if permission_level in ("master", "admin", "super_admin"):
            if analysis.educational:
                parts.append("\n\n【教学解析】\n" + analysis.educational)
        content = "\n".join(parts).strip()

        sections: _List[dict] = []
        # 1. 总体评分
        score = d.get("score") or {}
        sections.append({
            "title": "综合评分",
            "content": f"{score.get('score', '—')}/100  {score.get('level', '')}\n{score.get('comment', '')}",
        })
        # 2. 号码磁场
        if d.get("number_string"):
            sections.append({
                "title": "号码信息",
                "content": f"号码: {d['number_string']} ({len(d.get('digits', []))}位)\n"
                           f"吉/凶/中性 磁场: {d.get('ji_count')}/{d.get('xiong_count')}/{d.get('neutral_count')}\n"
                           f"尾数: {d.get('tail')} · 五行: {(d.get('tail_wuxing') or ('', ''))[0]}"
            })
            if d.get("magnetic_fields"):
                mfs = []
                for mf in d["magnetic_fields"]:
                    tag = "★吉" if mf["is_auspicious"] else (
                        "✗凶" if mf["is_auspicious"] is False else "·中性")
                    mfs.append(f"{tag} {mf['pair']:>3} @位{mf['position']:>2} → {mf['type']}")
                sections.append({"title": "八星磁场详解", "content": "\n".join(mfs)})
            if d.get("shuli"):
                s = d["shuli"]
                lines = [
                    f"和值 {s['total_sum']} → 数理{s['total_sum_shuli']['num']} · {s['total_sum_shuli']['jixiong']}",
                    f"末2位 {s['last2']} → 数理{s['last2_shuli']['num']} · {s['last2_shuli']['jixiong']}",
                    f"末4位 {s['last4']} → 数理{s['last4_shuli']['num']} · {s['last4_shuli']['jixiong']}",
                    f"整体号码 → 数理{s['all_number_shuli']['num']} · {s['all_number_shuli']['jixiong']}",
                ]
                sections.append({"title": "81数理", "content": "\n".join(lines)})
            if d.get("wuxing_dist"):
                w = d["wuxing_dist"]
                lines = [f"强五行: {'/'.join(w['strong_wuxing']) or '无'}   "
                         f"缺五行: {'/'.join(w['weak_wuxing']) or '无'}"]
                for wx in "金木水火土":
                    lines.append(f"  {wx}: {w['counts'].get(wx, 0)} 次 ({w['ratios_pct'].get(wx, 0)}%)")
                sections.append({"title": "号码五行分布", "content": "\n".join(lines)})

        # 3. 生命灵数
        if d.get("life_numbers"):
            ln = d["life_numbers"]
            key = ln["master_path"] if ln["is_master"] else ln["life_path"]
            nm, desc = LIFE_MEANING.get(key, ("", ""))
            lines = []
            lines.append(f"主命数: {key}" + ("（卓越数）" if ln["is_master"] else ""))
            lines.append(f"关键词: {nm}")
            lines.append(f"诠释: {desc}")
            lines.append(f"生日数: {ln['birthday']}   天赋数: {'+'.join(str(x) for x in ln['talent'])} = {ln['talent_total']}")
            freq = ln["digit_freq"]
            lines.append("\n九宫数字图（频次）:")
            lines.append(f"  ┌────┬────┬────┐")
            lines.append(f"  │ 4 ({freq[4]})│ 9 ({freq[9]})│ 2 ({freq[2]})│")
            lines.append(f"  ├────┼────┼────┤")
            lines.append(f"  │ 3 ({freq[3]})│ 5 ({freq[5]})│ 7 ({freq[7]})│")
            lines.append(f"  ├────┼────┼────┤")
            lines.append(f"  │ 8 ({freq[8]})│ 1 ({freq[1]})│ 6 ({freq[6]})│")
            lines.append(f"  └────┴────┴────┘")
            sections.append({"title": "生命灵数", "content": "\n".join(lines)})

        # 4. 姓名五格
        if d.get("name_strokes"):
            ns = d["name_strokes"]
            lines = [f"姓名: {ns['surname']}{ns['given']}   姓笔画{ns['surname_strokes']} · 名笔画{ns['given_strokes']}"]
            for ge, cn in [("tian_ge", "天格(天运·祖上)"), ("ren_ge", "人格(主运·自己)"),
                            ("di_ge", "地格(前运·青年)"), ("wai_ge", "外格(副运·社交)"),
                            ("zong_ge", "总格(后运·中晚年)")]:
                info = ns[ge]
                lines.append(f"  {cn}: {info['num']}画 → 数理{info['shuli81']} · "
                             f"{info['jixiong']}  （{info['detail']}）")
            sections.append({"title": "姓名五格数理", "content": "\n".join(lines)})

        # 5. 权限说明
        if permission_level == "free":
            sections.append({
                "title": "权限说明",
                "content": "（免费层：号码完整磁场+数理+评分。升级付费可获「通俗解读+磁场提醒+五行补法+问事定向提示+生命灵数性格/天赋/课题」；升级大师可获「完整教学解析（生命灵数/八星口诀/81数理/姓名五格/洛书五行）」。）"
            })
        elif permission_level == "paid":
            sections.append({
                "title": "权限说明",
                "content": "（付费层：已开启通俗解读。升级大师可获完整教学解析。）"
            })

        # title
        title_parts = ["数字能量分析"]
        if d.get("number_string"):
            title_parts.append(f"号码{d.get('number_string')[-4:] if len(d.get('number_string',''))>=4 else d.get('number_string','')}")
        if d.get("life_numbers"):
            ln = d["life_numbers"]
            key = ln["master_path"] if ln["is_master"] else ln["life_path"]
            title_parts.append(f"主命{key}")
        if score.get("score"):
            title_parts.append(f"{score.get('score')}分·{score.get('level')}")
        title = " · ".join(title_parts)

        return Report(
            engine_id=self.id,
            title=title,
            content=content,
            sections=sections,
            permission_level=permission_level,
        )

    def render_chart(self, result: EngineResult) -> dict:
        d = result.raw_data
        return {
            "type": "number_energy",
            "digits": d.get("digits"),
            "magnetic_fields": d.get("magnetic_fields"),
            "wuxing_dist": d.get("wuxing_dist"),
            "digit_freq": (d.get("life_numbers") or {}).get("digit_freq"),
        }
