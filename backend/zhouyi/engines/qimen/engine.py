"""
S4 奇门遁甲引擎
定局排盘 + 九星八门八神 + 吉格凶格 + 三端解读

输入: 时间(年月日时) + 方位(可选) + 问事类型
排盘: 定节气/元/局数 → 地盘三奇六仪 → 天盘九星 → 八门 → 八神 → 直符直使
分析: 吉格凶格判定 + 用神取用 + 三端断盘
"""

from datetime import datetime
from typing import List as _List, Dict as _Dict, Tuple as _Tuple, Optional

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)
from zhouyi.foundation.calendar_engine.ganzhi import (
    get_day_ganzhi, get_hour_ganzhi, TIAN_GAN, DI_ZHI,
)
from zhouyi.foundation.calendar_engine.solar_terms import (
    SolarTermCalculator, get_current_term, SOLAR_TERMS,
)


# ============================================================
# 一、九宫八卦常量
# ============================================================

# 洛书九宫数 → 后天八卦宫位
# 坎1 艮8 震3 巽4 离9 坤2 兑7 乾6 中5
GONG_NAME = {
    1: "坎", 2: "坤", 3: "震", 4: "巽",
    5: "中", 6: "乾", 7: "兑", 8: "艮", 9: "离",
}

# 后天八卦方位
GONG_FANGWEI = {
    1: "正北", 2: "西南", 3: "正东", 4: "东南",
    5: "中宫", 6: "西北", 7: "正西", 8: "东北", 9: "正南",
}

# 八卦五行
BAGUA_WUXING = {
    1: "水", 2: "土", 3: "木", 4: "木",
    5: "土", 6: "金", 7: "金", 8: "土", 9: "火",
}

# 九宫排布顺序（洛书飞星顺序：1→2→3→4→5→6→7→8→9）
# 奇门排盘按洛书九宫顺序飞布
LUOSHU_ORDER = [1, 2, 3, 4, 5, 6, 7, 8, 9]

# 阳遁顺飞顺序（1→2→3→...→9→1）
# 阴遁逆飞顺序（1→9→8→...→2→1）
# 但奇门遁甲的排盘是按九宫数顺序，不是飞星


# ============================================================
# 二、三奇六仪
# ============================================================

# 三奇六仪顺序: 戊己庚辛壬癸丁丙乙
# 阳遁: 戊从局数宫起，顺布九宫
# 阴遁: 戊从局数宫起，逆布九宫
SANQI_LIUYI = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]

# 六仪: 戊己庚辛壬癸 (六甲旬首)
# 三奇: 丁丙乙 (日月星)
LIUYI = ["戊", "己", "庚", "辛", "壬", "癸"]
SANQI = ["丁", "丙", "乙"]

# 六甲旬首 → 旬中干支
LIU_JIA = ["甲子", "甲戌", "甲申", "甲午", "甲辰", "甲寅"]

# 六甲对应的六仪（遁甲之所藏）
LIU_JIA_LIUYI = {
    "甲子": "戊", "甲戌": "己", "甲申": "庚",
    "甲午": "辛", "甲辰": "壬", "甲寅": "癸",
}

# 六甲旬空亡
LIU_JIA_KONGWANG = {
    "甲子": ("戌", "亥"), "甲戌": ("申", "酉"),
    "甲申": ("午", "未"), "甲午": ("辰", "巳"),
    "甲辰": ("寅", "卯"), "甲寅": ("子", "丑"),
}


# ============================================================
# 三、九星
# ============================================================

# 九星名（按九宫固定配位）
# 坎1天蓬 艮8天任 震3天冲 巽4天辅 离9天英 坤2天芮 兑7天柱 乾6天心 中5天禽
JIUXING_GONG = {
    1: "天蓬", 2: "天芮", 3: "天冲", 4: "天辅",
    5: "天禽", 6: "天心", 7: "天柱", 8: "天任", 9: "天英",
}

# 九星吉凶
JIUXING_JIXIONG = {
    "天蓬": "凶", "天芮": "凶", "天冲": "凶",
    "天辅": "大吉", "天禽": "大吉", "天心": "大吉",
    "天柱": "凶", "天任": "吉", "天英": "小凶",
}

# 九星五行
JIUXING_WUXING = {
    "天蓬": "水", "天芮": "土", "天冲": "木",
    "天辅": "木", "天禽": "土", "天心": "金",
    "天柱": "金", "天任": "土", "天英": "火",
}

# 九星类象
JIUXING_LEIXIANG = {
    "天蓬": "盗贼、水灾、暗中之事",
    "天芮": "病星、暗昧、阴私、学生",
    "天冲": "冲动、武威、突然、震动",
    "天辅": "文教、文书、大吉、贤良",
    "天禽": "主星、中正、大吉、百事皆宜",
    "天心": "医药、卜筮、大吉、能动",
    "天柱": "破败、争斗、惊恐、凶险",
    "天任": "富足、吉庆、稳定、贵人",
    "天英": "火光、血光、暴躁、文明",
}


# ============================================================
# 四、八门
# ============================================================

# 八门名（按九宫固定配位，中5无门寄2宫）
# 坎1休门 艮8生门 震3伤门 巽4杜门 离9景门 坤2死门 兑7惊门 乾6开门
BAMEN_GONG = {
    1: "休门", 2: "死门", 3: "伤门", 4: "杜门",
    6: "开门", 7: "惊门", 8: "生门", 9: "景门",
    # 中5无门，天禽星随天芮星，门寄2宫
}

# 八门吉凶
BAMEN_JIXIONG = {
    "休门": "吉", "生门": "大吉", "伤门": "凶",
    "杜门": "小凶", "景门": "小吉", "死门": "大凶",
    "惊门": "凶", "开门": "吉",
}

# 八门类象
BAMEN_LEIXIANG = {
    "休门": "休息、安宁、聚会、求财、婚姻",
    "生门": "生长、财运、生意、建造、嫁娶",
    "伤门": "伤害、斗殴、追捕、丧事、刑伤",
    "杜门": "闭塞、隐藏、躲避、技术、保密",
    "景门": "文书、考试、策谋、信息、宴饮",
    "死门": "死亡、丧吊、刑戮、审判、坟墓",
    "惊门": "惊恐、官司、口舌、惊险、疑虑",
    "开门": "开放、通途、远行、开业、仕途",
}

# 八门五行
BAMEN_WUXING = {
    "休门": "水", "生门": "土", "伤门": "木", "杜门": "木",
    "景门": "火", "死门": "土", "惊门": "金", "开门": "金",
}


# ============================================================
# 五、八神
# ============================================================

# 八神名（固定顺序）
# 直符、腾蛇、太阴、六合、白虎（阴遁为勾陈）、玄武（阴遁为朱雀）、九地、九天
BASHEN_ORDER_YANG = ["直符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"]
BASHEN_ORDER_YIN = ["直符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"]
# 注：有些流派阴遁白虎→勾陈、玄武→朱雀，这里采用通用版本

# 八神吉凶
BASHEN_JIXIONG = {
    "直符": "大吉", "腾蛇": "凶", "太阴": "吉",
    "六合": "吉", "白虎": "凶", "玄武": "凶",
    "九地": "吉", "九天": "吉",
}

# 八神类象
BASHEN_LEIXIANG = {
    "直符": "贵人、领导、首长、百神之尊",
    "腾蛇": "虚惊、怪异、缠绕、梦魇、妖邪",
    "太阴": "荫蔽、暗藏、贤惠、贵人、阴私",
    "六合": "婚姻、媒妁、交易、聚会、调和",
    "白虎": "刑伤、血光、凶猛、武威、丧服",
    "玄武": "盗贼、暗昧、口舌、欺骗、桃花",
    "九地": "坚牢、隐蔽、防守、低下、安静",
    "九天": "威武、张扬、远行、高处、刚强",
}

# 八神五行
BASHEN_WUXING = {
    "直符": "土", "腾蛇": "火", "太阴": "金",
    "六合": "木", "白虎": "金", "玄武": "水",
    "九地": "土", "九天": "金",
}


# ============================================================
# 六、节气定局表
# ============================================================

# 节气 → 三元局数
# 阳遁（冬至→芒种）: 冬至/惊蛰174 小寒/立春285 大寒/春分396
#                      立夏/清明417 雨水/小满528 谷雨/夏至639
# 阴遁（夏至→大雪）: 夏至/白露936 小暑/立秋825 大暑/秋分714
#                      立冬/寒露693 处暑/霜降582 寒露/大雪471
# 实际每节气分上中下三元，各5天
# 上元=该节气前5天，中元=中5天，下元=后5天

# 标准定局表（节气→上/中/下三元局数）
# 阳遁
YANGDUN_JU = {
    "冬至": (1, 7, 4), "小寒": (2, 8, 5), "大寒": (3, 9, 6),
    "立春": (8, 5, 2), "雨水": (9, 6, 3), "惊蛰": (1, 7, 4),
    "春分": (3, 9, 6), "清明": (4, 1, 7), "谷雨": (5, 2, 8),
    "立夏": (4, 1, 7), "小满": (5, 2, 8), "芒种": (6, 3, 9),
}

# 阴遁
YINDUN_JU = {
    "夏至": (9, 3, 6), "小暑": (8, 2, 5), "大暑": (7, 1, 4),
    "立秋": (5, 2, 8), "处暑": (1, 5, 8), "白露": (9, 3, 6),
    "秋分": (7, 1, 4), "寒露": (6, 9, 3), "霜降": (5, 8, 2),
    "立冬": (6, 9, 3), "小雪": (5, 8, 2), "大雪": (4, 7, 1),
}


def _determine_yuan(dt: datetime, term_name: str, calc: SolarTermCalculator) -> int:
    """
    判断该时刻在当前节气中的三元 (0=上元, 1=中元, 2=下元)
    每节气约15天，分为上中下三元各5天
    """
    # 获取当前节气时刻
    cur_term = calc.get_term(dt.year, term_name)
    # 获取下一节气
    term_idx = SOLAR_TERMS.index(term_name) if term_name in SOLAR_TERMS else 0
    next_term_name = SOLAR_TERMS[(term_idx + 1) % 24]
    if (term_idx + 1) < 24:
        next_term = calc.get_term(dt.year, next_term_name)
    else:
        next_term = calc.get_term(dt.year + 1, SOLAR_TERMS[0])

    # 计算距当前节气已过天数
    delta = (dt - cur_term.datetime).total_seconds() / 86400.0
    # 每元5天
    if delta < 5:
        return 0  # 上元
    elif delta < 10:
        return 1  # 中元
    else:
        return 2  # 下元


def _is_yang_dun(term_name: str) -> bool:
    """
    阳遁: 冬至后到夏至前 (冬至、小寒、大寒、立春、雨水、惊蛰、春分、清明、谷雨、立夏、小满、芒种)
    阴遁: 夏至后到冬至前 (夏至、小暑、大暑、立秋、处暑、白露、秋分、寒露、霜降、立冬、小雪、大雪)
    """
    yang_terms = {
        "冬至", "小寒", "大寒", "立春", "雨水", "惊蛰",
        "春分", "清明", "谷雨", "立夏", "小满", "芒种",
    }
    return term_name in yang_terms


def _calc_ju(term_name: str, yuan: int, yang_dun: bool) -> int:
    """定局数"""
    if yang_dun:
        if term_name in YANGDUN_JU:
            return YANGDUN_JU[term_name][yuan]
    else:
        if term_name in YINDUN_JU:
            return YINDUN_JU[term_name][yuan]
    return 5  # fallback


# ============================================================
# 七、排盘核心
# ============================================================

def _arrange_dipan(ju: int, yang_dun: bool) -> _Dict[int, str]:
    """
    排地盘三奇六仪
    戊己庚辛壬癸丁丙乙 按九宫数飞布
    阳遁: 戊从局数宫起，顺飞九宫（1→2→3→4→5→6→7→8→9）
    阴遁: 戊从局数宫起，逆飞九宫（1→9→8→7→6→5→4→3→2）
    中5宫有"中"或寄二宫
    """
    dipan: _Dict[int, str] = {}
    if yang_dun:
        for i in range(9):
            gong = ((ju - 1 + i) % 9) + 1
            dipan[gong] = SANQI_LIUYI[i]
    else:
        for i in range(9):
            gong = ((ju - 1 - i) % 9) + 1
            dipan[gong] = SANQI_LIUYI[i]
    return dipan


def _arrange_tianpan(ju: int, yang_dun: bool, hour_gz: str, dipan: _Dict[int, str]) -> _Dict[int, str]:
    """
    排天盘三奇六仪
    1. 找时辰旬首 → 找旬首所遁之干（直符干）
    2. 直符干在地盘的宫位 → 天盘直符加临该宫
    3. 其余按地盘顺序排列（天盘 = 地盘以直符宫为起点旋转）

    简化法：天盘以直符所在宫为起点，将其余八干按九宫顺序排列
    """
    # 找时辰旬首
    xunshou = _get_xunshou(hour_gz)
    # 旬首所遁之干
    zhifu_gan = LIU_JIA_LIUYI.get(xunshou, "戊")
    # 直符干在地盘哪一宫
    zhifu_gong = None
    for gong, gan in dipan.items():
        if gan == zhifu_gan:
            zhifu_gong = gong
            break
    if zhifu_gong is None:
        zhifu_gong = ju

    # 天盘排列：以直符宫为起点，其余干按地盘顺序旋转
    tianpan: _Dict[int, str] = {}
    for i in range(9):
        if yang_dun:
            gong = ((zhifu_gong - 1 + i) % 9) + 1
        else:
            gong = ((zhifu_gong - 1 - i) % 9) + 1
        tianpan[gong] = dipan[gong]
    return tianpan


def _arrange_jiuxing(zhifu_gong: int, yang_dun: bool) -> _Dict[int, str]:
    """
    排九星
    九星随天盘直符运转
    直符星 = 直符宫的本位星
    其余星按九宫顺序排列
    """
    # 直符星 = 直符宫的本位星
    zhifu_star = JIUXING_GONG.get(zhifu_gong, "天禽")
    # 九星排列：直符星在直符宫，其余按宫位顺序
    jiuxing: _Dict[int, str] = {}
    # 原始九星按宫顺序排列
    all_stars = [JIUXING_GONG[g] for g in [1, 2, 3, 4, 5, 6, 7, 8, 9]]
    # 直符星所在原始位置
    zhifu_star_idx = all_stars.index(zhifu_star)

    for i in range(9):
        if yang_dun:
            gong = ((zhifu_gong - 1 + i) % 9) + 1
            star_idx = (zhifu_star_idx + i) % 9
        else:
            gong = ((zhifu_gong - 1 - i) % 9) + 1
            star_idx = (zhifu_star_idx - i) % 9
        jiuxing[gong] = all_stars[star_idx]
    return jiuxing


def _arrange_bamen(zhishi_gong: int, yang_dun: bool, hour_gz: str, dipan: _Dict[int, str]) -> _Dict[int, str]:
    """
    排八门
    1. 找直使：时辰旬首所遁之干在地盘宫位的本位门
    2. 直使门随时间运转
    直使 = 旬首遁干所落地盘宫位的本位八门
    """
    # 找旬首
    xunshou = _get_xunshou(hour_gz)
    zhifu_gan = LIU_JIA_LIUYI.get(xunshou, "戊")
    # 旬首干在地盘宫
    xunshou_gong = None
    for gong, gan in dipan.items():
        if gan == zhifu_gan:
            xunshou_gong = gong
            break
    if xunshou_gong is None:
        xunshou_gong = 1

    # 直使门 = 旬首宫本位门（中5无门，寄2宫坤=死门）
    if xunshou_gong == 5:
        zhishi = "死门"
    else:
        zhishi = BAMEN_GONG.get(xunshou_gong, "休门")

    # 八门随直使运转
    # 直使门加临于时辰所对应的宫位
    # 简化：直使门从本位起，按阴阳遁顺逆飞布
    # 取八门（不含中5）
    all_men = ["休门", "生门", "伤门", "杜门", "景门", "死门", "惊门", "开门"]
    # 八门本位宫
    men_gong = {"休门": 1, "生门": 8, "伤门": 3, "杜门": 4,
                "景门": 9, "死门": 2, "惊门": 7, "开门": 6}

    # 直使门的本位宫
    zhishi_orig_gong = men_gong.get(zhishi, 1)

    # 八门排布：直使门加临直使宫
    # 按八门本位顺序，从直使门本位开始
    bameng: _Dict[int, str] = {}
    men_order = ["休门", "死门", "伤门", "杜门", "景门", "惊门", "生门", "开门"]
    # 按洛书宫位顺序: 1→2→3→4→(5)→6→7→8→9
    # 但八门只有8个，中5跳过
    gong_sequence = [1, 2, 3, 4, 6, 7, 8, 9]  # 跳过中5
    zhishi_idx = men_order.index(zhishi) if zhishi in men_order else 0
    zhishi_gong_idx = gong_sequence.index(zhishi_gong) if zhishi_gong in gong_sequence else 0

    for i in range(8):
        if yang_dun:
            gong_idx = (zhishi_gong_idx + i) % 8
            men_idx = (zhishi_idx + i) % 8
        else:
            gong_idx = (zhishi_gong_idx - i) % 8
            men_idx = (zhishi_idx - i) % 8
        bameng[gong_sequence[gong_idx]] = men_order[men_idx]
    # 中5寄2宫
    if 5 not in bameng:
        bameng[5] = bameng.get(2, "死门")
    return bameng


def _arrange_bashen(zhifu_gong: int, yang_dun: bool) -> _Dict[int, str]:
    """
    排八神
    直符加于直符宫，其余按八神顺序排列
    阳遁顺排，阴遁逆排
    """
    bashen: _Dict[int, str] = {}
    gong_sequence = [1, 2, 3, 4, 6, 7, 8, 9]  # 跳过中5
    zhifu_gong_idx = gong_sequence.index(zhifu_gong) if zhifu_gong in gong_sequence else 0

    for i in range(8):
        if yang_dun:
            gong_idx = (zhifu_gong_idx + i) % 8
        else:
            gong_idx = (zhifu_gong_idx - i) % 8
        bashen[gong_sequence[gong_idx]] = BASHEN_ORDER_YANG[i]
    # 中5寄2宫
    if 5 not in bashen:
        bashen[5] = bashen.get(2, "直符")
    return bashen


def _get_xunshou(gz: str) -> str:
    """干支 → 旬首（甲子/甲戌/甲申/甲午/甲辰/甲寅）"""
    gan = gz[0]
    zhi = gz[1]
    gan_idx = TIAN_GAN.index(gan)
    zhi_idx = DI_ZHI.index(zhi)
    offset = (zhi_idx - gan_idx) % 12
    xunshou_idx = offset // 2
    return LIU_JIA[xunshou_idx]


# ============================================================
# 八、吉格凶格判定
# ============================================================

def _check_patterns(
    dipan: _Dict[int, str], tianpan: _Dict[int, str],
    zhifu_gong: int, zhishi_gong: int,
    kongwang: _Tuple[str, str],
) -> _List[_Dict[str, str]]:
    """
    判定奇门吉格凶格
    主要格局:
    吉格: 直符、青龙返首、飞鸟跌穴、三诈、三胜
    凶格: 击刑、入墓、门迫、格悖、空亡
    """
    patterns: _List[_Dict[str, str]] = []

    # ---- 吉格 ----

    # 1. 青龙返首: 直符加临地盘戊 (天盘戊加地盘戊)
    if tianpan.get(zhifu_gong) == "戊" and dipan.get(zhifu_gong) == "戊":
        patterns.append({"name": "青龙返首", "type": "大吉", "desc": "直符加戊，凡事大吉，谋事皆成"})

    # 2. 飞鸟跌穴: 天盘乙加地盘辛
    for gong in range(1, 10):
        if gong == 5:
            continue
        if tianpan.get(gong) == "乙" and dipan.get(gong) == "辛":
            patterns.append({"name": "飞鸟跌穴", "type": "大吉", "desc": "乙加辛，百事皆吉，利营建婚嫁"})
            break

    # 3. 三诈格: 直符/太阴/六合 + 休生开三门
    # 简化判定

    # 4. 三奇得使: 丁/丙/乙得令
    for gong in range(1, 10):
        if gong == 5:
            continue
        tp = tianpan.get(gong, "")
        if tp in ("丁", "丙", "乙"):
            dp = dipan.get(gong, "")
            if tp == dp:
                patterns.append({"name": f"三奇升殿({tp})", "type": "吉", "desc": f"{tp}奇升殿，百事皆宜"})
                break

    # 5. 玉女守门: 直使加丁
    # 简化

    # ---- 凶格 ----

    # 6. 击刑: 直符加临地盘刑干
    xing_map = {"戊": "己", "己": "戊", "庚": "庚", "辛": "辛", "壬": "壬", "癸": "癸"}
    # 简化: 跳过复杂刑判断

    # 7. 入墓: 三奇六仪入墓
    mu_map = {"入墓": {"乙": "坤2", "丙": "乾6", "丁": "艮8"}}
    for gong in range(1, 10):
        tp = tianpan.get(gong, "")
        if tp == "乙" and gong == 2:
            patterns.append({"name": "乙奇入墓", "type": "凶", "desc": "乙奇入坤宫墓库，谋事难成"})
        if tp == "丙" and gong == 6:
            patterns.append({"name": "丙奇入墓", "type": "凶", "desc": "丙奇入乾宫墓库，百事不利"})
        if tp == "丁" and gong == 8:
            patterns.append({"name": "丁奇入墓", "type": "凶", "desc": "丁奇入艮宫墓库，凡事蹇滞"})

    # 8. 门迫: 门克宫
    for gong in range(1, 10):
        if gong == 5:
            continue
        # 简化判定

    # 9. 格悖: 庚加庚
    for gong in range(1, 10):
        if tianpan.get(gong) == "庚" and dipan.get(gong) == "庚":
            patterns.append({"name": "战格(庚加庚)", "type": "凶", "desc": "庚加庚为战格，主争斗、官灾"})
            break

    # 10. 荧入白(丙加庚)、白入荧(庚加丙)
    for gong in range(1, 10):
        if tianpan.get(gong) == "丙" and dipan.get(gong) == "庚":
            patterns.append({"name": "荧入白(丙加庚)", "type": "凶", "desc": "丙加庚为荧入白，主贼来、灾祸"})
        if tianpan.get(gong) == "庚" and dipan.get(gong) == "丙":
            patterns.append({"name": "白入荧(庚加丙)", "type": "凶", "desc": "庚加丙为白入荧，主贼去、亦不吉"})

    # 11. 空亡: 直符/直使落空亡宫
    kw1_zhi = kongwang[0]
    kw2_zhi = kongwang[1]
    # 简化: 不做详细空亡宫换算

    return patterns


# ============================================================
# 九、方位→宫位
# ============================================================
FANGWEI_TO_GONG = {
    "正北": 1, "北": 1,
    "西南": 2, "南西": 2,
    "正东": 3, "东": 3,
    "东南": 4, "南东": 4,
    "中": 5, "中宫": 5,
    "西北": 6, "北西": 6,
    "正西": 7, "西": 7,
    "东北": 8, "北东": 8,
    "正南": 9, "南": 9,
}


# ============================================================
# 主引擎类
# ============================================================
class QimenEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "qimen"

    @property
    def name(self) -> str:
        return "奇门遁甲"

    @property
    def priority(self) -> str:
        return "P1"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {"name": "name", "type": "str", "required": False, "label": "姓名",
                 "description": "姓名(选填，用于个性化解读)"},
                {"name": "gender", "type": "enum", "required": True,
                 "options": ["male", "female"], "default": "male",
                 "label": "性别",
                 "options_labels": {"male": "男", "female": "女"},
                 "description": "性别"},
                {"name": "calendar_type", "type": "enum", "required": False,
                 "options": ["solar", "lunar"], "default": "solar",
                 "label": "历法类型",
                 "options_labels": {"solar": "公历", "lunar": "农历"},
                 "description": "历法类型(默认公历，农历将自动转为公历起局)"},
                {"name": "year", "type": "int", "required": True, "label": "年", "description": "年"},
                {"name": "month", "type": "int", "required": True, "label": "月", "description": "月"},
                {"name": "day", "type": "int", "required": True, "label": "日", "description": "日"},
                {"name": "hour", "type": "int", "required": True, "label": "时(0-23)", "description": "时(24小时制)"},
                {"name": "question_type", "type": "str", "required": False, "label": "问事类型", "description": "问事类型"},
            ]
        }

    # ---------------- cast ----------------
    def cast(self, input_data: EngineInput) -> EngineResult:
        data = input_data.data
        cal_type = data.get("calendar_type", "solar")
        ly = int(data.get("year", 2026))
        lm = int(data.get("month", 1))
        ld = int(data.get("day", 1))
        # 农历输入时转换为公历再起局
        if cal_type == "lunar":
            try:
                from zhouyi.foundation.calendar_engine.converter import lunar_to_solar
                solar = lunar_to_solar(ly, lm, ld)
                year, month, day = solar.year, solar.month, solar.day
            except Exception:
                year, month, day = ly, lm, ld
        else:
            year, month, day = ly, lm, ld
        hour = int(data.get("hour", 12))
        minute = 0
        direction = ""
        qt = (data.get("question_type") or input_data.question_type or "").strip()

        dt = datetime(year, month, day, hour, minute or 0)
        name = (data.get("name") or "").strip()
        gender = (data.get("gender") or "male").strip()

        # 1. 定节气
        calc = SolarTermCalculator()
        term = calc.get_current_term(dt)
        term_name = term.name if term else "冬至"

        # 2. 定阴阳遁
        yang_dun = _is_yang_dun(term_name)

        # 3. 定三元
        yuan = _determine_yuan(dt, term_name, calc)

        # 4. 定局数
        ju = _calc_ju(term_name, yuan, yang_dun)

        # 5. 日时干支
        day_gz = get_day_ganzhi(year, month, day)
        day_gan = day_gz[:1]
        hour_gz = get_hour_ganzhi(day_gan, hour, minute)

        # 6. 时辰旬首
        xunshou = _get_xunshou(hour_gz)
        zhifu_gan = LIU_JIA_LIUYI.get(xunshou, "戊")

        # 7. 空亡
        kongwang = LIU_JIA_KONGWANG.get(xunshou, ("戌", "亥"))

        # 8. 排地盘
        dipan = _arrange_dipan(ju, yang_dun)

        # 9. 找直符干在地盘宫位
        zhifu_gong = None
        for gong, gan in dipan.items():
            if gan == zhifu_gan:
                zhifu_gong = gong
                break
        if zhifu_gong is None:
            zhifu_gong = ju

        # 10. 排天盘
        tianpan = _arrange_tianpan(ju, yang_dun, hour_gz, dipan)

        # 11. 排九星（随直符运转）
        jiuxing = _arrange_jiuxing(zhifu_gong, yang_dun)

        # 12. 直使宫（旬首干所在宫）
        zhishi_gong = zhifu_gong  # 简化：直使宫=直符宫（实际有区别）

        # 13. 排八门
        bameng = _arrange_bamen(zhishi_gong, yang_dun, hour_gz, dipan)

        # 14. 排八神
        bashen = _arrange_bashen(zhifu_gong, yang_dun)

        # 15. 方位宫
        direction_gong = FANGWEI_TO_GONG.get(direction, None) if direction else None

        # 16. 吉格凶格
        patterns = _check_patterns(dipan, tianpan, zhifu_gong, zhishi_gong, kongwang)

        # 17. 用神宫位（根据问事类型取用）
        yongshen_gong = self._get_yongshen_gong(qt, direction_gong)

        # 组合九宫盘面数据
        gong_data: _Dict[int, _Dict] = {}
        for gong in range(1, 10):
            gong_data[gong] = {
                "gong_name": GONG_NAME.get(gong, ""),
                "fangwei": GONG_FANGWEI.get(gong, ""),
                "wuxing": BAGUA_WUXING.get(gong, ""),
                "dipan": dipan.get(gong, ""),      # 地盘三奇六仪
                "tianpan": tianpan.get(gong, ""),   # 天盘三奇六仪
                "jiuxing": jiuxing.get(gong, ""),   # 九星
                "bamen": bameng.get(gong, ""),      # 八门
                "bashen": bashen.get(gong, ""),     # 八神
            }

        raw = {
            "datetime": dt.strftime("%Y-%m-%d %H:%M"),
            "solar_term": term_name,
            "yuan": ["上元", "中元", "下元"][yuan],
            "yang_dun": yang_dun,
            "dun_type": "阳遁" if yang_dun else "阴遁",
            "ju": ju,
            "day_gz": day_gz,
            "hour_gz": hour_gz,
            "xunshou": xunshou,
            "zhifu_gan": zhifu_gan,
            "zhifu_gong": zhifu_gong,
            "zhifu_star": JIUXING_GONG.get(zhifu_gong, "天禽"),
            "zhishi": BAMEN_GONG.get(zhifu_gong, "死门") if zhifu_gong != 5 else "死门",
            "zhishi_gong": zhishi_gong,
            "kongwang": kongwang,
            "dipan": dipan,
            "tianpan": tianpan,
            "jiuxing": jiuxing,
            "bameng": bameng,
            "bashen": bashen,
            "gong_data": gong_data,
            "patterns": patterns,
            "direction": direction,
            "direction_gong": direction_gong,
            "question_type": qt,
            "name": name,
            "gender": gender,
            "yongshen_gong": yongshen_gong,
        }

        return EngineResult(
            engine_id=self.id,
            raw_data=raw,
            chart_data={
                "type": "qimen_chart",
                "gong_data": gong_data,
                "dun_type": "阳遁" if yang_dun else "阴遁",
                "ju": ju,
                "zhifu_gong": zhifu_gong,
                "zhishi_gong": zhishi_gong,
                "patterns": patterns,
            },
        )

    def _get_yongshen_gong(self, qt: str, direction_gong: Optional[int]) -> Optional[int]:
        """根据问事类型取用神宫位"""
        if direction_gong:
            return direction_gong
        # 简化映射
        qt_to_gong = {
            "事业": 6, "财运": 8, "婚姻": 2, "考试": 4,
            "出行": 6, "健康": 1, "官司": 7, "求人": 2,
        }
        return qt_to_gong.get(qt, None)

    # ---------------- analyze ----------------
    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data

        # ---- professional 排盘文本 ----
        prof: _List[str] = []
        person_parts = []
        if d.get("name"):
            person_parts.append(f"姓名 {d['name']}")
        if d.get("gender"):
            person_parts.append(f"性别 {'男' if d['gender'] == 'male' else '女'}")
        if person_parts:
            prof.append("【求测者】" + "  ".join(person_parts))
        prof.append(f"【时间】{d['datetime']}")
        prof.append(f"【干支】日柱 {d['day_gz']}  时柱 {d['hour_gz']}")
        prof.append(f"【节气】{d['solar_term']} · {d['yuan']}")
        prof.append(f"【遁局】{d['dun_type']} {d['ju']}局")
        prof.append(f"【旬首】{d['xunshou']}  直符干:{d['zhifu_gan']}")
        prof.append(f"【直符】{d['zhifu_star']}星 落 {GONG_NAME.get(d['zhifu_gong'],'?')}宫({d['zhifu_gong']}宫)")
        prof.append(f"【直使】{d['zhishi']} 落 {GONG_NAME.get(d['zhishi_gong'],'?')}宫({d['zhishi_gong']}宫)")
        prof.append(f"【空亡】{d['kongwang'][0]}、{d['kongwang'][1]}")

        if d.get("direction"):
            prof.append(f"【方位】{d['direction']} → {GONG_NAME.get(d['direction_gong'],'?')}宫({d['direction_gong']}宫)")

        # 九宫盘面表
        prof.append("")
        prof.append("┌─────────┬─────┬─────┬─────┐")
        prof.append("│  宫位    │  星  │  门  │  神  │")
        prof.append("│         │天/地 │天/地 │     │")
        prof.append("├─────────┼─────┼─────┼─────┤")
        # 按九宫顺序排布: 巽4 离9 坤2 | 震3 中5 兑7 | 艮8 坎1 乾6
        # 但我们按数字顺序展示
        gong_display_order = [4, 9, 2, 3, 5, 7, 8, 1, 6]
        gd = d["gong_data"]
        for i, gong in enumerate(gong_display_order):
            info = gd[gong]
            label = f"{info['gong_name']}{gong}宫({info['fangwei']})"
            star = info["jiuxing"]
            men = info["bamen"]
            shen = info["bashen"]
            td = f"{info['tianpan']}/{info['dipan']}"
            prof.append(f"│ {label:<8}│ {star:<5}│ {men:<5}│ {shen:<5}│")
            if i == 2 or i == 5:
                prof.append("├─────────┼─────┼─────┼─────┤")
        prof.append("└─────────┴─────┴─────┴─────┘")
        prof.append("注: 天/地列=天盘干/地盘干")

        # 格局
        patterns = d["patterns"]
        if patterns:
            prof.append("")
            ji_patterns = [p for p in patterns if "吉" in p["type"]]
            xiong_patterns = [p for p in patterns if "凶" in p["type"]]
            if ji_patterns:
                prof.append("【吉格】")
                for p in ji_patterns:
                    prof.append(f"  ★ {p['name']}（{p['type']}）: {p['desc']}")
            if xiong_patterns:
                prof.append("【凶格】")
                for p in xiong_patterns:
                    prof.append(f"  ✗ {p['name']}（{p['type']}）: {p['desc']}")
        else:
            prof.append("\n【格局】无明显特殊格局")

        professional = "\n".join(prof)

        # ---- popular 通俗解读 ----
        pop: _List[str] = []
        dun = d["dun_type"]
        ju = d["ju"]
        pop.append(f"【总体盘面】此刻为「{d['solar_term']}」节气{d['yuan']}，排得「{dun} {ju}局」。")
        pop.append(f"  · 直符（核心吉神）= {d['zhifu_star']}星，居{GONG_NAME.get(d['zhifu_gong'],'?')}宫")
        pop.append(f"  · 直使（行动方向）= {d['zhishi']}，居{GONG_NAME.get(d['zhishi_gong'],'?')}宫")

        # 吉格凶格白话
        if ji_patterns:
            pop.append(f"【吉象 · {len(ji_patterns)}个】")
            for p in ji_patterns:
                pop.append(f"  ★ {p['name']}：{p['desc']}")
        if xiong_patterns:
            pop.append(f"【凶象 · {len(xiong_patterns)}个】")
            for p in xiong_patterns:
                pop.append(f"  ⚠ {p['name']}：{p['desc']}")
        if not ji_patterns and not xiong_patterns:
            pop.append("【格局】盘面平稳，无明显吉凶格局，以中平论之。")

        # 用神宫分析
        yongshen_gong = d.get("yongshen_gong")
        if yongshen_gong:
            ys_info = d["gong_data"][yongshen_gong]
            pop.append(f"【用神宫 · {GONG_NAME.get(yongshen_gong,'?')}宫({yongshen_gong}宫)】")
            star = ys_info["jiuxing"]
            men = ys_info["bamen"]
            shen = ys_info["bashen"]
            pop.append(f"  · 九星: {star}（{JIUXING_JIXIONG.get(star,'?')}）— {JIUXING_LEIXIANG.get(star,'')}")
            pop.append(f"  · 八门: {men}（{BAMEN_JIXIONG.get(men,'?')}）— {BAMEN_LEIXIANG.get(men,'')}")
            pop.append(f"  · 八神: {shen}（{BASHEN_JIXIONG.get(shen,'?')}）— {BASHEN_LEIXIANG.get(shen,'')}")

            # 三层综合判断
            star_ji = JIUXING_JIXIONG.get(star, "") in ("吉", "大吉")
            men_ji = BAMEN_JIXIONG.get(men, "") in ("吉", "大吉", "小吉")
            shen_ji = BASHEN_JIXIONG.get(shen, "") in ("吉", "大吉")
            score = sum([star_ji, men_ji, shen_ji])
            if score >= 3:
                pop.append("  ★ 星门神三层皆吉 → 大吉之象，谋事可成")
            elif score >= 2:
                pop.append("  ☆ 三层中有两层得吉 → 中吉之象，可行但需注意细节")
            elif score >= 1:
                pop.append("  ○ 三层中仅一层得吉 → 中平偏吉，谨慎行事")
            else:
                pop.append("  △ 星门神三层皆凶 → 不利之象，宜守不宜进")

        # 问事分类建议
        qt = d.get("question_type", "")
        if qt:
            pop.append(self._question_advice(qt, d, yongshen_gong))

        popular = "\n".join(pop)

        # ---- educational 教学解析 ----
        edu: _List[str] = []
        edu.append(
            "【奇门遁甲基础】奇门遁甲以时间排盘，模拟天时地利人和的时空模型。\n"
            "  · 阳遁（冬至→夏至）：气机上升，利于进取\n"
            "  · 阴遁（夏至→冬至）：气机下降，利于收藏\n"
            f"  本案 {dun} {ju}局，戊从{ju}宫起{'顺' if d['yang_dun'] else '逆'}飞九宫。"
        )
        edu.append(
            "【定局原理】\n"
            "  1. 定节气：以当前时间所在节气为准\n"
            "  2. 定三元：每节气分上中下三元，各约5天\n"
            "  3. 定局数：查节气-元-局对照表\n"
            f"  本案节气={d['solar_term']}，{d['yuan']}，局数={ju}"
        )
        edu.append(
            "【四层盘面 · 教学】\n"
            "  ① 地盘：三奇六仪（戊己庚辛壬癸丁丙乙）按局数飞布，不动\n"
            "  ② 天盘：以直符干为起点，随时间运转\n"
            "  ③ 九星：天蓬/天任/天冲/天辅/天英/天芮/天柱/天心/天禽，随直符运转\n"
            "  ④ 八门：休/生/伤/杜/景/死/惊/开，随直使运转\n"
            "  ⑤ 八神：直符/腾蛇/太阴/六合/白虎/玄武/九地/九天，随直符运转\n"
            "  层次从底到顶：地盘→天盘→九星→八门→八神"
        )
        edu.append(
            "【直符直使 · 教学】\n"
            "  · 直符 = 时辰旬首所遁之干在天盘的位置 + 该宫九星\n"
            "  · 直使 = 时辰旬首所遁之干在地盘宫位的本位门\n"
            "  · 旬首：甲子戊、甲戌己、甲申庚、甲午辛、甲辰壬、甲寅癸\n"
            f"  本案时柱{d['hour_gz']}→旬首{d['xunshou']}→直符干{d['zhifu_gan']}"
            f"→直符{d['zhifu_star']}星落{d['zhifu_gong']}宫"
        )
        edu.append(
            "【九星吉凶口诀】\n"
            "  天辅天心天禽吉，天任天芮次第推\n"
            "  天蓬天柱天冲凶，天英小凶须记取"
        )
        edu.append(
            "【八门吉凶口诀】\n"
            "  开休生为三吉门，伤杜景死惊门凶\n"
            "  开门宜行不宜守，休门宜聚不宜争\n"
            "  生门求财大吉利，死门吊丧最相应"
        )
        edu.append(
            "【八神吉凶口诀】\n"
            "  直符太阴九地吉，六合九天次第推\n"
            "  腾蛇白虎与玄武，三凶之神须回避"
        )
        edu.append(
            "【常用吉格】\n"
            "  · 青龙返首（戊加戊）：大吉\n"
            "  · 飞鸟跌穴（乙加辛）：大吉\n"
            "  · 三奇升殿（丁丙乙各加同干）：吉\n"
            "【常用凶格】\n"
            "  · 击刑入墓：诸事不顺\n"
            "  · 战格（庚加庚）：争斗官灾\n"
            "  · 荧入白（丙加庚）：贼来灾祸\n"
            "  · 白入荧（庚加丙）：贼去不吉"
        )
        if d["patterns"]:
            edu.append(f"  本案格局：{'、'.join(p['name'] for p in d['patterns'])}")

        educational = "\n".join(edu)

        # ---- details 结构化 ----
        details = {
            "datetime": d["datetime"],
            "solar_term": d["solar_term"],
            "yuan": d["yuan"],
            "yang_dun": d["yang_dun"],
            "dun_type": d["dun_type"],
            "ju": d["ju"],
            "day_gz": d["day_gz"],
            "hour_gz": d["hour_gz"],
            "xunshou": d["xunshou"],
            "zhifu_gan": d["zhifu_gan"],
            "zhifu_gong": d["zhifu_gong"],
            "zhifu_star": d["zhifu_star"],
            "zhishi": d["zhishi"],
            "zhishi_gong": d["zhishi_gong"],
            "kongwang": d["kongwang"],
            "gong_data": d["gong_data"],
            "patterns": d["patterns"],
            "direction": d["direction"],
            "direction_gong": d["direction_gong"],
            "question_type": d["question_type"],
            "yongshen_gong": d["yongshen_gong"],
            # 九宫汇总
            "dipan": d["dipan"],
            "tianpan": d["tianpan"],
            "jiuxing": d["jiuxing"],
            "bameng": d["bameng"],
            "bashen": d["bashen"],
        }

        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

    def _question_advice(self, qt: str, d: dict, yongshen_gong: Optional[int]) -> str:
        """问事分类建议"""
        if not yongshen_gong:
            return f"【{qt}·建议】未指定方位或问事类型不在映射表内，建议参考直符宫{d['zhifu_gong']}宫综合判断。"

        info = d["gong_data"][yongshen_gong]
        star = info["jiuxing"]
        men = info["bamen"]
        shen = info["bashen"]

        # 根据问事类型取关键用神
        advice_map = {
            "事业": ("开门", "直符"),
            "财运": ("生门", "太阴"),
            "婚姻": ("六合", "休门"),
            "考试": ("景门", "天辅"),
            "出行": ("开门", "九天"),
            "健康": ("天心", "休门"),
            "官司": ("开门", "直符"),
            "求人": ("休门", "太阴"),
        }

        expected_men, expected_shen = advice_map.get(qt, ("生门", "直符"))

        lines = [f"【{qt}·用神分析】"]
        lines.append(f"  · 参考：{qt}事以「{expected_men}」为首选门、「{expected_shen}」为首选神")

        if men == expected_men:
            lines.append(f"  ★ 用神门「{men}」临本宫，大吉！事可成。")
        elif BAMEN_JIXIONG.get(men, "") in ("吉", "大吉"):
            lines.append(f"  ☆ 用神门「{men}」虽非首选但属吉门，可行。")
        else:
            lines.append(f"  △ 用神门「{men}」非首选且为{BAMEN_JIXIONG.get(men,'?')}门，宜慎重。")

        if shen == expected_shen:
            lines.append(f"  ★ 用神「{shen}」临宫，贵人相助。")
        elif BASHEN_JIXIONG.get(shen, "") in ("吉", "大吉"):
            lines.append(f"  ☆ 神煞「{shen}」为吉神，有助力。")
        else:
            lines.append(f"  △ 神煞「{shen}」为{BASHEN_JIXIONG.get(shen,'?')}神，须防干扰。")

        return "\n".join(lines)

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

        # sections 结构化
        sections: _List[dict] = []

        # 1. 基本信息
        sections.append({
            "title": "基本信息",
            "content": (
                f"时间：{d.get('datetime','')}\n"
                f"干支：日柱 {d.get('day_gz','')}  时柱 {d.get('hour_gz','')}\n"
                f"节气：{d.get('solar_term','')} · {d.get('yuan','')}\n"
                f"旬首：{d.get('xunshou','')}（直符干：{d.get('zhifu_gan','')}）\n"
                f"空亡：{d.get('kongwang',('',''))[0]}、{d.get('kongwang',('',''))[1]}"
            ),
        })

        # 2. 遁局
        sections.append({
            "title": "遁局",
            "content": f"{d.get('dun_type','')} {d.get('ju','')}局",
        })

        # 3. 直符直使
        sections.append({
            "title": "直符直使",
            "content": (
                f"直符：{d.get('zhifu_star','')}星 落 {GONG_NAME.get(d.get('zhifu_gong',0),'?')}宫（{d.get('zhifu_gong','')}宫）\n"
                f"直使：{d.get('zhishi','')} 落 {GONG_NAME.get(d.get('zhishi_gong',0),'?')}宫（{d.get('zhishi_gong','')}宫）"
            ),
        })

        # 4. 九宫盘面
        gd = d.get("gong_data", {})
        if gd:
            lines = []
            gong_order = [4, 9, 2, 3, 5, 7, 8, 1, 6]
            for gong in gong_order:
                info = gd.get(gong, {})
                lines.append(
                    f"{info.get('gong_name','')}{gong}宫({info.get('fangwei','')}): "
                    f"星={info.get('jiuxing','')} 门={info.get('bamen','')} "
                    f"神={info.get('bashen','')} 天/地={info.get('tianpan','')}/{info.get('dipan','')}"
                )
            sections.append({"title": "九宫盘面", "content": "\n".join(lines)})

        # 5. 吉格凶格
        patterns = d.get("patterns", [])
        if patterns:
            ji = [p for p in patterns if "吉" in p["type"]]
            xiong = [p for p in patterns if "凶" in p["type"]]
            lines = []
            if ji:
                lines.append("★ 吉格：")
                for p in ji:
                    lines.append(f"  {p['name']}（{p['type']}）— {p['desc']}")
            if xiong:
                lines.append("✗ 凶格：")
                for p in xiong:
                    lines.append(f"  {p['name']}（{p['type']}）— {p['desc']}")
            sections.append({"title": "吉格凶格", "content": "\n".join(lines)})
        else:
            sections.append({"title": "吉格凶格", "content": "无明显特殊格局，以中平论之"})

        # 6. 用神宫
        ys_gong = d.get("yongshen_gong")
        if ys_gong and gd:
            info = gd.get(ys_gong, {})
            star = info.get("jiuxing", "")
            men = info.get("bamen", "")
            shen = info.get("bashen", "")
            sections.append({
                "title": f"用神宫 · {GONG_NAME.get(ys_gong,'?')}宫（{ys_gong}宫）",
                "content": (
                    f"方位：{info.get('fangwei','')}\n"
                    f"九星：{star}（{JIUXING_JIXIONG.get(star,'?')}）— {JIUXING_LEIXIANG.get(star,'')}\n"
                    f"八门：{men}（{BAMEN_JIXIONG.get(men,'?')}）— {BAMEN_LEIXIANG.get(men,'')}\n"
                    f"八神：{shen}（{BASHEN_JIXIONG.get(shen,'?')}）— {BASHEN_LEIXIANG.get(shen,'')}"
                ),
            })

        # 7. 方位
        direction = d.get("direction", "")
        if direction:
            dg = d.get("direction_gong")
            sections.append({
                "title": "求测方位",
                "content": f"方位：{direction} → {GONG_NAME.get(dg,'?')}宫（{dg}宫）",
            })

        # 8. 权限说明
        if permission_level == "free":
            sections.append({
                "title": "权限说明",
                "content": "（免费层：展示完整排盘。升级付费可获「通俗解读（盘面总论·吉凶象·用神分析·问事建议）」；升级大师可获「教学解析（定局原理·四层盘面·吉凶口诀）」。）",
            })
        elif permission_level == "paid":
            sections.append({
                "title": "权限说明",
                "content": "（付费层：已开启通俗解读。升级大师可获完整教学解析。）",
            })

        title = (
            f"奇门遁甲 · {d.get('dun_type','')} {d.get('ju','')}局 "
            f"（{d.get('solar_term','')}{d.get('yuan','')}）"
        )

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
            "type": "qimen_chart",
            "gong_data": d.get("gong_data", {}),
            "dun_type": d.get("dun_type", ""),
            "ju": d.get("ju", 0),
            "zhifu_gong": d.get("zhifu_gong", 0),
            "zhishi_gong": d.get("zhishi_gong", 0),
            "patterns": d.get("patterns", []),
        }
