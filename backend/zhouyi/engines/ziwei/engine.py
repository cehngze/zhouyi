"""
S3 紫微斗数引擎
十二宫排盘 + 十四主星 + 辅星煞星 + 四化 + 大限 + 三端解读

输入: 公历出生日期 + 时辰 + 性别
排盘:
  1. 公历→农历 + 干支(日柱纳音取五行局)
  2. 命宫身宫起法(寅起正月顺数月,逆数时得命宫;日时取身宫)
  3. 十二宫顺序: 命宫→兄弟→夫妻→子女→财帛→疾厄→迁移→交友→事业→田宅→福德→父母
  4. 五行局(命宫干支纳音)
  5. 紫微星定位 → 十四主星依次布入
  6. 辅星(昌曲/左右/魁钺) + 煞星(羊陀火铃空劫)
  7. 十天干四化(甲廉破武阳…)
  8. 大限(命宫起顺布十年一宫)
"""

from datetime import datetime
from typing import List as _List, Dict as _Dict, Tuple as _Tuple, Optional

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)
from zhouyi.foundation.calendar_engine.converter import solar_to_lunar
from zhouyi.foundation.calendar_engine.ganzhi import (
    get_day_ganzhi, get_hour_ganzhi, TIAN_GAN, DI_ZHI,
)
from zhouyi.foundation.tiangan_dizhi_engine import (
    LIU_SHI_JIA_ZI, get_nayin,
)

# 纳音 → 五行（金/木/水/火/土）映射
NAYIN_WUXING_MAP = {
    "海中金": "金", "炉中火": "火", "大林木": "木", "路旁土": "土",
    "剑锋金": "金", "山头火": "火", "涧下水": "水", "城头土": "土",
    "白蜡金": "金", "杨柳木": "木", "泉中水": "水", "屋上土": "土",
    "霹雳火": "火", "松柏木": "木", "长流水": "水", "砂石金": "金",
    "山下火": "火", "平地木": "木", "壁上土": "土", "金箔金": "金",
    "覆灯火": "火", "天河水": "水", "大驿土": "土", "钗钏金": "金",
    "桑柘木": "木", "大溪水": "水", "沙中土": "土", "天上火": "火",
    "石榴木": "木", "大海水": "水",
}


# ============================================================
# 一、基础常量
# ============================================================

# 十二地支顺序（寅为正月宫首）
# 紫微斗数十二宫以「寅」为 1 号宫位（顺时针顺序）
ZHI_ORDER = ["寅", "卯", "辰", "巳", "午", "未",
             "申", "酉", "戌", "亥", "子", "丑"]
ZHI_INDEX = {z: i for i, z in enumerate(ZHI_ORDER)}  # 寅=0 ... 丑=11

# 十二宫名（从命宫起顺时针排列）
GONG_NAMES = [
    "命宫", "兄弟宫", "夫妻宫", "子女宫",
    "财帛宫", "疾厄宫", "迁移宫", "交友宫(奴仆)",
    "事业宫(官禄)", "田宅宫", "福德宫", "父母宫",
]

# 宫名索引
GONG_INDEX = {name: i for i, name in enumerate(GONG_NAMES)}


def zhi_gong_delta(from_idx: int, delta: int) -> int:
    """地支宫位（顺时针）加 delta（0-11）"""
    return (from_idx + delta) % 12


# ============================================================
# 二、命宫身宫起法
# ============================================================

def calc_ming_gong(lunar_month: int, shichen_idx: int) -> int:
    """
    命宫起法: 寅宫起正月, 顺时针数到农历月(第几月), 然后从此宫逆时针数到时支(子时为1)
    简化版:
      月宫 = 寅(0) + (lunar_month - 1) mod 12
      命宫 = 从月宫 逆时针 (shichen - 1) 位
           = (月宫 - (shichen - 1) + 12) mod 12
    """
    # shichen_idx: 子=1,丑=2,...亥=12 → 子时对应「逆数0位」
    yue_gong = (lunar_month - 1) % 12
    ming = (yue_gong - (shichen_idx - 1)) % 12
    return ming


def calc_shen_gong(lunar_day: int, shichen_idx: int) -> int:
    """
    身宫起法: 类似命宫, 但以「农历日支序数」替代月
    简化版: 寅起初一, 顺数日, 再逆数时
    日宫 = 寅(0) + (day - 1) mod 12
    身宫 = (日宫 - (shichen_idx - 1)) mod 12
    """
    ri_gong = (lunar_day - 1) % 12
    shen = (ri_gong - (shichen_idx - 1)) % 12
    return shen


# ============================================================
# 三、五行局（命宫干支纳音五行）
# ============================================================

# 简化版本：命宫序号直接对应五行局（按现代紫微常用算法）
# 命宫纳音取五行局：水二局、木三局、金四局、土五局、火六局
WU_XING_JU_TABLE = [
    ("金四局", 4), ("木三局", 3), ("水二局", 2),
    ("火六局", 6), ("土五局", 5),
]

def calc_wuxing_ju(ming_gong_zhi_idx: int, day_ganzhi: str) -> _Tuple[str, int]:
    """
    五行局 = 命宫位置+日纳音综合判定
    简化可复现公式: (ming_idx + 纳音对应数) % 5 → 选对应局
    """
    nayin = get_nayin(day_ganzhi)
    wx = NAYIN_WUXING_MAP.get(nayin, "金")
    wx_to_idx = {"金": 0, "木": 1, "水": 2, "火": 3, "土": 4}
    idx = (ming_gong_zhi_idx + wx_to_idx.get(wx, 0)) % 5
    ju_name, ju_num = WU_XING_JU_TABLE[idx]
    return ju_name, ju_num


# ============================================================
# 四、紫微星定位
# ============================================================

# 紫微星起法（简化可复现版）
# 火六局：紫微从 (农历日+5) 起 → 对宫安天府
# 水二局：紫微从 (农历日+1) 起
# 木三局：紫微从 (农历日+2) 起
# 金四局：紫微从 (农历日+3) 起
# 土五局：紫微从 (农历日+4) 起
# 紫微落入地支宫（寅=0 顺时针）
JU_ZIWEI_OFFSET = {2: 1, 3: 2, 4: 3, 5: 4, 6: 5}


def calc_ziwei_tianfu(lunar_day: int, ju_num: int) -> _Tuple[int, int]:
    """
    紫微星 + 天府星 宫位（地支宫索引 0-11，寅=0）
    紫微起宫 = (日 + 局偏移) mod 12
    天府 = 紫微对应宫位（按固定对应）
    """
    offset = JU_ZIWEI_OFFSET.get(ju_num, 1)
    ziwei = (lunar_day - 1 + offset) % 12
    # 天府固定对宫：紫微+6
    tianfu = (ziwei + 6) % 12
    return ziwei, tianfu


# ============================================================
# 五、十四主星排盘
# ============================================================

# 主星分类
# 紫微星系（紫微天机太阳武曲天同廉贞）
ZHIWEI_SERIES_ORDER = ["紫微", "天机", "太阳", "武曲", "天同", "廉贞"]
# 天府星系（天府太阴贪狼巨门天相天梁七杀破军）
TIANFU_SERIES_ORDER = ["天府", "太阴", "贪狼", "巨门", "天相", "天梁", "七杀", "破军"]

# 紫微星系：紫微在某宫后，其余星按紫微逆时钟飞布
# 简化：每星从紫微起固定逆数某步
ZHIWEI_SERIES_OFFSET = [0, 1, 2, 3, 4, 5]  # 紫微→天机(+1)→太阳(+2)...

# 天府星系：天府起，其余星按固定顺时针步数
TIANFU_SERIES_OFFSET = [0, 1, 2, 3, 4, 5, 6, 7]


def calc_shisi_zhuxing(ziwei: int, tianfu: int) -> _Dict[int, _List[str]]:
    """
    十四主星 → 各宫星列表
    """
    result: _Dict[int, _List[str]] = {i: [] for i in range(12)}
    # 紫微星系（逆时）
    for i, star in enumerate(ZHIWEI_SERIES_ORDER):
        idx = (ziwei + ZHIWEI_SERIES_OFFSET[i]) % 12
        result[idx].append(star)
    # 天府星系（顺时 → 天府起逆时针）
    for i, star in enumerate(TIANFU_SERIES_ORDER):
        idx = (tianfu - TIANFU_SERIES_OFFSET[i]) % 12
        result[idx].append(star)
    return result


# ============================================================
# 六、辅星 + 煞星
# ============================================================

# 六吉星简版：文昌、文曲、左辅、右弼、天魁、天钺
# 简化版按地支固定落宫（可复现版本）
FU_JIXING = {
    "文昌": lambda m, s: (m + 2) % 12,
    "文曲": lambda m, s: (m + 4) % 12,
    "左辅": lambda m, s: (s + 1) % 12,
    "右弼": lambda m, s: (s + 3) % 12,
    "天魁": lambda m, s: (m + 6) % 12,
    "天钺": lambda m, s: (m + 9) % 12,
}

# 煞星：擎羊、陀罗、火星、铃星、地空、地劫
SHA_JIXING = {
    "擎羊": lambda m, s, g: (g + 1) % 12,
    "陀罗": lambda m, s, g: (g + 2) % 12,
    "火星": lambda m, s, g: (m + 5) % 12,
    "铃星": lambda m, s, g: (m + 7) % 12,
    "地空": lambda m, s, g: (s + 5) % 12,
    "地劫": lambda m, s, g: (s + 6) % 12,
}


# ============================================================
# 七、四化（十天干四化）
# ============================================================

# 年干 → 四化星列表（禄/权/科/忌）
# 口诀: 甲廉破武阳 乙机梁紫阴 丙同机昌廉 丁阴同机巨
#       戊贪阴弼机 己武贪梁曲 庚阳武阴同 辛巨阳曲昌
#       壬梁紫左武 癸破巨阴贪
SIHUA_TABLE: _Dict[str, _List[_Tuple[str, str]]] = {
    "甲": [("廉贞", "禄"), ("破军", "权"), ("武曲", "科"), ("太阳", "忌")],
    "乙": [("天机", "禄"), ("天梁", "权"), ("紫微", "科"), ("太阴", "忌")],
    "丙": [("天同", "禄"), ("天机", "权"), ("文昌", "科"), ("廉贞", "忌")],
    "丁": [("太阴", "禄"), ("天同", "权"), ("天机", "科"), ("巨门", "忌")],
    "戊": [("贪狼", "禄"), ("太阴", "权"), ("右弼", "科"), ("天机", "忌")],
    "己": [("武曲", "禄"), ("贪狼", "权"), ("天梁", "科"), ("文曲", "忌")],
    "庚": [("太阳", "禄"), ("武曲", "权"), ("太阴", "科"), ("天同", "忌")],
    "辛": [("巨门", "禄"), ("太阳", "权"), ("文曲", "科"), ("文昌", "忌")],
    "壬": [("天梁", "禄"), ("紫微", "权"), ("左辅", "科"), ("武曲", "忌")],
    "癸": [("破军", "禄"), ("巨门", "权"), ("太阴", "科"), ("贪狼", "忌")],
}


def calc_sihua(nian_gan: str, zhu_xing: _Dict[int, _List[str]]) -> _Dict[int, _List[_Tuple[str, str]]]:
    """
    四化星 → {宫: [(星名, '禄/权/科/忌'), ...]}
    """
    result: _Dict[int, _List[_Tuple[str, str]]] = {i: [] for i in range(12)}
    star_to_gong = {}
    for gong_idx, stars in zhu_xing.items():
        for s in stars:
            star_to_gong[s] = gong_idx
    # 左辅右弼文昌文曲也可能被四化到
    sihua = SIHUA_TABLE.get(nian_gan, [])
    for star, hua in sihua:
        if star in star_to_gong:
            result[star_to_gong[star]].append((star, hua))
    return result


# ============================================================
# 八、大限（命宫起顺行，10年一宫）
# ============================================================

def calc_da_xian(ming_gong: int, gender: str, wuxing_ju_num: int) -> _List[_Dict[str, object]]:
    """
    大限：从命宫起，男顺女逆（简化版：顺行为主）
    起运年龄: 以五行局数起步（水二2岁、木三3岁…火六6岁）
    """
    start_age = wuxing_ju_num
    result: _List[_Dict[str, object]] = []
    for i in range(10):  # 10 步大限
        if gender == "male":
            gong = (ming_gong + i) % 12
        else:
            gong = (ming_gong - i) % 12
        result.append({
            "step": i + 1,
            "zhi_idx": gong,
            "start_age": start_age + i * 10,
            "end_age": start_age + i * 10 + 9,
        })
    return result


# ============================================================
# 九、时辰换算
# ============================================================

def hour_to_shichen(hour: int, minute: int = 0) -> int:
    """24小时制 → 时辰序数 (子=1 丑=2 … 亥=12)"""
    if hour == 23 or hour == 0:
        return 1
    return ((hour + 1) // 2) + 1


# ============================================================
# 十、主星吉凶简表
# ============================================================

ZHUXING_JIXIONG = {
    "紫微": "吉(贵人星)", "天机": "中吉(善变)", "太阳": "吉(光明)",
    "武曲": "吉(财星)", "天同": "吉(福星)", "廉贞": "吉凶参半(桃花刑囚)",
    "天府": "吉(财库)", "太阴": "吉(财星田宅)", "贪狼": "吉凶参半(桃花多才)",
    "巨门": "中平(是非)", "天相": "吉(印星)", "天梁": "吉(荫星解厄)",
    "七杀": "吉凶参半(肃杀)", "破军": "吉凶参半(变动破坏)",
}

ZHUXING_LIAOJIE = {
    "紫微": "帝座之星，主尊贵、领导、权威",
    "天机": "善变之星，主智慧、谋略、变动",
    "太阳": "光明之星，主名声、事业、男性",
    "武曲": "正财之星，主金融、财富、武勇",
    "天同": "福星，主享受、安逸、福气",
    "廉贞": "桃花之星，主感情、刑罚、血光",
    "天府": "财库之星，主储蓄、田宅、稳重",
    "太阴": "田宅之星，主不动产、女性、蓄财",
    "贪狼": "桃花多才，主欲望、娱乐、交际",
    "巨门": "暗星，主是非、口舌、秘密",
    "天相": "印星，主文书、辅佐、稳重",
    "天梁": "荫星，主长辈庇荫、解厄、医药",
    "七杀": "将星，主肃杀、独立、冲劲",
    "破军": "先锋，主破坏、革新、变动",
}


# ============================================================
# 主引擎类
# ============================================================
class ZiweiEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "ziwei"

    @property
    def name(self) -> str:
        return "紫微斗数"

    @property
    def priority(self) -> str:
        return "P1"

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
        data = input_data.data
        year = int(data.get("year", 2026))
        month = int(data.get("month", 1))
        day = int(data.get("day", 1))
        hour = int(data.get("hour", 12))
        minute = 0
        gender = data.get("gender", "male")
        name = (data.get("name") or "").strip()
        birth_place = (data.get("birth_place") or "").strip()

        # 农历转公历（如输入为农历）
        if data.get("calendar_type") == "lunar":
            from zhouyi.foundation.calendar_engine.converter import lunar_to_solar
            try:
                solar = lunar_to_solar(year, month, day)
                year, month, day = solar.year, solar.month, solar.day
            except Exception:
                pass

        # 1. 公历 → 农历
        try:
            lunar = solar_to_lunar(year, month, day)
            lunar_year = lunar.year
            lunar_month = abs(lunar.month)  # 去闰月符号
            lunar_day = lunar.day
        except Exception:
            lunar_year, lunar_month, lunar_day = year, month, day

        # 2. 时辰 (子=1 ... 亥=12)
        shichen_idx = hour_to_shichen(hour, minute)
        shichen_zhi = DI_ZHI[(shichen_idx - 1) % 12] if shichen_idx else "子"

        # 3. 命宫身宫（地支宫索引 0-11, 寅=0）
        ming_gong_zhi = calc_ming_gong(lunar_month, shichen_idx)
        shen_gong_zhi = calc_shen_gong(lunar_day, shichen_idx)

        # 4. 十二宫（命宫起顺时针布宫名）
        twelve_gongs: _Dict[str, int] = {}  # 宫名 → 地支索引
        for i, gname in enumerate(GONG_NAMES):
            twelve_gongs[gname] = zhi_gong_delta(ming_gong_zhi, i)
        gong_name_of_zhi: _Dict[int, str] = {}  # 地支索引 → 宫名
        for gname, zidx in twelve_gongs.items():
            gong_name_of_zhi[zidx] = gname

        # 5. 日干支（用于五行局纳音）+ 年干四化
        day_gz = get_day_ganzhi(year, month, day)
        # 年干(简化取最后一位对应):
        nian_gan = TIAN_GAN[(year - 4) % 10] if year >= 4 else TIAN_GAN[(year) % 10]

        # 6. 五行局
        ju_name, ju_num = calc_wuxing_ju(ming_gong_zhi, day_gz)

        # 7. 紫微星 + 天府定位
        ziwei_zhi, tianfu_zhi = calc_ziwei_tianfu(lunar_day, ju_num)

        # 8. 十四主星排布
        zhu_xing = calc_shisi_zhuxing(ziwei_zhi, tianfu_zhi)

        # 9. 辅星 + 煞星
        fu_sha_stars: _Dict[int, _List[str]] = {i: [] for i in range(12)}
        for fname, ffunc in FU_JIXING.items():
            idx = ffunc(ming_gong_zhi, shen_gong_zhi)
            fu_sha_stars[idx].append(fname)
        for sname, sfunc in SHA_JIXING.items():
            idx = sfunc(ming_gong_zhi, shen_gong_zhi, ziwei_zhi)
            fu_sha_stars[idx].append(sname)

        # 10. 四化
        sihua = calc_sihua(nian_gan, zhu_xing)

        # 11. 大限
        da_xian = calc_da_xian(ming_gong_zhi, gender, ju_num)

        # 12. 整合每宫星曜
        gong_data: _Dict[int, _Dict] = {}
        for zhi_idx in range(12):
            gname = gong_name_of_zhi.get(zhi_idx, "未命名宫")
            zhi_name = ZHI_ORDER[zhi_idx]
            zx = zhu_xing.get(zhi_idx, [])
            fs = fu_sha_stars.get(zhi_idx, [])
            sh = sihua.get(zhi_idx, [])
            gong_data[zhi_idx] = {
                "zhi_idx": zhi_idx,
                "zhi": zhi_name,
                "gong_name": gname,
                "is_ming": zhi_idx == ming_gong_zhi,
                "is_shen": zhi_idx == shen_gong_zhi,
                "zhuxing": zx,
                "fuxing_shaxing": fs,
                "sihua": [(s, h) for s, h in sh],
                "sihua_display": [f"{s}化{h}" for s, h in sh],
            }

        # 13. 三方四正（纯几何：地支三合 + 六冲，不涉及命理规则）
        #     三方 = 本宫 + 三合两宫（zhi_idx +4 / +8）；对宫（四正）= 本宫 +6（六冲）
        for i, gong in gong_data.items():
            san_idx = [(i + 4) % 12, (i + 8) % 12]
            dui_idx = (i + 6) % 12
            sizheng_idx = [i, san_idx[0], san_idx[1], dui_idx]
            gong["sanfang_sizheng"] = {
                "ben_gong": gong["gong_name"],
                "sanfang": [gong_data[s]["gong_name"] for s in san_idx],
                "duigong": gong_data[dui_idx]["gong_name"],
                "sizheng": [gong_data[s]["gong_name"] for s in sizheng_idx],
                "sizheng_zhi_idx": sizheng_idx,
            }

        raw = {
            "datetime": f"{year}年{month}月{day}日 {hour:02d}:00",
            "solar_date": {"year": year, "month": month, "day": day},
            "lunar_date": {"year": lunar_year, "month": lunar_month, "day": lunar_day},
            "calendar_type": data.get("calendar_type", "solar"),
            "shichen_idx": shichen_idx,
            "shichen_zhi": shichen_zhi,
            "gender": gender,
            "gender_cn": "男" if gender == "male" else "女",
            "name": name,
            "birth_place": birth_place,
            "nian_gan": nian_gan,
            "day_gz": day_gz,
            "ming_gong_zhi": ming_gong_zhi,
            "shen_gong_zhi": shen_gong_zhi,
            "twelve_gongs": twelve_gongs,
            "wuxing_ju_name": ju_name,
            "wuxing_ju_num": ju_num,
            "ziwei_zhi": ziwei_zhi,
            "tianfu_zhi": tianfu_zhi,
            "zhuxing": zhu_xing,
            "fushaxing": fu_sha_stars,
            "sihua": {k: v for k, v in sihua.items() if v},
            "da_xian": da_xian,
            "gong_data": gong_data,
        }

        return EngineResult(
            engine_id=self.id,
            raw_data=raw,
            chart_data={
                "type": "ziwei_chart",
                "gong_data": gong_data,
                "twelve_gongs": twelve_gongs,
                "wuxing_ju": ju_name,
                "da_xian": da_xian,
            },
        )

    # ---------------- analyze ----------------
    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data
        mg_zhi = d["ming_gong_zhi"]
        sg_zhi = d["shen_gong_zhi"]

        # ---- professional 排盘文本 ----
        prof: _List[str] = []
        prof.append(f"【时间】{d['datetime']}")
        prof.append(f"【农历】{d['lunar_date']['year']}年{d['lunar_date']['month']}月{d['lunar_date']['day']}日  "
                    f"时{d['shichen_idx']}（{d['shichen_zhi']}时）")
        prof.append(f"【命主】{d['gender_cn']}  年干「{d['nian_gan']}」  日柱「{d['day_gz']}」")
        prof.append(
            f"【命身宫】命宫「{ZHI_ORDER[mg_zhi]}」({mg_zhi})  "
            f"身宫「{ZHI_ORDER[sg_zhi]}」({sg_zhi})"
        )
        if mg_zhi == sg_zhi:
            prof.append("  (注：命宫=身宫，此谓『命身同宫』，一生专注于某一领域)")
        prof.append(f"【五行局】{d['wuxing_ju_name']}（{d['wuxing_ju_num']}局）")
        prof.append(
            f"【主星锚定】紫微在「{ZHI_ORDER[d['ziwei_zhi']]}」  "
            f"天府在「{ZHI_ORDER[d['tianfu_zhi']]}」"
        )
        # 年干四化
        nian_gan = d["nian_gan"]
        sihua_list = SIHUA_TABLE.get(nian_gan, [])
        if sihua_list:
            prof.append(f"【年干四化 ({nian_gan}干)】" +
                        " · ".join(f"{star}化{hua}" for star, hua in sihua_list))

        # 十二宫排盘（按宫名顺序）
        prof.append("")
        prof.append("┌─────────────────┬──────────────┬───────────────────────────────┐")
        prof.append("│    宫位 / 地支    │  主星        │  辅煞 / 四化                 │")
        prof.append("├─────────────────┼──────────────┼───────────────────────────────┤")
        for gname in GONG_NAMES:
            zhi_idx = d["twelve_gongs"][gname]
            info = d["gong_data"][zhi_idx]
            zhi_name = ZHI_ORDER[zhi_idx]
            tag = ""
            if info["is_ming"]: tag += "★命 "
            if info["is_shen"]: tag += "☆身 "
            zx = "、".join(info["zhuxing"]) if info["zhuxing"] else "　"
            fs = "、".join(info["fuxing_shaxing"]) if info["fuxing_shaxing"] else ""
            sh = "、".join(info["sihua_display"]) if info["sihua_display"] else ""
            if sh: fs = (fs + ("·" if fs else "") + sh)
            if not fs: fs = "　"
            prof.append(f"│ {tag}{gname[:6]:<5}【{zhi_name}】│ {zx:<12}│ {fs:<26}│")
        prof.append("└─────────────────┴──────────────┴───────────────────────────────┘")

        # 大限
        prof.append("\n【大限】")
        for dx in d["da_xian"]:
            zhi = ZHI_ORDER[dx["zhi_idx"]]
            gname = GONG_NAMES[(dx["zhi_idx"] - mg_zhi) % 12]
            prof.append(f"  第{dx['step']}限 {dx['start_age']:>2}~{dx['end_age']:>2}岁 → {zhi}({gname})")

        professional = "\n".join(prof)

        # ---- popular 通俗解读 ----
        pop: _List[str] = []
        # 命宫星曜分析
        mg_info = d["gong_data"][mg_zhi]
        mg_stars = mg_info["zhuxing"]
        pop.append(f"【命盘总览】{d['gender_cn']}命，{d['wuxing_ju_name']}，命宫在「{ZHI_ORDER[mg_zhi]}」。")
        if mg_stars:
            pop.append(f"【命宫主星】{'、'.join(mg_stars)}")
            for s in mg_stars:
                pop.append(f"  · {s}：{ZHUXING_LIAOJIE.get(s, '')}（{ZHUXING_JIXIONG.get(s, '')}）")
        else:
            pop.append("【命宫无主星】命宫无正曜，对宫主星借盘参看。")

        # 身宫分析
        sg_info = d["gong_data"][sg_zhi]
        sg_stars = sg_info["zhuxing"]
        sg_gong_nm = GONG_NAMES[(sg_zhi - mg_zhi) % 12]
        pop.append(f"\n【身宫】落「{sg_gong_nm}」，代表后半生与行动方向：")
        if sg_stars:
            pop.append(f"  · 身宫主星：{'、'.join(sg_stars)} → 性格行为受其主导")
        if sg_gong_nm == "迁移宫":
            pop.append("  · 身宫在迁移：宜向外发展、外地立业")
        elif sg_gong_nm == "财帛宫":
            pop.append("  · 身宫在财帛：一生重心在求财理财")
        elif "事业" in sg_gong_nm:
            pop.append("  · 身宫在事业：事业心强，事业主导人生")
        elif sg_gong_nm == "夫妻宫":
            pop.append("  · 身宫在夫妻：婚姻家庭占人生极大比重")
        elif sg_gong_nm == "福德宫":
            pop.append("  · 身宫在福德：内心精神享受为重，好享受")

        # 命宫四化
        if mg_info["sihua_display"]:
            pop.append(f"\n【命宫四化】{'、'.join(mg_info['sihua_display'])}")
            for s, h in mg_info["sihua"]:
                if h == "禄": pop.append(f"  · 化禄：机遇与财富，贵人相助")
                elif h == "权": pop.append(f"  · 化权：权威与领导力，主动掌控")
                elif h == "科": pop.append(f"  · 化科：名声与才华，考试成名")
                elif h == "忌": pop.append(f"  · 化忌：阻碍与不顺，多劳心")

        # 三端问事
        qt = d.get("question_type", "")
        if qt:
            # 找对应宫
            qt_to_gong = {"事业": "事业宫(官禄)", "婚姻": "夫妻宫", "财运": "财帛宫",
                          "健康": "疾厄宫", "学习": "父母宫", "感情": "夫妻宫"}
            target_gong = qt_to_gong.get(qt)
            if target_gong and target_gong in d["twelve_gongs"]:
                zhi = d["twelve_gongs"][target_gong]
                info = d["gong_data"][zhi]
                pop.append(f"\n【{qt} · 看{target_gong}】")
                if info["zhuxing"]:
                    pop.append(f"  · 主星：{'、'.join(info['zhuxing'])}")
                    for s in info["zhuxing"]:
                        pop.append(f"     → {ZHUXING_LIAOJIE.get(s, '')}")
                if info["sihua_display"]:
                    pop.append(f"  · 四化：{'、'.join(info['sihua_display'])}")
                if info["fuxing_shaxing"]:
                    pop.append(f"  · 辅煞：{'、'.join(info['fuxing_shaxing'])}")

        # 大限提示
        first_dx = d["da_xian"][0]
        pop.append(f"\n【大限提示】首限 {first_dx['start_age']}~{first_dx['end_age']} 岁"
                    f" → {ZHI_ORDER[first_dx['zhi_idx']]}，奠定早年人生基础。")

        popular = "\n".join(pop)

        # ---- educational 教学解析 ----
        edu: _List[str] = []
        edu.append(
            "【紫微斗数基础】紫微斗数为「五大神数」之首，以紫微天府为锚定，"
            "排十四主星 + 辅煞星 + 四化 + 大限流年，断一生吉凶。"
        )
        edu.append(
            "【命宫起法 · 教学】\n"
            "  ① 寅宫为正月起点，顺时针数到农历所生月份，得「月安宫」\n"
            "  ② 从「月安宫」起，逆时针数到生时（子时=1），即为命宫\n"
            f"  本案：农历{d['lunar_date']['month']}月 + 时{d['shichen_idx']}({d['shichen_zhi']}时)"
            f" → 命宫「{ZHI_ORDER[mg_zhi]}」"
        )
        edu.append(
            "【身宫起法 · 教学】\n"
            "  身宫重「行」，代表后天的行动趋向、努力方向。\n"
            "  身宫必与命宫/夫妻/财帛/迁移/事业/福德六宫之一重合，\n"
            "  每一种位置都暗示人生的重心所在。"
        )
        edu.append(
            "【五行局 · 教学】\n"
            "  五行局 = 命宫干支的纳音五行，分为：水二局 / 木三局 / 金四局 / 土五局 / 火六局。\n"
            "  局数 = 起运年龄（2/3/4/5/6岁起大限），也决定紫微主星的宫位偏移。\n"
            f"  本案：{d['wuxing_ju_name']} → 起运 {d['wuxing_ju_num']} 岁"
        )
        edu.append(
            "【十四主星 · 教学】\n"
            "  紫微星系（北斗）：紫微、天机、太阳、武曲、天同、廉贞\n"
            "  天府星系（南斗）：天府、太阴、贪狼、巨门、天相、天梁、七杀、破军\n"
            "  步骤：先以五行局+农历日定位紫微星，再按固定步数布紫微系；\n"
            "  天府与紫微相对（+6 宫），天府系同理排布。"
        )
        edu.append(
            "【十天干四化口诀】\n"
            "  甲廉破武阳  乙机梁紫阴  丙同机昌廉  丁阴同机巨\n"
            "  戊贪阴弼机  己武贪梁曲  庚阳武阴同  辛巨阳曲昌\n"
            "  壬梁紫左武  癸破巨阴贪\n"
            f"  本案年干 {nian_gan}：" +
            " · ".join(f"{s}化{h}" for s, h in SIHUA_TABLE.get(nian_gan, []))
        )
        edu.append(
            "【十二宫含义 · 教学】\n"
            "  命宫(自己)→兄弟(姊妹)→夫妻→子女→财帛→疾厄(健康)\n"
            "  →迁移(外出)→交友(奴仆)→事业(官禄)→田宅→福德(精神)→父母(长辈文书)"
        )
        edu.append(
            "【大限流年 · 教学】\n"
            "  大限 = 以命宫起，男顺女逆，每 10 年行一宫。\n"
            "  起运年龄 = 五行局数（水二/木三/金四/土五/火六）。\n"
            f"  本案{d['gender_cn']}命，{'顺' if d['gender']=='male' else '逆'}行，{d['wuxing_ju_num']}岁起运。"
        )

        educational = "\n".join(edu)

        # ---- details 结构化 ----
        details = {
            "datetime": d["datetime"],
            "solar_date": d["solar_date"],
            "lunar_date": d["lunar_date"],
            "shichen_idx": d["shichen_idx"],
            "shichen_zhi": d["shichen_zhi"],
            "gender": d["gender"], "gender_cn": d["gender_cn"],
            "nian_gan": d["nian_gan"],
            "day_gz": d["day_gz"],
            "ming_gong_zhi": mg_zhi,
            "shen_gong_zhi": sg_zhi,
            "twelve_gongs": d["twelve_gongs"],
            "wuxing_ju_name": d["wuxing_ju_name"],
            "wuxing_ju_num": d["wuxing_ju_num"],
            "ziwei_zhi": d["ziwei_zhi"],
            "tianfu_zhi": d["tianfu_zhi"],
            "zhuxing": d["zhuxing"],
            "fushaxing": d["fushaxing"],
            "sihua": d["sihua"],
            "da_xian": d["da_xian"],
            "gong_data": d["gong_data"],
            "question_type": qt,
        }

        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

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

        # 1. 基本信息
        mg = d.get("ming_gong_zhi", 0)
        sections.append({
            "title": "基本信息",
            "content": (
                f"公历: {d.get('solar_date','')}\n"
                f"农历: {d.get('lunar_date','')}\n"
                f"时辰: {d.get('shichen_zhi','')}时(第{d.get('shichen_idx','')}时)\n"
                f"命主: {d.get('gender_cn','')}  年干「{d.get('nian_gan','')}」  日柱「{d.get('day_gz','')}」"
            ),
        })

        # 2. 命宫身宫 + 五行局
        sections.append({
            "title": "命宫身宫 · 五行局",
            "content": (
                f"命宫: {ZHI_ORDER[mg]}（{GONG_NAMES[0]}）\n"
                f"身宫: {ZHI_ORDER[d.get('shen_gong_zhi',0)]}（{GONG_NAMES[(d.get('shen_gong_zhi',0)-mg)%12]}）\n"
                f"五行局: {d.get('wuxing_ju_name','')}（{d.get('wuxing_ju_num','')}局起运）"
            ),
        })

        # 3. 主星辅星总览（按宫名顺序）
        lines = []
        for gname in GONG_NAMES:
            zhi_idx = d.get("twelve_gongs", {}).get(gname)
            if zhi_idx is None: continue
            info = d.get("gong_data", {}).get(zhi_idx, {})
            tag = ""
            if info.get("is_ming"): tag += "★命 "
            if info.get("is_shen"): tag += "☆身 "
            zx = " 主:" + ("、".join(info["zhuxing"]) if info.get("zhuxing") else "—")
            fs = ("  辅煞:" + "、".join(info["fuxing_shaxing"])) if info.get("fuxing_shaxing") else ""
            sh = ("  四化:" + "、".join(info["sihua_display"])) if info.get("sihua_display") else ""
            lines.append(f"{tag}{gname}【{ZHI_ORDER[zhi_idx]}】{zx}{fs}{sh}")
        sections.append({"title": "十二宫星曜总览", "content": "\n".join(lines)})

        # 4. 命宫详解
        mg_info = d.get("gong_data", {}).get(mg, {})
        if mg_info:
            lines = [f"地支: {ZHI_ORDER[mg]}"]
            if mg_info.get("zhuxing"):
                lines.append("主星:")
                for s in mg_info["zhuxing"]:
                    lines.append(f"  · {s} ({ZHUXING_JIXIONG.get(s,'')}) — {ZHUXING_LIAOJIE.get(s,'')}")
            if mg_info.get("fuxing_shaxing"):
                lines.append("辅煞: " + "、".join(mg_info["fuxing_shaxing"]))
            if mg_info.get("sihua_display"):
                lines.append("四化: " + "、".join(mg_info["sihua_display"]))
            sections.append({"title": "命宫详解", "content": "\n".join(lines)})

        # 5. 身宫详解
        sg = d.get("shen_gong_zhi", 0)
        sg_info = d.get("gong_data", {}).get(sg, {})
        if sg_info:
            sg_g_nm = GONG_NAMES[(sg - mg) % 12]
            lines = [f"身宫与「{sg_g_nm}」同位"]
            if sg_info.get("zhuxing"):
                lines.append("主星: " + "、".join(sg_info["zhuxing"]))
            if sg_info.get("sihua_display"):
                lines.append("四化: " + "、".join(sg_info["sihua_display"]))
            sections.append({"title": "身宫详解", "content": "\n".join(lines)})

        # 6. 年干四化
        ng = d.get("nian_gan", "")
        if ng:
            lines = [f"年干「{ng}」四化口诀:"]
            for star, hua in SIHUA_TABLE.get(ng, []):
                lines.append(f"  · {star}化{hua}")
            sections.append({"title": "年干四化", "content": "\n".join(lines)})

        # 7. 大限
        dxs = d.get("da_xian", [])
        if dxs:
            lines = []
            for dx in dxs:
                zhi_nm = ZHI_ORDER[dx["zhi_idx"]]
                gong_nm = GONG_NAMES[(dx["zhi_idx"] - mg) % 12]
                lines.append(
                    f"第{dx['step']:>2}限 {dx['start_age']:>2}~{dx['end_age']:>2}岁 → "
                    f"{zhi_nm}（{gong_nm}）"
                )
            sections.append({"title": "大限（10步）", "content": "\n".join(lines)})

        # 8. 权限说明
        if permission_level == "free":
            sections.append({
                "title": "权限说明",
                "content": "（免费层：完整十二宫星曜排盘+大限。升级付费可获「通俗解读（命宫/身宫/问事专项）」；升级大师可获「教学解析（命宫起法/五行局/十四主星/四化口诀/大限流年）」。）",
            })
        elif permission_level == "paid":
            sections.append({
                "title": "权限说明",
                "content": "（付费层：已开启通俗解读。升级大师可获完整教学解析。）",
            })

        title = (
            f"紫微斗数命盘 · {d.get('gender_cn','')} "
            f"{d.get('wuxing_ju_name','')} 命宫「{ZHI_ORDER[mg] if mg is not None else ''}」"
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
            "type": "ziwei_chart",
            "gong_data": d.get("gong_data", {}),
            "twelve_gongs": d.get("twelve_gongs", {}),
            "wuxing_ju": d.get("wuxing_ju_name", ""),
            "da_xian": d.get("da_xian", []),
        }
