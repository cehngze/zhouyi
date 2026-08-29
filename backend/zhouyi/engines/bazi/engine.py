"""
S3 四柱八字引擎
排四柱（年月日时）+ 藏干透干 + 十神 + 日主旺衰 + 格局 + 用神喜忌
+ 大运流年 + 合冲刑害 + 空亡 + 三端解读（professional/popular/educational）

输入: 出生日期时间(公历/农历) + 性别 + (可选)出生地
排盘: 四柱干支 + 藏干(本/中/余气) + 空亡 + 大运(起运岁数精算) + 流年
分析: 十神(天干+地支藏干) / 五行统计(含藏干权重) / 日主旺衰 / 格局 / 用神 / 合冲刑害
"""

from datetime import datetime
from typing import List as _List, Dict as _Dict, Tuple as _Tuple, Optional

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)
from zhouyi.foundation.calendar_engine.ganzhi import (
    get_four_pillars, get_year_ganzhi, get_shengxiao,
)
from zhouyi.foundation.calendar_engine.converter import solar_to_lunar
from zhouyi.foundation.calendar_engine.solar_terms import (
    SolarTermCalculator, get_current_term,
)
from zhouyi.foundation.wuxing_engine import (
    get_relation,
    TIAN_GAN_WUXING, DI_ZHI_WUXING, SHENG, KE,
)
from zhouyi.foundation.tiangan_dizhi_engine import (
    LIU_SHI_JIA_ZI, get_nayin, GAN_YIN_YANG,
    check_chong, check_liu_he, check_san_he, check_hai, check_hui_ju,
    check_gan_he, get_kong_wang,
)


# ============================================================
# 地支藏干表（本气 / 中气 / 余气）
# ============================================================
DIZHI_CANG_GAN: _Dict[str, _Tuple[str, Optional[str], Optional[str]]] = {
    # 子宫: 本癸水，无中余气
    "子": ("癸", None, None),
    # 丑宫: 己土本气，癸水中气，辛金余气
    "丑": ("己", "癸", "辛"),
    # 寅宫: 甲木本气，丙火中气，戊土余气
    "寅": ("甲", "丙", "戊"),
    # 卯宫: 乙木本气
    "卯": ("乙", None, None),
    # 辰宫: 戊土本气，乙木中气，癸水余气
    "辰": ("戊", "乙", "癸"),
    # 巳宫: 丙火本气，庚金中气，戊土余气
    "巳": ("丙", "庚", "戊"),
    # 午宫: 丁火本气，己土中气
    "午": ("丁", "己", None),
    # 未宫: 己土本气，丁火中气，乙木余气
    "未": ("己", "丁", "乙"),
    # 申宫: 庚金本气，壬水中气，戊土余气
    "申": ("庚", "壬", "戊"),
    # 酉宫: 辛金本气
    "酉": ("辛", None, None),
    # 戌宫: 戊土本气，丁火中气，辛金余气
    "戌": ("戊", "丁", "辛"),
    # 亥宫: 壬水本气，甲木中气
    "亥": ("壬", "甲", None),
}

# 藏干权重（本/中/余气 → 用于五行力量统计）
CANG_GAN_WEIGHT = {"本气": 0.6, "中气": 0.3, "余气": 0.1}

# 五行全集
WX_ALL = ["金", "木", "水", "火", "土"]
TIAN_GAN_LIST = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DI_ZHI_LIST = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
# 地支顺位（寅起 1，用于命宫/身宫推算）
ZHOU_YI_ORDER = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]
SHI_CHEN_ORDER = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]


def _count_wx(pillars: _Dict[str, str]) -> _Dict[str, float]:
    """统计四柱五行力量（天干1.0 + 藏干0.6/0.3/0.1）"""
    wx = {w: 0.0 for w in WX_ALL}
    for pos in ("year", "month", "day", "hour"):
        g = pillars[pos][:1]
        w = TIAN_GAN_WUXING.get(g, "")
        if w in wx:
            wx[w] += 1.0
        for level, weight in (("本气", 0.6), ("中气", 0.3), ("余气", 0.1)):
            for cg in _cang_gan(pillars[pos][1:])[level]:
                w = TIAN_GAN_WUXING.get(cg, "")
                if w in wx:
                    wx[w] += weight
    return {k: round(v, 2) for k, v in wx.items()}


def _cang_gan(zhi: str) -> _Dict[str, _List[str]]:
    """地支 → {本气:[], 中气:[], 余气:[]} 藏干"""
    ben, zhong, yu = DIZHI_CANG_GAN.get(zhi, ("", None, None))
    return {
        "本气": [ben] if ben else [],
        "中气": [zhong] if zhong else [],
        "余气": [yu] if yu else [],
    }


def _all_cang_gans(zhi: str) -> _List[str]:
    """地支所有藏干（本→中→余顺序，可能有 None，过滤后返回）"""
    ben, zhong, yu = DIZHI_CANG_GAN.get(zhi, ("", None, None))
    return [g for g in (ben, zhong, yu) if g]


# ============================================================
# 十神名映射 helper
# ============================================================
def _ten_god_name(day_gan: str, other_gan: str) -> str:
    """
    根据日主(day_gan) 与其他天干的五行关系 + 阴阳异同 得十神名
    生我=印（正印/偏印） 同我=比劫（比肩/劫财）
    我生=食伤（食神/伤官） 我克=财（正财/偏财）
    克我=官杀（正官/七杀）
    同阴阳为偏：偏印（枭神）/劫财/伤官/偏财/七杀（偏官）
    异阴阳为正：正印/比肩/食神/正财/正官
    """
    if other_gan == day_gan:
        return "日主"
    day_yy = GAN_YIN_YANG.get(day_gan, "阳")
    day_wx = TIAN_GAN_WUXING.get(day_gan, "")
    o_yy = GAN_YIN_YANG.get(other_gan, "阳")
    o_wx = TIAN_GAN_WUXING.get(other_gan, "")
    same = day_yy == o_yy
    rel = get_relation(day_wx, o_wx)
    if rel == "比和":
        return "比肩" if same else "劫财"
    if rel == "被生":
        # 生我者为印
        return "偏印" if same else "正印"
    if rel == "生":
        # 我生者为食伤
        return "食神" if same else "伤官"
    if rel == "克":
        # 我克者为财
        return "偏财" if same else "正财"
    if rel == "被克":
        # 克我者为官杀
        return "七杀" if same else "正官"
    return ""


# ============================================================
# 长生十二宫（十二长生：长生/沐浴/冠带/临官/帝旺/衰/病/死/墓/绝/胎/养）
# ============================================================
BRANCHES_12 = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
TWELVE_STAGES = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]
# 各天干「长生」所在地支（阳干顺排、阴干逆排）
_ZHANG_SHENG = {
    "甲": "亥", "丙": "寅", "戊": "寅", "庚": "巳", "壬": "申",
    "乙": "午", "丁": "酉", "己": "酉", "辛": "子", "癸": "卯",
}


def _twelve_stage(stem: str, branch: str) -> str:
    """返回 stem 在 branch 的十二长生位（阳干顺、阴干逆）"""
    if stem not in _ZHANG_SHENG or branch not in BRANCHES_12:
        return ""
    start = BRANCHES_12.index(_ZHANG_SHENG[stem])
    idx = BRANCHES_12.index(branch)
    is_yang = GAN_YIN_YANG.get(stem, "阳") == "阳"
    offset = (idx - start) % 12 if is_yang else (start - idx) % 12
    return TWELVE_STAGES[offset]


# ============================================================
# 神煞（基于日干 / 年支 / 日支）
# ============================================================
def _san_he_zhi(zhi: str) -> "Optional[_Tuple[str, str, str]]":
    """返回包含该地支的三合局元组，否则 None"""
    groups = [("申", "子", "辰"), ("寅", "午", "戌"), ("巳", "酉", "丑"), ("亥", "卯", "未")]
    for g in groups:
        if zhi in g:
            return g
    return None


# 三合局 → 神煞地支映射（驿马/桃花/华盖/劫煞/灾煞/墓煞）
_SHENSHA_MAP = {
    ("申", "子", "辰"): {"yima": "寅", "taohua": "酉", "huagai": "辰", "jiesha": "巳", "zaisha": "午", "musha": "未"},
    ("寅", "午", "戌"): {"yima": "申", "taohua": "卯", "huagai": "戌", "jiesha": "亥", "zaisha": "子", "musha": "丑"},
    ("巳", "酉", "丑"): {"yima": "亥", "taohua": "午", "huagai": "丑", "jiesha": "寅", "zaisha": "卯", "musha": "辰"},
    ("亥", "卯", "未"): {"yima": "巳", "taohua": "子", "huagai": "未", "jiesha": "申", "zaisha": "酉", "musha": "戌"},
}


def _shensha_list(gan: str, zhi: str, day_gan: str, ref_year_zhi: str, ref_day_zhi: str) -> _List[str]:
    """返回该干支所带神煞（结合日干、年支、日支三套规则）"""
    out: _List[str] = []
    # 天乙贵人（日干）
    TY = {"甲": ("丑", "未"), "戊": ("丑", "未"), "庚": ("丑", "未"),
          "乙": ("子", "申"), "己": ("子", "申"),
          "丙": ("亥", "酉"), "丁": ("亥", "酉"),
          "壬": ("卯", "巳"), "癸": ("卯", "巳"), "辛": ("寅", "午")}
    if zhi in TY.get(day_gan, ()):
        out.append("天乙贵人")
    # 文昌贵人（日干）
    WC = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申", "己": "酉",
          "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
    if zhi == WC.get(day_gan):
        out.append("文昌贵人")
    # 禄神 / 羊刃（日干）
    LU = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳", "己": "午",
          "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
    YR = {"甲": "卯", "乙": "辰", "丙": "午", "丁": "未", "戊": "午", "己": "未",
          "庚": "酉", "辛": "戌", "壬": "子", "癸": "丑"}
    if zhi == LU.get(day_gan):
        out.append("禄神")
    if zhi == YR.get(day_gan):
        out.append("羊刃")
    # 年支 / 日支 三合局神煞
    for ref in (ref_year_zhi, ref_day_zhi):
        g = _san_he_zhi(ref)
        if not g:
            continue
        m = _SHENSHA_MAP.get(g)
        if not m:
            continue
        if zhi == m["yima"] and "驿马" not in out:
            out.append("驿马")
        if zhi == m["taohua"] and "桃花" not in out:
            out.append("桃花")
        if zhi == m["huagai"] and "华盖" not in out:
            out.append("华盖")
        if zhi == m["jiesha"] and "劫煞" not in out:
            out.append("劫煞")
        if zhi == m["zaisha"] and "灾煞" not in out:
            out.append("灾煞")
    return out


# 五虎遁：年干 → 正月（寅月）天干
_WUHU_DUN = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚", "辛": "庚",
             "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}


def _month_ganzhi(year_gan: str, month_idx: int) -> str:
    """month_idx 1..12（1=寅月/正月），按五虎遁推月干支"""
    base_gan = _WUHU_DUN.get(year_gan, "丙")
    zhi_list = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]
    base_gz = base_gan + "寅"
    try:
        base_idx = LIU_SHI_JIA_ZI.index(base_gz)
    except ValueError:
        return ""
    return LIU_SHI_JIA_ZI[(base_idx + (month_idx - 1)) % 60]


# ============================================================
# 日主旺衰算法（得令/得地/得势，0~100 分）
# ============================================================
def _wang_shuai(day_gan: str, pillars: _Dict[str, str]) -> _Dict[str, object]:
    """
    日主旺衰打分（简化经典法）
    总分数 = 令分(40) + 地分(30) + 势分(30)

    令分：是否得月令（月支五行与日主五行关系）
      - 月支生我 / 我五行 == 月支五行本气：40 满
      - 我生月支：15
      - 月支克我：5
      - 我克月支：10
    地分：年/月/日/时 四支中，日主五行的藏干权重累计 × 30
    势分：四干中，生我、比和的干数量统计 × 30
    """
    day_wx = TIAN_GAN_WUXING.get(day_gan, "")
    month_zhi = pillars["month"][1:]
    month_ben_gan, _, _ = DIZHI_CANG_GAN.get(month_zhi, ("", None, None))
    month_ben_wx = TIAN_GAN_WUXING.get(month_ben_gan, DI_ZHI_WUXING.get(month_zhi, ""))

    # ---- 令分 (0-40) ----
    ling_rel = get_relation(day_wx, month_ben_wx)
    if ling_rel == "比和" or ling_rel == "被生":  # 月支=我或月支生我
        ling_score = 40
    elif ling_rel == "生":
        ling_score = 15  # 我去生月支（泄）
    elif ling_rel == "克":
        ling_score = 10  # 我克月支（耗）
    elif ling_rel == "被克":
        ling_score = 5   # 月支克我
    else:
        ling_score = 20

    # ---- 地分 (0-30) ----
    # 4 地支藏干 × 权重 × 本气为日五行 则取分
    di_total = 0.0
    for pos in ("year", "month", "day", "hour"):
        zhi = pillars[pos][1:]
        cg = _cang_gan(zhi)
        for level, weight in (("本气", 0.6), ("中气", 0.3), ("余气", 0.1)):
            for gan in cg[level]:
                wx = TIAN_GAN_WUXING.get(gan, "")
                if wx == day_wx:
                    di_total += weight
                elif SHENG.get(wx) == day_wx:  # 藏干生日主
                    di_total += weight * 0.6
    di_score = min(30, int(30 * di_total))

    # ---- 势分 (0-30) ----
    shi_total = 0
    for pos in ("year", "month", "day", "hour"):
        gan = pillars[pos][:1]
        if gan == day_gan:
            shi_total += 1.0
            continue
        wx = TIAN_GAN_WUXING.get(gan, "")
        if wx == day_wx:       # 同五行=比劫助
            shi_total += 0.8
        elif SHENG.get(wx) == day_wx:  # 印星生
            shi_total += 1.0
        elif SHENG.get(day_wx) == wx:  # 食伤泄
            shi_total -= 0.5
        elif KE.get(wx) == day_wx:     # 官杀克
            shi_total -= 0.8
        elif KE.get(day_wx) == wx:     # 财星耗
            shi_total -= 0.3
    # 归一：理想满分 4 (年/月/时干 + 印)
    shi_score = max(0, min(30, int(15 + (shi_total / 4) * 15)))

    total = ling_score + di_score + shi_score

    # 旺衰分级
    if total >= 85:
        level = "极旺"
    elif total >= 65:
        level = "偏旺"
    elif total >= 50:
        level = "中和"
    elif total >= 35:
        level = "偏弱"
    else:
        level = "极弱"

    # ---- 五行阵营（以日主为本）----
    # 印(生我) / 比劫(同我) / 食伤(我生) / 财(我克) / 官杀(克我)
    yin = [w for w in WX_ALL if SHENG.get(w) == day_wx]        # 印星
    bi = [day_wx]                                              # 比劫
    shi = [w for w in WX_ALL if SHENG.get(day_wx) == w]        # 食伤
    cai = [w for w in WX_ALL if KE.get(day_wx) == w]           # 财星
    guan = [w for w in WX_ALL if KE.get(w) == day_wx]          # 官杀

    wx_count = _count_wx(pillars)
    if level in ("极旺", "偏旺"):
        # 旺 → 喜克、泄、耗（官杀 / 食伤 / 财）
        xi_wx = list(dict.fromkeys(guan + shi + cai))
        ji_wx = list(dict.fromkeys(yin + bi))
    elif level in ("极弱", "偏弱"):
        # 弱 → 喜生、助（印 / 比劫）
        xi_wx = list(dict.fromkeys(yin + bi))
        ji_wx = list(dict.fromkeys(guan + shi + cai))
    else:
        # 中和 → 以印比扶身、忌克耗
        xi_wx = list(dict.fromkeys(yin + bi))
        ji_wx = list(dict.fromkeys(guan + cai))

    # 用神取阵营中最弱者（补偏救弊），喜神次弱，闲神为余；忌神取阵营中最强者
    xi_sorted = sorted(xi_wx, key=lambda w: wx_count.get(w, 0))
    ji_sorted = sorted(ji_wx, key=lambda w: -wx_count.get(w, 0))
    yong = xi_sorted[0] if xi_sorted else ""
    xi = xi_sorted[1] if len(xi_sorted) > 1 else ""
    xian = xi_sorted[2] if len(xi_sorted) > 2 else ""
    ji_s = ji_sorted[0] if ji_sorted else ""
    chou = ji_sorted[1] if len(ji_sorted) > 1 else ""

    # 兼容旧字段（favorable / unfavorable 列表）
    yong_list = [w for w in (yong, xi) if w]
    ji_list = [w for w in (ji_s, chou) if w]

    weak = min(wx_count, key=lambda k: wx_count[k])
    strong = max(wx_count, key=lambda k: wx_count[k])
    reason = (
        f"日主{day_gan}（{day_wx}）{level}（令{ling_score}/地{di_score}/势{shi_score}＝{total}）。"
        f"五行「{strong}」偏旺、「{weak}」偏弱；取最弱之「{yong or '—'}」为用神以补偏救弊，"
        f"喜「{xi or '—'}」相助，闲「{xian or '—'}」，忌「{ji_s or '—'}」再来、仇「{chou or '—'}」生扶。"
    )

    return {
        "ling": ling_score, "di": di_score, "shi": shi_score,
        "total": total, "level": level,
        "yong_shen": yong_list,
        "ji_shen": ji_list,
        # 五级明细
        "yong": yong, "xi": xi, "xian": xian, "ji": ji_s, "chou": chou,
        "yong_reason": reason,
    }


# ============================================================
# 起运年龄精算（基于节气差：3日=1岁、1时=10日、1日=4月）
# ============================================================
def _calc_start_age_and_dayun(
    pillars: _Dict[str, str], gender: str,
    year: int, month: int, day: int, hour: int, minute: int,
) -> _Dict[str, object]:
    """
    精算起运年龄：
      1. 顺逆：阳年男顺 / 阴年男逆；女相反
      2. 上一节气（逆）或下一节气（顺） → 计算与出生时间的时差
      3. 换算起运岁数（3 日 = 1 岁）
    返回: {"forward": bool, "start_age": float, "day": [8步大运列表]}
    """
    from datetime import datetime as _DT
    birth_dt = _DT(year, month, day, hour, minute or 0)

    year_gan = pillars["year"][:1]
    is_yang_gan = GAN_YIN_YANG.get(year_gan, "阳") == "阳"
    forward = (gender == "male") == is_yang_gan

    calc = SolarTermCalculator()
    # 获取出生日前后的最近一个节气
    try:
        # 查找 24 节气中离出生时间最近的上一个和下一个
        TERM_ORDER = [
            "立春","雨水","惊蛰","春分","清明","谷雨",
            "立夏","小满","芒种","夏至","小暑","大暑",
            "立秋","处暑","白露","秋分","寒露","霜降",
            "立冬","小雪","大雪","冬至","小寒","大寒",
        ]
        terms_this_year = [calc.get_term(year, name) for name in TERM_ORDER]
        terms_this_year = [t for t in terms_this_year if t is not None]
        # 上一年的小寒、大寒可能在1月上旬，必须加上（跨年节气）
        if year > 1900:
            terms_last = [calc.get_term(year - 1, n) for n in ("小寒", "大寒")]
            terms_this_year += [t for t in terms_last if t is not None]
        # 下一年的立春雨水也可能在12月下旬（实际不会，但保平安）
        try:
            terms_next = [calc.get_term(year + 1, n) for n in ("立春", "雨水")]
            terms_this_year += [t for t in terms_next if t is not None]
        except Exception:
            pass
    except Exception as _e:
        terms_this_year = []

    # 取相邻节
    prev_term = None
    next_term = None
    if terms_this_year:
        before = [t for t in terms_this_year if t.datetime <= birth_dt]
        after  = [t for t in terms_this_year if t.datetime >  birth_dt]
        before.sort(key=lambda t: t.datetime)
        after.sort(key=lambda t: t.datetime)
        if before: prev_term = before[-1]
        if after:  next_term = after[0]

    delta_days = 0.0
    try:
        if forward:
            if next_term:
                delta = next_term.datetime - birth_dt
                delta_days = max(0.0, delta.total_seconds() / 86400.0)
            else:
                delta_days = 90.0  # fallback: 约30岁起运
        else:
            if prev_term:
                delta = birth_dt - prev_term.datetime
                delta_days = max(0.0, delta.total_seconds() / 86400.0)
            else:
                delta_days = 90.0
    except Exception:
        delta_days = 90.0

    # 3 日 = 1 岁  →  1 日 = 4 个月 = 120 天
    # 1 时辰 = 10 日 = 10/365 岁 ≈ 0.0274 岁
    start_age = delta_days / 3.0
    start_age_rounded = round(start_age, 2)

    # 从月柱起 8 步大运（顺/逆）
    month_gz = pillars["month"]
    idx = LIU_SHI_JIA_ZI.index(month_gz) if month_gz in LIU_SHI_JIA_ZI else 0

    dayun_list: _List[_Dict[str, object]] = []
    for i in range(8):
        if forward:
            dz_idx = (idx + i + 1) % 60
        else:
            dz_idx = (idx - i - 1) % 60
        start_a = start_age_rounded + i * 10
        dayun_list.append({
            "step": i + 1,
            "ganzhi": LIU_SHI_JIA_ZI[dz_idx],
            "start_age": round(start_a, 2),
            "end_age": round(start_a + 9.99, 2),
            "wuxing": (
                TIAN_GAN_WUXING.get(LIU_SHI_JIA_ZI[dz_idx][0], ""),
                DI_ZHI_WUXING.get(LIU_SHI_JIA_ZI[dz_idx][1:], ""),
            ),
        })

    # 流年 10 步（从今年起）
    current_year = datetime.now().year
    liunian_list: _List[_Dict[str, object]] = []
    for y in range(current_year, current_year + 10):
        ganzhi = get_year_ganzhi(y)
        liunian_list.append({
            "year": y,
            "ganzhi": ganzhi,
            "wuxing": (
                TIAN_GAN_WUXING.get(ganzhi[0], ""),
                DI_ZHI_WUXING.get(ganzhi[1:], ""),
            ),
        })

    return {
        "forward": forward,
        "delta_days": round(delta_days, 2),
        "start_age": start_age_rounded,
        "prev_term": prev_term.name if prev_term else None,
        "next_term": next_term.name if next_term else None,
        "prev_term_dt": prev_term.datetime.strftime("%Y-%m-%d %H:%M") if prev_term else None,
        "next_term_dt": next_term.datetime.strftime("%Y-%m-%d %H:%M") if next_term else None,
        "dayun": dayun_list,
        "liunian": liunian_list,
    }


# ============================================================
# 格局判断简化版
# ============================================================
def _determine_pattern(pillars: _Dict[str, str], day_gan: str) -> _Dict[str, object]:
    """
    格局判断（简化）：
    以月支藏干透干为格局优先；若月支不透，则看月令与日主五行关系定大格
    返回: {"pattern_name": str, "pattern_type": str, "reason": str}
    """
    day_wx = TIAN_GAN_WUXING.get(day_gan, "")
    month_zhi = pillars["month"][1:]
    month_cangs = _all_cang_gans(month_zhi)
    tiangan_all = [pillars[p][:1] for p in ("year", "month", "hour")]

    # 月支本气是否透于三天干
    tou_gan = None
    for cg in month_cangs:
        if cg in tiangan_all:
            tou_gan = cg
            break

    if tou_gan:
        tou_shishen = _ten_god_name(day_gan, tou_gan)
        pattern_name = {
            "正官": "正官格", "七杀": "七杀格（偏官格）",
            "正印": "正印格", "偏印": "偏印格（枭神格）",
            "食神": "食神格", "伤官": "伤官格",
            "正财": "正财格", "偏财": "偏财格",
            "比肩": "建禄格 / 月劫格（透比）", "劫财": "月劫格（透劫）",
        }.get(tou_shishen, f"月透{tou_gan}成格")
        pattern_type = "月支藏干透干格"
        reason = f"月支{month_zhi}藏干{tou_gan}透出{('年/月/时干')}，取 {pattern_name}"
    else:
        # 不透，则取月令本气五行对日主之十神关系
        month_ben, _, _ = DIZHI_CANG_GAN.get(month_zhi, ("", None, None))
        shishen = _ten_god_name(day_gan, month_ben) if month_ben else ""
        pattern_name = {
            "正官": "正官格", "七杀": "七杀格",
            "正印": "正印格", "偏印": "偏印格",
            "食神": "食神格", "伤官": "伤官格",
            "正财": "正财格", "偏财": "偏财格",
            "比肩": "建禄格", "劫财": "月劫格",
        }.get(shishen, "专旺格/从格（需精查）")
        pattern_type = "月令本气格（不透干）"
        reason = f"月支{month_zhi}本气{month_ben}不透三天干，故以月令本气与日主关系取格 → {pattern_name}"

    return {"pattern_name": pattern_name, "pattern_type": pattern_type, "reason": reason}


# ============================================================
# 调候用神（寒暖燥湿）
# ============================================================
def _calc_tiaohuo(month_zhi: str, day_gan: str) -> _Dict[str, str]:
    """按月令取调候用神（穷通宝鉴思路：寒用暖、燥用润）"""
    TIAOHUO = {
        "寅": ("丙", "春初寒气未退，丙火暖局、癸水润木为美"),
        "卯": ("丙", "仲春木旺，丙火泄秀、癸水养木"),
        "辰": ("丙", "季春土渐燥，甲木疏土、丙火暖局"),
        "巳": ("癸", "初夏火渐炎，癸水调候润局为急"),
        "午": ("壬", "盛夏火旺极，壬水调候第一要务"),
        "未": ("癸", "季夏燥热，癸水润局、金来生水"),
        "申": ("丙", "初秋金旺，丙火制金、丁火炼金成器"),
        "酉": ("丙", "仲秋金锐，丙火调候、丁火点化"),
        "戌": ("甲", "季秋土寒，甲木疏土、丙火暖局"),
        "亥": ("丙", "初冬水寒，丙火调候解冻为要"),
        "子": ("丙", "仲冬水旺极寒，丙火调候必不可缺"),
        "丑": ("丙", "季冬寒土，丙火暖局、甲木疏土"),
    }
    shen, why = TIAOHUO.get(month_zhi, ("", "月令平和，调候可从格局取用"))
    return {"shen": shen, "reason": why}


# ============================================================
# 十神六亲（天干十神 → 六亲/人事 + 有无根）
# ============================================================
LIUQIN_MAP = {
    "正官": "事业·官禄（女命：夫星）",
    "七杀": "权威·魄力（女命：偏夫）",
    "正印": "母亲·长辈·学业",
    "偏印": "继母·偏业·思辨",
    "正财": "财富·实业（男命：妻星）",
    "偏财": "横财·父亲·外缘",
    "食神": "才华·子女（女命：女儿）",
    "伤官": "才艺·口才（女命：儿子）",
    "比肩": "兄弟·朋友·同辈",
    "劫财": "姐妹·竞争·分财",
}


def _has_root(gan: str, pillars: _Dict[str, str]) -> str:
    """天干是否有根（四支藏干含其五行）"""
    w = TIAN_GAN_WUXING.get(gan, "")
    ben = mid = False
    for pos in ("year", "month", "day", "hour"):
        cg = _cang_gan(pillars[pos][1:])
        for level in ("本气", "中气", "余气"):
            for g in cg[level]:
                if TIAN_GAN_WUXING.get(g, "") == w:
                    if level == "本气":
                        ben = True
                    else:
                        mid = True
    if ben:
        return "有根"
    if mid:
        return "弱根"
    return "无根"


def _calc_liuqin(pillars: _Dict[str, str], day_gan: str) -> _List[_Dict[str, str]]:
    out = []
    for pos in ("year", "month", "hour"):  # 日干为日主自身，不取六亲
        g = pillars[pos][:1]
        shen = _ten_god_name(day_gan, g)
        if shen == "日主":
            shen = "比肩"  # 他柱天干同字按比肩论
        out.append({
            "pos": {"year": "年干", "month": "月干", "hour": "时干"}[pos],
            "ganzhi": pillars[pos],
            "shishen": shen,
            "liuqin": LIUQIN_MAP.get(shen, "—"),
            "root": _has_root(g, pillars),
        })
    return out


# ============================================================
# 胎元 / 命宫 / 身宫
# ============================================================
def _calc_extra_pillars(pillars: _Dict[str, str], year_gan: str, hour_zhi: str) -> _Dict[str, str]:
    # 胎元：月干进一、月支进三
    mg = pillars["month"]
    m_gi = TIAN_GAN_LIST.index(mg[0])
    m_zi = DI_ZHI_LIST.index(mg[1])
    tai_yuan = TIAN_GAN_LIST[(m_gi + 1) % 10] + DI_ZHI_LIST[(m_zi + 3) % 12]
    # 命宫：26 - (月支序寅起1 + 时支序子起1)，得寅起序
    mo = ZHOU_YI_ORDER.index(pillars["month"][1:]) + 1
    ho = SHI_CHEN_ORDER.index(hour_zhi) + 1
    mg_idx = (26 - (mo + ho)) % 12
    if mg_idx <= 0:
        mg_idx += 12
    ming_zhi = ZHOU_YI_ORDER[mg_idx - 1]
    ming_gan = _month_ganzhi(year_gan, ZHOU_YI_ORDER.index(ming_zhi) + 1)[:1]
    ming_gong = ming_gan + ming_zhi
    # 身宫：月支序 + 时支序 - 2
    sg_idx = (mo + ho - 2) % 12
    if sg_idx <= 0:
        sg_idx += 12
    shen_zhi = ZHOU_YI_ORDER[sg_idx - 1]
    shen_gan = _month_ganzhi(year_gan, ZHOU_YI_ORDER.index(shen_zhi) + 1)[:1]
    shen_gong = shen_gan + shen_zhi
    return {"taiyuan": tai_yuan, "minggong": ming_gong, "shengong": shen_gong}


# ============================================================
# 大运 / 流年 吉凶（与命局生克冲合判定）
# ============================================================
def _yun_level(ganzhi: str, day_gan: str,
               yong_set: _List[str], ji_set: _List[str],
               pillars: _Dict[str, str]) -> _Dict[str, str]:
    g = ganzhi[0]
    z = ganzhi[1:]
    g_wx = TIAN_GAN_WUXING.get(g, "")
    z_wx = DI_ZHI_WUXING.get(z, "")
    score = 0
    reasons: _List[str] = []
    # 天干五行
    if g_wx in yong_set:
        score += 2
        reasons.append(f"天干{g}（{g_wx}）入喜用，得助")
    elif g_wx in ji_set:
        score -= 2
        reasons.append(f"天干{g}（{g_wx}）犯忌仇，受制")
    # 地支五行
    if z_wx in yong_set:
        score += 1
        reasons.append(f"地支{z}（{z_wx}）入喜用")
    elif z_wx in ji_set:
        score -= 1
        reasons.append(f"地支{z}（{z_wx}）犯忌仇")
    # 地支冲合
    pos_cn = {"year": "年", "month": "月", "day": "日", "hour": "时"}
    for pos in ("year", "month", "day", "hour"):
        pz = pillars[pos][1:]
        if check_chong(z, pz):
            weight = -1 if pos in ("day", "month") else -0.5
            score += weight
            reasons.append(f"地支{z}冲{pos_cn[pos]}柱{pz}（主变动）")
        elif check_liu_he(z, pz):
            reasons.append(f"地支{z}合{pos_cn[pos]}柱{pz}（主聚合）")
    if score >= 2:
        level = "吉"
    elif score <= -2:
        level = "凶"
    else:
        level = "平"
    return {"level": level, "reason": "；".join(reasons) or "与原局无明显生克冲合，平淡过渡"}


# ============================================================
# 综合论断（性格/事业/财运/婚姻/健康，规则化生成）
# ============================================================
WUXING_CHAR = {
    "金": "刚毅果决、重信守义，有原则；过旺易刚愎，过弱易优柔。",
    "木": "仁厚向上、有主见善规划；过旺易执拗，过弱易退缩。",
    "水": "聪慧灵动、善变通多谋略；过旺易漂流，过弱易迷茫。",
    "火": "热情开朗、积极进取重礼仪；过旺易急躁，过弱易怯懦。",
    "土": "诚信稳重、包容务实有担当；过旺易固执，过弱易散漫。",
}
# 五行偏弱对应的脏腑提示
WX_HEALTH = {
    "金": "金弱注意肺、大肠、呼吸道",
    "木": "木弱注意肝、胆、筋骨",
    "水": "水弱注意肾、膀胱、泌尿",
    "火": "火弱注意心、血脉、小肠",
    "土": "土弱注意脾胃、消化",
}
WX_HEALTH_STRONG = {
    "金": "金过旺注意呼吸系统、皮肤",
    "木": "木过旺注意肝胆、情绪郁结",
    "水": "水过旺注意肾水、寒湿",
    "火": "火过旺注意心火、炎症",
    "土": "土过旺注意脾胃壅滞",
}


def _synthesize(pillars, day_gan, day_zhi, day_wx, level, pattern_name,
                wx_count, yong_set, ji_set, gender) -> _Dict[str, str]:
    # 性格
    char = WUXING_CHAR.get(day_wx, "")
    if "食" in pattern_name or "伤" in pattern_name:
        char += "命带食伤，才华外显、善表达创造。"
    elif "官" in pattern_name:
        char += "官星成格，自律严谨、责任心强。"
    elif "印" in pattern_name or "枭" in pattern_name:
        char += "印星得力，内秀好学、得长辈荫庇。"
    elif "财" in pattern_name:
        char += "财星为用，务实重利、善经营。"
    char_out = f"日主{day_gan}{day_zhi}（{day_wx}），{level}。{char}"

    # 事业
    if "官" in pattern_name:
        career = "官星为用，宜公职、管理、权责之位，利升迁名誉。"
    elif "印" in pattern_name or "枭" in pattern_name:
        career = "印星为用，宜文教、学术、研究、文化行业，得师长提携。"
    elif "财" in pattern_name:
        career = "财星为用，宜经商、金融、实业经营，善把握财富机遇。"
    elif "食" in pattern_name or "伤" in pattern_name:
        career = "食伤为用，宜技术、艺术、教育、自由职业或创业，凭才华立身。"
    elif "比" in pattern_name or "劫" in pattern_name or "禄" in pattern_name:
        career = "比劫成格，宜合伙协作、团队打拼，借人力成事。"
    else:
        career = "格局鲜明，宜结合所问之事与用神五行择业。"
    career += f"喜用「{'、'.join(yong_set)}」，可朝其对应行业、方位发展。"

    # 财运
    cai_wx = [w for w in WX_ALL if KE.get(day_wx) == w]
    cai_power = sum(wx_count.get(w, 0) for w in cai_wx)
    if level in ("极旺", "偏旺"):
        if cai_power >= 1.5:
            money = "身旺能担财，财星有根，求财得财、宜主动进取；比劫旺者防分财，合同宜明。"
        else:
            money = "身旺而财星偏弱，需大运流年引动财地方可得财，宜稳健积累。"
    elif level in ("极弱", "偏弱"):
        if cai_power >= 1.5:
            money = "财旺身弱，财多反累，求财宜稳不宜冒，小富即安、忌大投入；逢印比运助身方可任财。"
        else:
            money = "身弱财亦弱，财运平淡，宜以专业能力（食伤）生财，忌投机。"
    else:
        money = "中和之命，财运随运而转，顺势理财、不疾不徐。"
    if any(w in yong_set for w in cai_wx):
        money += "用神含财，财运为先天所喜，得运更易丰。"

    # 婚姻
    if gender == "男":
        spouse_star = "正财（妻星）"
        spouse_wx = cai_wx
    else:
        spouse_star = "正官（夫星）"
        spouse_wx = [w for w in WX_ALL if KE.get(w) == day_wx]
    # 夫妻宫（日支）十神：以日支本气藏干论
    day_zhi_ben = DIZHI_CANG_GAN.get(day_zhi, ("", None, None))[0]
    day_zhi_shen = _ten_god_name(day_gan, day_zhi_ben) if day_zhi_ben else ""
    if day_zhi_shen in ("正财", "正官", "正印"):
        marry = f"日支（夫妻宫）坐{day_zhi_shen}，宫位得正，婚姻基础尚稳。"
    elif day_zhi_shen in ("比肩", "劫财", "伤官"):
        marry = f"日支坐{day_zhi_shen}，夫妻宫见争竞/挑剔之象，相处宜多包容沟通。"
    elif day_zhi_shen in ("七杀", "偏财", "偏印"):
        marry = f"日支坐{day_zhi_shen}，配偶有个性，关系需磨合。"
    else:
        marry = f"日支坐{day_zhi_shen}，夫妻宫平顺。"
    spouse_power = sum(wx_count.get(w, 0) for w in spouse_wx)
    if spouse_power >= 1.0:
        marry += f"{spouse_star}有力，异性缘佳、婚缘可成。"
    else:
        marry += f"{spouse_star}偏弱，宜待大运流年引动婚缘。"
    if "冲" in _yun_chong_day(day_zhi, pillars):
        marry += "日支逢冲，婚恋易有波折变动。"

    # 健康
    weak = min(wx_count, key=lambda k: wx_count[k])
    strong = max(wx_count, key=lambda k: wx_count[k])
    health = f"{WX_HEALTH.get(weak, '')}；{WX_HEALTH_STRONG.get(strong, '')}。"
    health += "凡事适度、起居有常，防病胜于治病。"

    return {
        "结论": char_out,
        "性格": char,
        "事业": career,
        "财运": money,
        "婚姻": marry,
        "健康": health,
    }


def _yun_chong_day(day_zhi: str, pillars: _Dict[str, str]) -> str:
    for pos in ("year", "month", "hour"):
        if check_chong(day_zhi, pillars[pos][1:]):
            return f"冲{pos}柱"
    return ""


# ============================================================
# 主引擎类
# ============================================================
class BaziEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "bazi"

    @property
    def name(self) -> str:
        return "四柱八字"

    @property
    def priority(self) -> str:
        return "P0"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {"name": "year", "type": "int", "required": True, "label": "出生年", "description": "出生年"},
                {"name": "month", "type": "int", "required": True, "label": "出生月", "description": "出生月"},
                {"name": "day", "type": "int", "required": True, "label": "出生日", "description": "出生日"},
                {"name": "hour", "type": "int", "required": True, "label": "出生时(0-23)", "description": "出生时(24小时制)"},
                {"name": "calendar_type", "type": "enum", "required": False,
                 "options": ["solar", "lunar"], "default": "solar",
                 "label": "历法类型", "options_labels": {"solar": "公历", "lunar": "农历"},
                 "description": "出生日期所用历法，公历或农历"},
                {"name": "gender", "type": "enum", "required": True, "options": ["male", "female"],
                 "label": "性别", "options_labels": {"male": "男", "female": "女"}, "description": "性别"},
                {"name": "name", "type": "str", "required": False,
                 "label": "姓名", "description": "请输入姓名"},
                {"name": "birth_place", "type": "str", "required": False,
                 "label": "出生地（选填）", "description": "出生地（选填，真太阳时校正）"},
            ]
        }

    # ---------------- cast ----------------
    def cast(self, input_data: EngineInput) -> EngineResult:
        """排四柱 + 藏干 + 十神 + 旺衰 + 大运 + 流年"""
        data = input_data.data
        year = int(data.get("year", 2026))
        month = int(data.get("month", 1))
        day = int(data.get("day", 1))
        hour = int(data.get("hour", 12))
        minute = int(data.get("minute", 0))
        gender = data.get("gender", "male")
        qt = (data.get("question_type") or input_data.question_type or "").strip()

        # 农历转公历（如输入为农历）
        if data.get("calendar_type") == "lunar":
            from zhouyi.foundation.calendar_engine.converter import lunar_to_solar
            try:
                solar = lunar_to_solar(year, month, day)
                year, month, day = solar.year, solar.month, solar.day
            except Exception:
                pass

        # 1. 四柱 + 生肖
        pillars = get_four_pillars(year, month, day, hour, minute)
        dt_birth = datetime(year, month, day, hour, minute)
        animal = get_shengxiao(year, dt_birth)

        # 2. 日主
        day_gan = pillars["day"][:1]
        day_zhi = pillars["day"][1:]
        day_wx = TIAN_GAN_WUXING.get(day_gan, "")

        # 3. 藏干（本中余气）
        cang_gan_map = {pos: _cang_gan(pillars[pos][1:]) for pos in ("year", "month", "day", "hour")}

        # 4. 十神（四干 + 藏干）
        shishen: _Dict[str, str] = {}
        for pos in ("year", "month", "day", "hour"):
            gan = pillars[pos][:1]
            shishen[f"{pos}_gan"] = _ten_god_name(day_gan, gan) if pos != "day" else "日主"
            # 藏干十神
            for level in ("本气", "中气", "余气"):
                for i, cg in enumerate(cang_gan_map[pos][level]):
                    shishen[f"{pos}_zhi_{level}_{i}"] = _ten_god_name(day_gan, cg)

        # 5. 五行统计（含藏干权重）
        wx_count = {"金": 0.0, "木": 0.0, "水": 0.0, "火": 0.0, "土": 0.0}
        for pos in ("year", "month", "day", "hour"):
            # 天干 1.0
            gan = pillars[pos][:1]
            w = TIAN_GAN_WUXING.get(gan, "")
            if w in wx_count: wx_count[w] += 1.0
            # 藏干 0.6/0.3/0.1
            for level, weight in (("本气", 0.6), ("中气", 0.3), ("余气", 0.1)):
                for cg in cang_gan_map[pos][level]:
                    w = TIAN_GAN_WUXING.get(cg, "")
                    if w in wx_count: wx_count[w] += weight
        wx_count_int = {k: round(v, 2) for k, v in wx_count.items()}
        # 最多/最少
        sorted_wx = sorted(wx_count.items(), key=lambda x: -x[1])
        wx_most = [k for k, v in sorted_wx if round(v, 1) == round(sorted_wx[0][1], 1)]
        wx_least = [k for k, v in sorted_wx if round(v, 1) == round(sorted_wx[-1][1], 1)]

        # 6. 日主旺衰
        wangshuai = _wang_shuai(day_gan, pillars)

        # 7. 起运 + 大运 + 流年
        dayun_data = _calc_start_age_and_dayun(
            pillars, gender, year, month, day, hour, minute,
        )

        # 8. 纳音
        nayin = {pos: get_nayin(pillars[pos]) for pos in ("year", "month", "day", "hour")}

        # 9. 空亡（基于日柱旬首）
        kong_wang = get_kong_wang(pillars["day"])

        # 10. 合冲刑害（天干五合、地支六合/三合/六冲/三会/相害）
        he_chong = self._calc_relations(pillars)

        # 11. 格局
        pattern = _determine_pattern(pillars, day_gan)

        # 11.5 调候用神 / 十神六亲 / 胎元命宫身宫
        tiaohuo = _calc_tiaohuo(pillars["month"][1:], day_gan)
        liuqin = _calc_liuqin(pillars, day_gan)
        extra_pillars = _calc_extra_pillars(pillars, pillars["year"][:1], pillars["hour"][1:])
        # 综合论断所需集合
        yong_set = list(dict.fromkeys(
            [wangshuai.get("yong", ""), wangshuai.get("xi", ""), wangshuai.get("xian", "")]
        ))
        yong_set = [w for w in yong_set if w]
        ji_set = list(dict.fromkeys([wangshuai.get("ji", ""), wangshuai.get("chou", "")]))
        ji_set = [w for w in ji_set if w]
        gender_cn = "男" if gender == "male" else "女"
        summary = _synthesize(
            pillars, day_gan, day_zhi, day_wx, wangshuai["level"],
            pattern["pattern_name"], wx_count_int, yong_set, ji_set, gender_cn,
        )

        # 12. 节气信息
        current_term = get_current_term(dt_birth)
        term_name = current_term.name if current_term else None

        # 13. 公历转农历展示
        try:
            lunar = solar_to_lunar(year, month, day)
            lunar_str = f"{lunar.year}年{lunar.month}月{lunar.day}日"
        except Exception:
            lunar_str = ""

        birth_info = {
            "solar": f"{year}年{month}月{day}日 {hour:02d}:{minute:02d}",
            "lunar": lunar_str,
            "term": term_name,
            "gender": "男" if gender == "male" else "女",
            "birth_place": data.get("birth_place", "") or "",
            "name": data.get("name", "") or "",
        }

        # 14. 长生十二宫（星运 / 自坐）
        life_stages: _Dict[str, _Dict[str, str]] = {}
        for pos in ("year", "month", "day", "hour"):
            zhi = pillars[pos][1:]
            stem = pillars[pos][:1]
            life_stages[pos] = {
                "xingyun": _twelve_stage(day_gan, zhi),   # 日主在该支的十二长生
                "zizuo": _twelve_stage(stem, zhi),        # 本柱天干自坐
            }

        # 15. 神煞（四柱）
        year_zhi = pillars["year"][1:]
        shensha: _Dict[str, _List[str]] = {
            pos: _shensha_list(pillars[pos][:1], pillars[pos][1:], day_gan, year_zhi, day_zhi)
            for pos in ("year", "month", "day", "hour")
        }

        # 16. 大运 / 流年 扩展（十神 + 星运 + 神煞 + 吉凶）
        for dy in dayun_data.get("dayun", []):
            dz = dy["ganzhi"][1:]
            dy["ten_god"] = _ten_god_name(day_gan, dy["ganzhi"][:1])
            dy["life_stage"] = _twelve_stage(day_gan, dz)
            dy["shensha"] = _shensha_list(dy["ganzhi"][:1], dz, day_gan, year_zhi, day_zhi)
            dy["level"] = _yun_level(dy["ganzhi"], day_gan, yong_set, ji_set, pillars)["level"]
            dy["level_reason"] = _yun_level(dy["ganzhi"], day_gan, yong_set, ji_set, pillars)["reason"]
        for ln in dayun_data.get("liunian", []):
            lz = ln["ganzhi"][1:]
            ln["ten_god"] = _ten_god_name(day_gan, ln["ganzhi"][:1])
            ln["life_stage"] = _twelve_stage(day_gan, lz)
            ln["shensha"] = _shensha_list(ln["ganzhi"][:1], lz, day_gan, year_zhi, day_zhi)
            ln["level"] = _yun_level(ln["ganzhi"], day_gan, yong_set, ji_set, pillars)["level"]
            ln["level_reason"] = _yun_level(ln["ganzhi"], day_gan, yong_set, ji_set, pillars)["reason"]

        # 17. 流月（当前流年所在公历年的 12 个月）
        liuyue_list: _List[_Dict[str, object]] = []
        cur_year = datetime.now().year
        cur_year_gan = get_year_ganzhi(cur_year)[:1]
        try:
            for m in range(1, 13):
                mg = _month_ganzhi(cur_year_gan, m)
                liuyue_list.append({
                    "month_idx": m,
                    "ganzhi": mg,
                    "ten_god": _ten_god_name(day_gan, mg[:1]),
                    "life_stage": _twelve_stage(day_gan, mg[1:]),
                    "shensha": _shensha_list(mg[:1], mg[1:], day_gan, year_zhi, day_zhi),
                })
        except Exception:
            liuyue_list = []

        raw = {
            "pillars": pillars,
            "animal": animal,
            "day_gan": day_gan, "day_zhi": day_zhi,
            "cang_gan": cang_gan_map,
            "shishen": shishen,
            "wx_count": wx_count_int,
            "wx_most": wx_most, "wx_least": wx_least,
            "wangshuai": wangshuai,
            "dayun": dayun_data,
            "nayin": nayin,
            "kong_wang": kong_wang,
            "he_chong": he_chong,
            "pattern": pattern,
            "life_stages": life_stages,
            "shensha": shensha,
            "liuyue": liuyue_list,
            "tiaohuo": tiaohuo,
            "liuqin": liuqin,
            "extra_pillars": extra_pillars,
            "summary": summary,
            "birth_info": birth_info,
            "question_type": qt,
        }

        return EngineResult(
            engine_id=self.id,
            raw_data=raw,
            chart_data={
                "type": "bazi_table",
                "pillars": pillars,
                "cang_gan": cang_gan_map,
                "shishen": shishen,
                "life_stages": life_stages,
                "shensha": shensha,
                "liuyue": liuyue_list,
                "tiaohuo": tiaohuo,
                "liuqin": liuqin,
                "extra_pillars": extra_pillars,
                "summary": summary,
                "dayun": dayun_data.get("dayun", []),
                "liunian": dayun_data.get("liunian", []),
                "animal": animal,
            },
        )

    def _calc_relations(self, pillars: _Dict[str, str]) -> _Dict[str, _List[_Dict[str, object]]]:
        """天干合、地支六合/三合/六冲/三会/相害"""
        result: _Dict[str, _List[_Dict[str, object]]] = {
            "gan_he": [],
            "zhi_liu_he": [],
            "zhi_san_he": [],
            "zhi_liu_chong": [],
            "zhi_hui_ju": [],
            "zhi_hai": [],
        }
        # 天干两两（年/月/日/时）
        gans = [(pos, pillars[pos][:1]) for pos in ("year", "month", "day", "hour")]
        for i in range(len(gans)):
            for j in range(i + 1, len(gans)):
                (pa, ga), (pb, gb) = gans[i], gans[j]
                he = check_gan_he(ga, gb)
                if he:
                    result["gan_he"].append({"a": pa, "b": pb, "gan_a": ga, "gan_b": gb, "hua_wx": he})

        # 地支两两
        zhis = [(pos, pillars[pos][1:]) for pos in ("year", "month", "day", "hour")]
        for i in range(len(zhis)):
            for j in range(i + 1, len(zhis)):
                (pa, za), (pb, zb) = zhis[i], zhis[j]
                h = check_liu_he(za, zb)
                if h:
                    result["zhi_liu_he"].append({"a": pa, "b": pb, "zhi_a": za, "zhi_b": zb, "hua_wx": h})
                if check_chong(za, zb):
                    result["zhi_liu_chong"].append({"a": pa, "b": pb, "zhi_a": za, "zhi_b": zb})
                if check_hai(za, zb):
                    result["zhi_hai"].append({"a": pa, "b": pb, "zhi_a": za, "zhi_b": zb})

        # 地支三合 / 三会（三三元组）
        from itertools import combinations
        for (pa, za), (pb, zb), (pc, zc) in combinations(zhis, 3):
            sh = check_san_he(za, zb, zc)
            if sh:
                result["zhi_san_he"].append({"pos": [pa, pb, pc], "zhi": [za, zb, zc], "hua_wx": sh})
            hj = check_hui_ju(za, zb, zc)
            if hj:
                result["zhi_hui_ju"].append({"pos": [pa, pb, pc], "zhi": [za, zb, zc], "hua_wx": hj})
        return result

    # ---------------- analyze ----------------
    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data
        pillars = d["pillars"]
        day_gan = d["day_gan"]
        day_zhi = d["day_zhi"]
        day_wx = TIAN_GAN_WUXING.get(day_gan, "")

        # ---- professional 排盘文本 ----
        prof: _List[str] = []
        prof.append(
            f"【命盘】{d['birth_info']['gender']}命  生肖属{d['animal']}  "
            f"公历{d['birth_info']['solar']}"
            + (f"（农历{d['birth_info']['lunar']}）" if d['birth_info']['lunar'] else "")
        )
        prof.append(f"【节气】出生于「{d['birth_info'].get('term','?')}」之后")

        # 四柱表（年/月/日/时：天干 + 地支 + 藏干三本中余 + 十神）
        pos_label = {"year": "年柱", "month": "月柱", "day": "日柱（日主）", "hour": "时柱"}
        shishen = d["shishen"]
        cg = d["cang_gan"]
        prof.append("")
        prof.append("┌──────┬────┬────────────┬────────────┐")
        prof.append("│ 四柱 │ 干支 │ 藏干（本中余）│ 十神（干/藏）│")
        prof.append("├──────┼────┼────────────┼────────────┤")
        for pos in ("year", "month", "day", "hour"):
            p = pos_label[pos]
            gz = pillars[pos]
            ben = cg[pos]["本气"][0] if cg[pos]["本气"] else "　"
            zhong = cg[pos]["中气"][0] if cg[pos]["中气"] else "　"
            yu = cg[pos]["余气"][0] if cg[pos]["余气"] else "　"
            cg_str = f"{ben}/{zhong}/{yu}"
            # 十神：天干十神 + 本中气十神
            gan_shen = shishen.get(f"{pos}_gan", "")
            ben_shen = shishen.get(f"{pos}_zhi_本气_0", "")
            zhong_shen = shishen.get(f"{pos}_zhi_中气_0", "　") if zhong != "　" else "　"
            yu_shen = shishen.get(f"{pos}_zhi_余气_0", "　") if yu != "　" else "　"
            shen_str = f"{gan_shen}/{ben_shen}/{zhong_shen}/{yu_shen}"
            prof.append(f"│ {p:<6}│ {gz:<4}│ {cg_str:<10}│ {shen_str:<10}│")
        prof.append("└──────┴────┴────────────┴────────────┘")

        # 纳音
        nayin = d["nayin"]
        prof.append(
            f"【纳音】年柱「{nayin['year']}」 月柱「{nayin['month']}」 "
            f"日柱「{nayin['day']}」 时柱「{nayin['hour']}」"
        )
        # 空亡
        prof.append(f"【空亡】日旬空亡：{d['kong_wang'][0]}、{d['kong_wang'][1]}")

        # 合冲刑害
        hc = d["he_chong"]
        if hc["gan_he"]:
            items = "；".join(
                f"{x['a']}{x['gan_a']}合{x['b']}{x['gan_b']}化{x['hua_wx']}" for x in hc["gan_he"]
            )
            prof.append(f"【天干五合】{items}")
        if hc["zhi_liu_he"]:
            items = "；".join(
                f"{x['a']}{x['zhi_a']}合{x['b']}{x['zhi_b']}化{x['hua_wx']}" for x in hc["zhi_liu_he"]
            )
            prof.append(f"【地支六合】{items}")
        if hc["zhi_san_he"]:
            items = "；".join(
                f"{'、'.join(x['pos'])}（{'、'.join(x['zhi'])}）三合化{x['hua_wx']}" for x in hc["zhi_san_he"]
            )
            prof.append(f"【地支三合】{items}")
        if hc["zhi_hui_ju"]:
            items = "；".join(
                f"{'、'.join(x['pos'])}（{'、'.join(x['zhi'])}）会{x['hua_wx']}方" for x in hc["zhi_hui_ju"]
            )
            prof.append(f"【地支三会】{items}")
        if hc["zhi_liu_chong"]:
            items = "；".join(
                f"{x['a']}{x['zhi_a']}冲{x['b']}{x['zhi_b']}" for x in hc["zhi_liu_chong"]
            )
            prof.append(f"【地支六冲】⚠️ {items}")
        if hc["zhi_hai"]:
            items = "；".join(
                f"{x['a']}{x['zhi_a']}害{x['b']}{x['zhi_b']}" for x in hc["zhi_hai"]
            )
            prof.append(f"【地支相害】{items}")

        # 五行统计（含藏干权重）
        wc = d["wx_count"]
        prof.append(
            f"【五行力量】金{wc['金']:.2f} 木{wc['木']:.2f} 水{wc['水']:.2f} 火{wc['火']:.2f} 土{wc['土']:.2f}  "
            f"最多:{','.join(d['wx_most'])} 最少:{','.join(d['wx_least'])}"
        )

        # 旺衰 + 格局
        ws = d["wangshuai"]
        prof.append(
            f"【日主旺衰】{day_gan}日主（{day_wx}） "
            f"令分{ws['ling']}+地分{ws['di']}+势分{ws['shi']}={ws['total']} → {ws['level']}"
        )
        pat = d["pattern"]
        prof.append(
            f"【格局】{pat['pattern_name']}（{pat['pattern_type']}）。理由：{pat['reason']}"
        )
        # 喜忌
        yong = ws.get("yong_shen", [])
        ji = ws.get("ji_shen", [])
        if yong: prof.append(f"【喜用】{'、'.join(yong)}")
        if ji:   prof.append(f"【忌仇】{'、'.join(ji)}")

        # 大运 + 起运
        du = d["dayun"]
        prof.append(
            f"【起运】{du['gender_str'] if False else ('阳男阴女顺排' if du['forward'] else '阴男阳女逆排')}，"
            f"出生日距{(du['next_term'] if du['forward'] else du['prev_term'])}"
            f"（{du['next_term_dt'] if du['forward'] else du['prev_term_dt']}）差 {du['delta_days']} 日"
            f" → 3日=1岁，约 {du['start_age']} 岁起运"
        )
        prof.append("【大运 8 步】")
        for dy in du["dayun"]:
            prof.append(
                f"   {dy['step']}. {dy['ganzhi']}（{dy['wuxing'][0]}/{dy['wuxing'][1]}）"
                f"  {dy['start_age']}~{dy['end_age']} 岁"
            )

        # 流年
        prof.append("【近 10 年流年】")
        for ln in du["liunian"]:
            prof.append(f"   {ln['year']} {ln['ganzhi']}（{ln['wuxing'][0]}/{ln['wuxing'][1]}）")

        professional = "\n".join(prof)

        # ---- popular 通俗解读 ----
        pop: _List[str] = []
        level = ws["level"]
        # 总括
        pop.append(
            f"【总体画像】日主为「{day_gan}{day_zhi}」（{day_wx}），属 {d['animal']}。"
            f"命局整体呈「{level}」之势。"
        )
        pop.append(
            f"  - 月令判断（占先天 4 成）：令分 {ws['ling']}/40，"
            + ("得令、先天有根基" if ws['ling'] >= 30
               else ("有气、根基尚可" if ws['ling'] >= 15
                     else "失令、先天不足"))
        )
        pop.append(
            f"  - 地支藏助（占地支 3 成）：地分 {ws['di']}/30，"
            + ("地支助身有力" if ws['di'] >= 20 else ("地支有微助" if ws['di'] >= 10 else "地支无助"))
        )
        pop.append(
            f"  - 天干势助（占天干 3 成）：势分 {ws['shi']}/30，"
            + ("天干比印多、扶身有力" if ws['shi'] >= 20 else ("天干助力平平" if ws['shi'] >= 12 else "天干克泄耗多"))
        )

        # 格局白话
        pname = pat["pattern_name"]
        if "官" in pname:
            pop.append(f"【格局定性 · {pname}】以「官星」为用，主事业、权柄、名誉；宜求正职、公职、管理岗，利升迁。")
        elif "印" in pname or "枭" in pname:
            pop.append(f"【格局定性 · {pname}】以「印星」为用，主学问、文书、长辈庇荫；利读书考试、进修、文化教育行业。")
        elif "财" in pname or "偏财" in pname:
            pop.append(f"【格局定性 · {pname}】以「财星」为用，主财富、经营、实业；利经商、投资、财务金融。")
        elif "食" in pname or "伤" in pname:
            pop.append(f"【格局定性 · {pname}】以「食伤」为用，主才华、表达、创造；利技术、艺术、教育、自由职业或创业。")
        elif "比" in pname or "劫" in pname or "禄" in pname:
            pop.append(f"【格局定性 · {pname}】比劫成格，主独立自主、朋友助力；利合伙、合作、团队打拼，但需防财被分夺。")
        else:
            pop.append(f"【格局定性 · {pname}】命局有鲜明风格，宜结合具体问事进一步定位。")

        # 五行多缺白话
        wx_most = ",".join(d["wx_most"])
        wx_least = ",".join(d["wx_least"])
        pop.append(f"【五行多缺】命局中「{wx_most}」偏旺，「{wx_least}」偏弱。"
                   "日常可按五行喜忌调整：喜用之五行宜多接触（颜色、方位、行业、饰品），忌仇之五行宜少避。")

        if yong:
            pop.append(f"【喜用五行（吉）】{'、'.join(yong)}。")
            color_map = {"金": "白、银、米白，西方，金属珠宝、金融法律",
                         "木": "青绿、蓝，东方，木/竹/藤，文化教育",
                         "水": "黑、蓝灰，北方，水/航运/贸易/信息",
                         "火": "红、紫、橙，南方，火/电/餐饮/文化",
                         "土": "黄、棕，中央，土地/房产/农牧"}
            yong_info = "；".join(f"{w} → {color_map.get(w, '')}" for w in yong if w in color_map)
            if yong_info: pop.append(f"  · 喜用落地参考：{yong_info}")
        if ji:
            pop.append(f"【忌仇五行（避）】{'、'.join(ji)}。相关环境、行业、行事风格宜适度回避。")

        # 合冲解读
        pop.append("【合冲要点】")
        if not any(hc[k] for k in ("gan_he","zhi_liu_he","zhi_san_he","zhi_hui_ju")) and not any(hc[k] for k in ("zhi_liu_chong","zhi_hai")):
            pop.append("  · 合冲较少，命局以稳定为底色，适合稳步发展。")
        else:
            if hc["zhi_liu_chong"]:
                pop.append(f"  · 地支六冲 ×{len(hc['zhi_liu_chong'])}：人生节奏起伏较大，逢冲则动（动则变、变则通），宜主动调节心性与步伐。")
            if hc["gan_he"] or hc["zhi_liu_he"]:
                pop.append(f"  · 天干/地支有合，人缘、协作力佳；凡事善用贵人，不宜单打独斗。")
            if hc["zhi_san_he"]:
                pop.append("  · 地支三合：格局易得三合之气，有凝聚力，多助力。")
            if hc["zhi_hui_ju"]:
                pop.append("  · 地支三会：某五行势力集中，该方面能量尤强（利弊皆显）。")
            if hc["zhi_hai"]:
                pop.append("  · 地支相害：多主暗地纠缠、口舌是非，谨言慎行可化解大半。")

        # 喜忌问答分类
        qt = d.get("question_type", "") or ""
        if qt:
            pop.append(self._question_advice_bazi(qt, ws, yong, ji, pillars, d["dayun"]["dayun"][0]))

        # 大运首步提示
        du2 = d["dayun"]["dayun"][0]
        pop.append(f"【第一步大运】{du2['ganzhi']}（{du2['wuxing'][0]}/{du2['wuxing'][1]}）"
                   f" {du2['start_age']}~{du2['end_age']} 岁：此运奠定早年人生基调，影响深远。")

        popular = "\n".join(pop)

        # ---- educational 教学解析 ----
        edu: _List[str] = []
        edu.append(
            f"【四柱基础知识】四柱八字以日干为「日主」（命主自身），"
            f"年柱祖辈、月柱父母兄弟、日柱夫妻、时柱子息。"
            f"本案日主为「{day_gan}{day_zhi}」（{day_wx}），日干决定十神。"
        )
        edu.append(
            "【十神定位法】\n"
            "  · 同我（五行同）→ 比肩/劫财（阴阳同=比肩，异=劫）— 兄弟、朋友、同辈\n"
            "  · 生我 → 正印/偏印（枭神）— 父母、长辈、文书、学业、贵人\n"
            "  · 我生 → 食神/伤官 — 子女、才华、表达、创造、财源\n"
            "  · 我克 → 正财/偏财 — 妻子、财运、实业、经营\n"
            "  · 克我 → 正官/七杀 — 丈夫、事业、权柄、压力、约束\n"
            "  · （本案十神表见 professional 排盘表右侧）"
        )
        edu.append(
            "【日主旺衰三要素 · 教学详解】\n"
            f"  ① 得令（占 40 分）：看月支本气与日主的生克。本案令分 {ws['ling']}/40。\n"
            f"  ② 得地（占 30 分）：看四支藏干中生日主或同日主五行的权重。本案地分 {ws['di']}/30。\n"
            f"  ③ 得势（占 30 分）：看四干（年/月/时干）生日主或比劫生日主的数量。本案势分 {ws['shi']}/30。\n"
            f"  三者合计 {ws['total']} → 定性为「{ws['level']}」。"
        )
        edu.append(
            f"【取格原则】传统子平法：先看月支藏干是否透于年/月/时干，"
            f"透干则以此十神立格；若不透则以月令本气与日主关系立格。\n"
            f"  本案：{pat['reason']} → {pat['pattern_name']}（{pat['pattern_type']}）"
        )
        edu.append(
            "【用神喜忌原则】\n"
            "  · 身旺 → 喜克、泄、耗（官杀、食伤、财星），忌生、助（印、比劫）\n"
            "  · 身弱 → 喜生、助（印、比劫），忌克、泄、耗\n"
            "  · 中和 → 取流通（看月令与格局），一般先印后财"
        )
        if yong:
            edu.append(f"  本案喜用：{'、'.join(yong)}")
        if ji:
            edu.append(f"  本案忌仇：{'、'.join(ji)}")
        edu.append(
            "【大运流年 · 教学要点】\n"
            "  · 起运精算：阳年男、阴年女顺排；阴年男、阳年女逆排。"
            f"本案「{'阳男阴女顺' if du['forward'] else '阴男阳女逆'}」，"
            f"以出生时间与相邻节气时差换算（3日=1岁），约 {du['start_age']} 岁起运。\n"
            "  · 每步大运管十年吉凶（以大运干支与命局原局五行生克论）；流年细化每年变化。"
        )
        edu.append(
            "【合冲刑害 · 教学口诀】\n"
            "  · 天干五合：甲己合土、乙庚合金、丙辛合水、丁壬合木、戊癸合火\n"
            "  · 地支六合：子丑合土、寅亥合木、卯戌合火、辰酉合金、巳申合水、午未合土\n"
            "  · 地支三合局：申子辰合水 / 亥卯未合木 / 寅午戌合火 / 巳酉丑合金\n"
            "  · 三会局：寅卯辰东方木、巳午未南方火、申酉戌西方金、亥子丑北方水\n"
            "  · 地支六冲：子午冲、丑未冲、寅申冲、卯酉冲、辰戌冲、巳亥冲\n"
            "  · （关系强弱：三会 > 三合 > 六合 > 天干五合；冲 > 害）"
        )
        edu.append(
            "【空亡 · 教学】以日柱旬首取空亡（甲子旬戌亥空、甲戌旬申酉空…）。"
            "空亡之位多主该方面（六亲或事类）虚实难定、易成易散，若落空之神为忌反吉、为用反凶。"
            f" 本案日旬空亡：{d['kong_wang'][0]}、{d['kong_wang'][1]}。"
        )

        educational = "\n".join(edu)

        # ---- details 结构化 ----
        details = {
            # 基本
            "pillars": pillars,
            "animal": d["animal"],
            "day_gan": day_gan, "day_zhi": day_zhi, "day_wx": day_wx,
            # 藏干 + 十神
            "cang_gan": d["cang_gan"],
            "shishen": d["shishen"],
            # 五行
            "wx_count": d["wx_count"],
            "wx_most": d["wx_most"],
            "wx_least": d["wx_least"],
            # 旺衰 + 格局 + 喜忌
            "wangshuai": d["wangshuai"],
            "pattern": d["pattern"],
            "yong_shen": d["wangshuai"].get("yong_shen", []),
            "ji_shen": d["wangshuai"].get("ji_shen", []),
            "yong_detail": {
                "yong": d["wangshuai"].get("yong", ""),
                "xi": d["wangshuai"].get("xi", ""),
                "xian": d["wangshuai"].get("xian", ""),
                "ji": d["wangshuai"].get("ji", ""),
                "chou": d["wangshuai"].get("chou", ""),
                "reason": d["wangshuai"].get("yong_reason", ""),
            },
            "tiaohuo": d.get("tiaohuo", {}),
            "liuqin": d.get("liuqin", []),
            "extra_pillars": d.get("extra_pillars", {}),
            "summary": d.get("summary", {}),
            # 纳音 + 空亡 + 合冲
            "nayin": d["nayin"],
            "kong_wang": d["kong_wang"],
            "he_chong": d["he_chong"],
            # 大运 + 流年
            "forward": du["forward"],
            "delta_days": du["delta_days"],
            "start_age": du["start_age"],
            "dayun": du["dayun"],
            "liunian": du["liunian"],
            "liuyue": d.get("liuyue", []),
            "life_stages": d.get("life_stages", {}),
            "shensha": d.get("shensha", {}),
            # 出生信息
            "birth_info": d["birth_info"],
        }

        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

    def _question_advice_bazi(self, qt, ws, yong, ji, pillars, first_dayun) -> str:
        level = ws["level"]
        # 先粗判
        if level in ("极旺", "偏旺"):
            if qt == "事业":
                line = "身旺任财官，利主动进取、开拓局面；但需防才大气傲，收敛低调更久长。"
            elif qt == "财运":
                line = "身旺能担财，求财得财之象；然比劫旺者防分财，宜独自经营或合同明晰。"
            elif qt == "婚恋":
                line = "身旺主见强，感情中宜柔不宜刚；遇旺身之运需防矛盾冲突。"
            elif qt == "学业":
                line = "身旺精力充沛，学习能力强；若官印有气，利升学进修。"
            elif qt == "健康":
                line = "身旺体质整体健壮；但亢则易满，饮食作息宜平衡，勿过用。"
            else:
                line = "身旺可担事，宜顺势布局；但满招损，谦受益。"
        elif level in ("极弱", "偏弱"):
            if qt == "事业":
                line = "身弱宜附骥，以平台、合作为主；不宜单打独斗、独挑大梁。"
            elif qt == "财运":
                line = "身弱财多反为累，求财宜稳不宜急；小富即安，忌大投入。"
            elif qt == "婚恋":
                line = "身弱情场易被动、易患得患失；先修己身、自立自强，则良缘自至。"
            elif qt == "学业":
                line = "身弱易疲劳、注意力难持久，宜分段学习、辅以调养；印运佳时进步明显。"
            elif qt == "健康":
                line = "身弱体质偏虚，防病胜于治病；宜重视睡眠、脾胃、免疫系统。"
            else:
                line = "身弱宜守宜稳，借力（贵人、平台、印比之年运）为上。"
        else:
            line = "中和之命，宜看时运；顺势而为，不刚不柔，进退有度。"
        yong_str = f"  · 行事取喜用：{'、'.join(yong)}，调方位/颜色/行业以助命。" if yong else ""
        return f"【{qt}·命理建议】{line}{yong_str}"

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

        # sections 结构化（8-10 节）
        sections: _List[dict] = []
        bi = d.get("birth_info", {})
        # 1. 基本信息
        items = [
            f"性别：{bi.get('gender','')}   生肖：{d.get('animal','')}",
            f"公历：{bi.get('solar','')}",
            f"农历：{bi.get('lunar','')}" if bi.get("lunar") else "",
            f"节气：{bi.get('term','')}" if bi.get("term") else "",
        ]
        sections.append({"title": "基本信息", "content": "\n".join(x for x in items if x)})

        # 1.5 一句话结论
        sm = d.get("summary", {})
        if sm.get("结论"):
            sections.append({"title": "命局总断", "content": sm["结论"]})

        # 2. 四柱命盘（简表）
        pillars = d.get("pillars", {})
        pos_cn = {"year":"年柱","month":"月柱","day":"日柱","hour":"时柱"}
        pan = []
        pan.append("│  │ 年 │ 月 │ 日 │ 时 │")
        pan.append("│干│ " + " │ ".join([pillars.get(p, "??")[:1] for p in ("year","month","day","hour")]) + " │")
        pan.append("│支│ " + " │ ".join([pillars.get(p, "??")[1:] for p in ("year","month","day","hour")]) + " │")
        sections.append({"title": "四柱命盘", "content": "\n".join(pan)})

        # 3. 日主旺衰
        ws = d.get("wangshuai", {})
        sections.append({
            "title": "日主旺衰",
            "content":
                f"日主 {d.get('day_gan','')}{d.get('day_zhi','')}（{d.get('day_wx','')}）\n"
                f"令分 {ws.get('ling','?')}/40 · 地分 {ws.get('di','?')}/30 · 势分 {ws.get('shi','?')}/30\n"
                f"总分 {ws.get('total','?')} → 定性「{ws.get('level','?')}」"
        })

        # 4. 五行 + 喜用忌（含调候、五级用神、理由）
        wc = d.get("wx_count", {})
        yong = d.get("yong_shen", [])
        ji = d.get("ji_shen", [])
        yd = d.get("yong_detail", {})
        th = d.get("tiaohuo", {})
        wuxing_line = (
            f"金{wc.get('金',0):.2f} 木{wc.get('木',0):.2f} 水{wc.get('水',0):.2f} "
            f"火{wc.get('火',0):.2f} 土{wc.get('土',0):.2f}\n"
            f"最旺：{'、'.join(d.get('wx_most',[]))}   最弱：{'、'.join(d.get('wx_least',[]))}"
        )
        lvl_line = (
            f"五级用神：用神「{yd.get('yong','—')}」  喜神「{yd.get('xi','—')}」  "
            f"闲神「{yd.get('xian','—')}」  忌神「{yd.get('ji','—')}」  仇神「{yd.get('chou','—')}」"
        )
        reason_line = yd.get("reason", "")
        tiaohuo_line = f"调候用神：「{th.get('shen','—')}」——{th.get('reason','')}" if th.get("shen") else ""
        wuxing_section_content = "\n".join(x for x in [wuxing_line, lvl_line, reason_line, tiaohuo_line] if x)
        sections.append({"title": "五行力量 · 用神喜忌", "content": wuxing_section_content})

        # 5. 格局
        pat = d.get("pattern", {})
        sections.append({
            "title": "格局",
            "content": f"{pat.get('pattern_name','')}（{pat.get('pattern_type','')}）\n{pat.get('reason','')}",
        })

        # 6. 合冲刑害
        hc = d.get("he_chong", {})
        hc_parts = []
        for k, label in (("gan_he","天干五合"),("zhi_liu_he","地支六合"),
                        ("zhi_san_he","地支三合"),("zhi_hui_ju","地支三会"),
                        ("zhi_liu_chong","地支六冲"),("zhi_hai","地支相害")):
            if hc.get(k):
                if k == "gan_he":
                    hc_parts.append(f"{label}：" + "；".join(f"{x['gan_a']}{x['gan_b']}化{x['hua_wx']}" for x in hc[k]))
                elif k in ("zhi_liu_he",):
                    hc_parts.append(f"{label}：" + "；".join(f"{x['zhi_a']}{x['zhi_b']}化{x['hua_wx']}" for x in hc[k]))
                elif k in ("zhi_san_he", "zhi_hui_ju"):
                    hc_parts.append(f"{label}：" + "；".join(f"{'+'.join(x['pos'])} {'+'.join(x['zhi'])}化{x['hua_wx']}" for x in hc[k]))
                else:
                    hc_parts.append(f"{label}：" + "；".join(f"{x['zhi_a']}-{x['zhi_b']}" for x in hc[k]))
        kw = d.get("kong_wang")
        if kw:
            hc_parts.append(f"空亡：{kw[0]}、{kw[1]}（日旬空亡）")
        sections.append({
            "title": "合冲刑害 · 空亡",
            "content": "\n".join(hc_parts) if hc_parts else "命局无明显合冲刑害（以五行旺衰论）",
        })

        # 7. 大运 8 步
        du = d.get("dayun", [])
        if du:
            lines = []
            for dy in du:
                lines.append(
                    f"{dy['step']}. {dy['ganzhi']:<6}（{dy['wuxing'][0]}/{dy['wuxing'][1]}）  "
                    f"{dy['start_age']:>5}~{dy['end_age']:<5} 岁"
                )
            sa = d.get("start_age", "?")
            fwd = "顺排" if d.get("forward", True) else "逆排"
            sections.append({
                "title": f"大运（{fwd} · 约 {sa} 岁起运）",
                "content": "\n".join(lines),
            })

        # 8. 近 10 年流年
        ln = d.get("liunian", [])
        if ln:
            lines = [f"{x['year']} {x['ganzhi']:<6}（{x['wuxing'][0]}/{x['wuxing'][1]}）" for x in ln]
            sections.append({"title": "近 10 年流年", "content": "\n".join(lines)})

        # 8.5 流月（当前年 12 月）
        ly = d.get("liuyue", [])
        if ly:
            lines = [f"{x['month_idx']}月 {x['ganzhi']:<6}" for x in ly]
            sections.append({"title": "流月（当前年）", "content": "\n".join(lines)})

        # 8.6 十二长生（星运 / 自坐）
        ls = d.get("life_stages", {})
        if ls:
            pos_cn = {"year": "年柱", "month": "月柱", "day": "日柱", "hour": "时柱"}
            lines = []
            for pos in ("year", "month", "day", "hour"):
                info = ls.get(pos, {})
                lines.append(f"{pos_cn[pos]}（{pillars.get(pos, '')}）：星运「{info.get('xingyun','')}」 自坐「{info.get('zizuo','')}」")
            sections.append({"title": "十二长生（星运·自坐）", "content": "\n".join(lines)})

        # 8.7 神煞（四柱）
        sh = d.get("shensha", {})
        if sh:
            pos_cn = {"year": "年柱", "month": "月柱", "day": "日柱", "hour": "时柱"}
            lines = []
            for pos in ("year", "month", "day", "hour"):
                items = sh.get(pos, [])
                lines.append(f"{pos_cn[pos]}（{pillars.get(pos, '')}）：{'、'.join(items) if items else '—'}")
            sections.append({"title": "神煞（四柱）", "content": "\n".join(lines)})

        # 8.8 十神六亲
        lq = d.get("liuqin", [])
        if lq:
            lines = []
            for x in lq:
                lines.append(f"{x['pos']} {x['ganzhi']}：{x['shishen']}（{x['liuqin']}）· {x['root']}")
            sections.append({"title": "十神六亲", "content": "\n".join(lines)})

        # 8.9 胎元 / 命宫 / 身宫
        ep = d.get("extra_pillars", {})
        if ep:
            sections.append({
                "title": "胎元 · 命宫 · 身宫",
                "content": f"胎元：{ep.get('taiyuan','—')}（受孕之基）\n"
                           f"命宫：{ep.get('minggong','—')}（先天禀赋·性格根基）\n"
                           f"身宫：{ep.get('shengong','—')}（后天作为·行运所依）",
            })

        # 9. 纳音
        nayin = d.get("nayin", {})
        if nayin:
            sections.append({
                "title": "纳音",
                "content":
                    f"年柱 {nayin.get('year','')}\n月柱 {nayin.get('month','')}\n"
                    f"日柱 {nayin.get('day','')}\n时柱 {nayin.get('hour','')}",
            })

        # 9.5 综合论断（性格/事业/财运/婚姻/健康）
        sm2 = d.get("summary", {})
        if any(sm2.get(k) for k in ("性格", "事业", "财运", "婚姻", "健康")):
            lines = []
            for k in ("性格", "事业", "财运", "婚姻", "健康"):
                if sm2.get(k):
                    lines.append(f"【{k}】{sm2[k]}")
            sections.append({"title": "综合论断", "content": "\n".join(lines)})

        # 10. 权限说明
        if permission_level == "free":
            sections.append({
                "title": "权限说明",
                "content": "（免费层：展示完整专业排盘。升级付费可获「通俗解读（画像·多缺·喜用·合冲·首运·问事建议）」；升级大师/管理员可获「教学解析（四柱/十神/旺衰/格局/取格/大运/合冲/空亡 全教学）」。）",
            })
        elif permission_level == "paid":
            sections.append({
                "title": "权限说明",
                "content": "（付费层：已开启通俗解读。升级大师/管理员可获完整教学解析。）",
            })

        # Title
        dayg = d.get("day_gan", "")
        dayz = d.get("day_zhi", "")
        pil = pillars
        g = bi.get("gender", "")
        title = (
            f"八字命盘 · {g}命 "
            f"{pil.get('year','')}{pil.get('month','')}{pil.get('day','')}{pil.get('hour','')} "
            f"（日主{dayg}{dayz}）"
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
            "type": "bazi_chart",
            "pillars": d.get("pillars", {}),
            "cang_gan": d.get("cang_gan", {}),
            "shishen": d.get("shishen", {}),
            "life_stages": d.get("life_stages", {}),
            "shensha": d.get("shensha", {}),
            "liuyue": d.get("liuyue", []),
            "dayun": (d.get("dayun", {}) or {}).get("dayun", []),
            "liunian": (d.get("dayun", {}) or {}).get("liunian", []),
            "nayin": d.get("nayin", {}),
            "animal": d.get("animal", ""),
            "kong_wang": d.get("kong_wang", ()),
            "summary": d.get("summary", {}),
        }
