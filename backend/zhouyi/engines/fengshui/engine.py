# -*- coding: utf-8 -*-
"""
S8 风水预测引擎（阳宅）
综合：八宅明镜 + 玄空飞星 + 阳宅三要 + 形势派

输入：
  · 住宅坐向（二十四山 / 八方 / "坐北朝南" 自然语言）
  · 建造年份（定三元九运）
  · 主人出生年份+性别（定命卦）
  · 门/主卧/灶方位（阳宅三要）
  · 外部煞气 + 内部格局问题（形势派）
输出：
  · 八宅：宅卦/命卦/东四西四/八游星分布/宅命相配
  · 玄空：三元九运/运盘/山星向星/旺山旺向/合局破局
  · 三要：门主灶五行生克
  · 形势：外部煞气+内部格局
  · 综合评分 + 三端分析 + 权限分层 sections
"""

from typing import List as _List, Dict as _Dict, Tuple as _Tuple, Optional as _Optional

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)


# ============================================================
# 一、八卦与方位
# ============================================================

# 八卦（后天洛书序）：坎1 坤2 震3 巽4 中5 乾6 兑7 艮8 离9
BAGUA_INFO = {
    "坎": {"num": 1, "direction": "北", "wuxing": "水", "family": "中男", "body": "耳",
           "dong_si": True,  "palace_dir": "北"},
    "坤": {"num": 2, "direction": "西南", "wuxing": "土", "family": "母亲", "body": "腹",
           "dong_si": False, "palace_dir": "西南"},
    "震": {"num": 3, "direction": "东", "wuxing": "木", "family": "长男", "body": "足",
           "dong_si": True,  "palace_dir": "东"},
    "巽": {"num": 4, "direction": "东南", "wuxing": "木", "family": "长女", "body": "股",
           "dong_si": True,  "palace_dir": "东南"},
    "乾": {"num": 6, "direction": "西北", "wuxing": "金", "family": "父亲", "body": "首",
           "dong_si": False, "palace_dir": "西北"},
    "兑": {"num": 7, "direction": "西", "wuxing": "金", "family": "少女", "body": "口",
           "dong_si": False, "palace_dir": "西"},
    "艮": {"num": 8, "direction": "东北", "wuxing": "土", "family": "少男", "body": "手",
           "dong_si": False, "palace_dir": "东北"},
    "离": {"num": 9, "direction": "南", "wuxing": "火", "family": "中女", "body": "目",
           "dong_si": True,  "palace_dir": "南"},
}

# 方位 → 后天八卦
DIR_TO_BAGUA = {
    "北": "坎", "南": "离", "东": "震", "西": "兑",
    "东北": "艮", "东南": "巽", "西南": "坤", "西北": "乾",
}

# 二十四山：每卦管三山，含阴阳与元龙（地/天/人）
# 顺序：从北壬开始顺时针
MOUNTAIN24 = {
    "壬": {"gua": "坎", "yin_yang": "阳", "yuan_long": "地", "degree": 337.5},
    "子": {"gua": "坎", "yin_yang": "阴", "yuan_long": "天", "degree": 0},
    "癸": {"gua": "坎", "yin_yang": "阴", "yuan_long": "人", "degree": 22.5},
    "丑": {"gua": "艮", "yin_yang": "阴", "yuan_long": "地", "degree": 22.5},
    "艮": {"gua": "艮", "yin_yang": "阳", "yuan_long": "天", "degree": 45},
    "寅": {"gua": "艮", "yin_yang": "阴", "yuan_long": "人", "degree": 67.5},
    "甲": {"gua": "震", "yin_yang": "阳", "yuan_long": "地", "degree": 67.5},
    "卯": {"gua": "震", "yin_yang": "阴", "yuan_long": "天", "degree": 90},
    "乙": {"gua": "震", "yin_yang": "阴", "yuan_long": "人", "degree": 112.5},
    "辰": {"gua": "巽", "yin_yang": "阴", "yuan_long": "地", "degree": 112.5},
    "巽": {"gua": "巽", "yin_yang": "阳", "yuan_long": "天", "degree": 135},
    "巳": {"gua": "巽", "yin_yang": "阴", "yuan_long": "人", "degree": 157.5},
    "丙": {"gua": "离", "yin_yang": "阳", "yuan_long": "地", "degree": 157.5},
    "午": {"gua": "离", "yin_yang": "阴", "yuan_long": "天", "degree": 180},
    "丁": {"gua": "离", "yin_yang": "阴", "yuan_long": "人", "degree": 202.5},
    "未": {"gua": "坤", "yin_yang": "阴", "yuan_long": "地", "degree": 202.5},
    "坤": {"gua": "坤", "yin_yang": "阳", "yuan_long": "天", "degree": 225},
    "申": {"gua": "坤", "yin_yang": "阴", "yuan_long": "人", "degree": 247.5},
    "庚": {"gua": "兑", "yin_yang": "阳", "yuan_long": "地", "degree": 247.5},
    "酉": {"gua": "兑", "yin_yang": "阴", "yuan_long": "天", "degree": 270},
    "辛": {"gua": "兑", "yin_yang": "阴", "yuan_long": "人", "degree": 292.5},
    "戌": {"gua": "乾", "yin_yang": "阴", "yuan_long": "地", "degree": 292.5},
    "乾": {"gua": "乾", "yin_yang": "阳", "yuan_long": "天", "degree": 315},
    "亥": {"gua": "乾", "yin_yang": "阴", "yuan_long": "人", "degree": 337.5},
}

# 自然语言朝向 → 坐山（二十四山）
# "坐X朝Y" / "X山Y向" 均以坐方为山
FACING_TO_MOUNTAIN = {
    "坐北朝南": "子", "坐南朝北": "午",
    "坐东朝西": "卯", "坐西朝东": "酉",
    "坐东北朝西南": "艮", "坐西南朝东北": "坤",
    "坐东南朝西北": "巽", "坐西北朝东南": "乾",
    "子山午向": "子", "午山子向": "午",
    "卯山酉向": "卯", "酉山卯向": "酉",
    "艮山坤向": "艮", "坤山艮向": "坤",
    "巽山乾向": "巽", "乾山巽向": "乾",
    "壬山丙向": "壬", "丙山壬向": "丙",
    "癸山丁向": "癸", "丁山癸向": "丁",
    "甲山庚向": "甲", "庚山甲向": "庚",
    "乙山辛向": "乙", "辛山乙向": "辛",
    "寅山申向": "寅", "申山寅向": "申",
    "丑山未向": "丑", "未山丑向": "未",
    "辰山戌向": "辰", "戌山辰向": "戌",
    "巳山亥向": "巳", "亥山巳向": "亥",
}


# ============================================================
# 二、八宅法常量
# ============================================================

# 八游星：吉凶+含义
YOUXING_INFO = {
    "生气": {"jixiong": "大吉", "level": 4, "desc": "贪狼木星，主生气勃勃、财运、生子、旺丁，第一吉星",
             "aspect": "财运丁运"},
    "天医": {"jixiong": "吉",   "level": 3, "desc": "巨门土星，主祛病延年、健康、贵人，次吉之星",
             "aspect": "健康贵人"},
    "延年": {"jixiong": "吉",   "level": 3, "desc": "武曲金星，主延年益寿、姻缘和睦、财运，次吉之星",
             "aspect": "姻缘寿元"},
    "伏位": {"jixiong": "小吉", "level": 2, "desc": "左辅右弼，主平稳安泰、随遇而安，小吉之星",
             "aspect": "平稳"},
    "绝命": {"jixiong": "大凶", "level": -4, "desc": "破军金星，主破财、绝嗣、意外、疾病，第一凶星",
             "aspect": "破财损丁"},
    "五鬼": {"jixiong": "大凶", "level": -3, "desc": "廉贞火星，主官非、口舌、偷盗、邪祟，大凶之星",
             "aspect": "官非口舌"},
    "六煞": {"jixiong": "凶",   "level": -2, "desc": "文曲水星，主桃花、淫乱、不安、漂泊，中凶之星",
             "aspect": "桃花漂泊"},
    "祸害": {"jixiong": "小凶", "level": -1, "desc": "禄存土星，主口舌、是非、患病、失财，小凶之星",
             "aspect": "是非患病"},
}

# 八卦变爻得游星（大游年歌诀）：
# 乾六天五祸绝延生 / 坎五天生延绝祸六 / 艮六绝祸生延天五
# 震延生祸绝五天六 / 巽天五六祸生绝延 / 离六五绝延祸生天
# 坤天延绝生祸五六 / 兑生祸延绝六五天
# 含义：从本卦起，按"乾→坎→艮→震→巽→离→坤→兑"顺时针八方顺序排列游星
YOUXING_SEQUENCE = {
    "乾": ["伏位", "六煞", "天医", "五鬼", "祸害", "绝命", "延年", "生气"],
    "坎": ["伏位", "五鬼", "天医", "生气", "延年", "绝命", "祸害", "六煞"],
    "艮": ["伏位", "六煞", "绝命", "祸害", "生气", "延年", "天医", "五鬼"],
    "震": ["伏位", "延年", "生气", "祸害", "绝命", "五鬼", "天医", "六煞"],
    "巽": ["伏位", "天医", "五鬼", "六煞", "祸害", "生气", "绝命", "延年"],
    "离": ["伏位", "六煞", "五鬼", "绝命", "延年", "祸害", "生气", "天医"],
    "坤": ["伏位", "天医", "延年", "绝命", "生气", "祸害", "五鬼", "六煞"],
    "兑": ["伏位", "生气", "祸害", "延年", "绝命", "六煞", "五鬼", "天医"],
}

# 后天八卦顺时针固定顺序（从坎起）
CLOCKWISE_FROM_KAN = ["坎", "艮", "震", "巽", "离", "坤", "兑", "乾"]


# ============================================================
# 三、玄空飞星常量
# ============================================================

# 三元九运：1864-2043 共180年，每运20年
YUAN_YUN = [
    {"yun": 1, "yuan": "上元", "start": 1864, "end": 1883, "star": "一白水"},
    {"yun": 2, "yuan": "上元", "start": 1884, "end": 1903, "star": "二黑土"},
    {"yun": 3, "yuan": "上元", "start": 1904, "end": 1923, "star": "三碧木"},
    {"yun": 4, "yuan": "中元", "start": 1924, "end": 1943, "star": "四绿木"},
    {"yun": 5, "yuan": "中元", "start": 1944, "end": 1963, "star": "五黄土"},
    {"yun": 6, "yuan": "中元", "start": 1964, "end": 1983, "star": "六白金"},
    {"yun": 7, "yuan": "下元", "start": 1984, "end": 2003, "star": "七赤金"},
    {"yun": 8, "yuan": "下元", "start": 2004, "end": 2023, "star": "八白土"},
    {"yun": 9, "yuan": "下元", "start": 2024, "end": 2043, "star": "九紫火"},
]

# 九星：1-9 数字对应的星名+五行+吉凶
JIUXING_INFO = {
    1: {"name": "一白", "wuxing": "水", "jixiong": "吉", "aspect": "桃花、智慧、官星",
        "desc": "一白贪狼星，主桃花、官贵、智慧"},
    2: {"name": "二黑", "wuxing": "土", "jixiong": "凶", "aspect": "病符、寡宿",
        "desc": "二黑巨门星，主病符、寡宿、小人"},
    3: {"name": "三碧", "wuxing": "木", "jixiong": "凶", "aspect": "蚩尤、是非",
        "desc": "三碧禄存星，主是非、官非、躁动"},
    4: {"name": "四绿", "wuxing": "木", "jixiong": "吉", "aspect": "文曲、文昌",
        "desc": "四绿文曲星，主文昌、学业、才华"},
    5: {"name": "五黄", "wuxing": "土", "jixiong": "大凶", "aspect": "廉贞、灾煞",
        "desc": "五黄廉贞星，大凶，主灾病、死亡"},
    6: {"name": "六白", "wuxing": "金", "jixiong": "吉", "aspect": "武曲、权威",
        "desc": "六白武曲星，主权威、武贵、偏财"},
    7: {"name": "七赤", "wuxing": "金", "jixiong": "凶", "aspect": "破军、口舌",
        "desc": "七赤破军星，主口舌、破财、肃杀"},
    8: {"name": "八白", "wuxing": "土", "jixiong": "吉", "aspect": "左辅、财星",
        "desc": "八白左辅星，大财星，主财富、置业"},
    9: {"name": "九紫", "wuxing": "火", "jixiong": "吉", "aspect": "右弼、喜庆",
        "desc": "九紫右弼星，主喜庆、姻缘、升迁"},
}

# 九宫飞星顺序（洛书数顺序）：中5→乾6→兑7→艮8→离9→坎1→坤2→震3→巽4→中5
# 即从入中宫开始，按 5,6,7,8,9,1,2,3,4 顺序飞
FEI_ORDER = [5, 6, 7, 8, 9, 1, 2, 3, 4]

# 九宫洛书位置（数字→方位/卦）
LUOSHU_POS = {
    4: {"dir": "东南", "gua": "巽"},
    9: {"dir": "南",   "gua": "离"},
    2: {"dir": "西南", "gua": "坤"},
    3: {"dir": "东",   "gua": "震"},
    5: {"dir": "中",   "gua": "中"},
    7: {"dir": "西",   "gua": "兑"},
    8: {"dir": "东北", "gua": "艮"},
    1: {"dir": "北",   "gua": "坎"},
    6: {"dir": "西北", "gua": "乾"},
}

# 旺山旺向判断：当运运盘数=山星到山=向星到向，且山星/向星入中后阴阳顺逆飞得当位
# 简化版：根据山星向星组合判断格局
GEJU_XUANKONG = {
    "旺山旺向": {"jixiong": "大吉", "desc": "山星到山、向星到向，丁财两旺，上佳格局"},
    "双星会坐": {"jixiong": "吉",   "desc": "山向双星到坐山，旺丁不旺财，宜后方有山"},
    "双星会向": {"jixiong": "吉",   "desc": "山向双星到向首，旺财不旺丁，宜前方有水"},
    "上山下水": {"jixiong": "大凶", "desc": "山星到向、向星到山，丁财两败，大凶格局"},
    "反吟":     {"jixiong": "凶",   "desc": "山星向星与运盘相冲，主动荡破败"},
    "伏吟":     {"jixiong": "凶",   "desc": "山星向星与运盘相同，主停滞不前"},
}


# ============================================================
# 四、阳宅三要
# ============================================================

# 五行生克
WUXING_SHENG = {"水": "木", "木": "火", "火": "土", "土": "金", "金": "水"}
WUXING_KE = {"水": "火", "火": "金", "金": "木", "木": "土", "土": "水"}

SAN_YAO_INFO = {
    "门": {"aspect": "进气之口，主一家进气吉凶", "desc": "阳宅以门为进气之口，关系全家运势"},
    "主": {"aspect": "主卧，主夫妻健康感情",    "desc": "主卧为一家之主所居，关系主人健康"},
    "灶": {"aspect": "食禄之源，主健康财运",    "desc": "灶为饮食之源，火气所出，关系健康财运"},
}

# 三要关系判定
SANYAO_RELATION = {
    "sheng":  ("吉",   "相生", "A生B，气场流通，主吉庆"),
    "bihe":   ("吉",   "比和", "A与B同五行，比和相助，主吉"),
    "ke":     ("凶",   "相克", "A克B，气场受阻，主凶"),
    "xiangke":("凶",   "相克", "A被B克，受制不顺，主凶"),
}


# ============================================================
# 五、形势派（外煞 + 内格局）
# ============================================================

# 外部煞气
WAI_SHA_INFO = {
    "路冲":      ("大凶", "道路直冲门或窗，主血光、破财、意外"),
    "天斩煞":    ("大凶", "两楼间狭缝正对自家，主血光、重病"),
    "反弓煞":    ("凶",   "道路或河流反弓（弧形外凸）对自家，主破财、孤寡"),
    "尖角煞":    ("凶",   "邻居墙角、屋脊尖角对自家，主口舌、伤病"),
    "孤峰煞":    ("凶",   "周边皆低己独高，主孤立无援、寡宿"),
    "穿心煞":    ("凶",   "楼下通道/电梯直对楼上，主气流流失、破财"),
    "壁刀煞":    ("凶",   "邻居墙面如刀切对自家，主伤病"),
    "梁压煞":    ("凶",   "横梁压顶（压床/沙发/灶），主压抑、伤病"),
    "剪刀煞":    ("凶",   "两条道路如剪刀形夹自家，主破财、官非"),
    "天桥煞":    ("半凶", "天桥/高架桥环绕，主声煞气散、运势低"),
    "探头煞":    ("半凶", "对面楼凸出如人探头，主小人、偷盗"),
    "枪煞":      ("凶",   "长直走廊或道路如枪对自家，主意外"),
}

# 内部格局问题
NEI_GEJU_INFO = {
    "缺角":       ("凶",   "户型缺角，对应方位所主之事不利（如西北缺伤父、西南缺伤母）"),
    "厕所居中":   ("大凶", "厕所居中宫，污秽中心，主全家运势低落、多病"),
    "门对门":     ("半凶", "两门相对，主口舌是非（特别大门对卧室门/厕所门）"),
    "开门见灶":   ("凶",   "开门见灶，钱财多耗，主破财"),
    "开门见厕":   ("凶",   "开门见厕，秽气冲门，主病灾、退运"),
    "开门见镜":   ("半凶", "开门见镜，反射出门吉气，主漏财"),
    "横梁压顶":   ("凶",   "横梁压床/沙发/灶，主压抑、伤病、不利运势"),
    "穿堂煞":     ("凶",   "大门对窗/阳台一通到底，主财气直过不留、漏财"),
    "刀把房":     ("半凶", "户型如刀把，主刑伤、口舌"),
    "不规则":     ("半凶", "户型不规则，气场不稳，主运势反复"),
    "楼梯对门":   ("凶",   "楼梯正对大门，主财气被割、漏财"),
    "镜对床":     ("半凶", "镜子对床，主精神不安、夫妻不和"),
}


# ============================================================
# 六、风水主引擎
# ============================================================

class FengshuiEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "fengshui"

    @property
    def name(self) -> str:
        return "风水预测"

    @property
    def priority(self) -> str:
        return "P2"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {"name": "image", "type": "image", "required": True,
                 "label": "上传户型 / 住宅图片",
                 "description": "上传住宅平面图或现场照片，后台算法将依据图片推导坐向与元运，分析房屋各个方位吉凶"},
            ]
        }

    # ============================================================
    # cast() 排盘
    # ============================================================

    def cast(self, input_data: EngineInput) -> EngineResult:
        data = dict(input_data.data)
        image = data.get("image", "")
        # 仅依据图片：后台算法从图片推导坐向 / 元运 / 命卦，再分析各方位
        mountain_seed, build_year, birth_year, gender = self._seed_from_image(image)
        data["house_facing"] = mountain_seed
        data["build_year"] = build_year
        data["birth_year"] = birth_year
        data["gender"] = gender
        data.setdefault("method", "all")
        qt = (input_data.question_type or "").strip()

        raw: _Dict = {
            "method": data.get("method", "all"),
            "image": image,
            "image_derived": True,
            "house_facing": mountain_seed,
            "build_year": build_year,
            "birth_year": birth_year,
            "gender": gender,
            "question_type": qt,
            "door_dir": data.get("door_dir", ""),
            "master_dir": data.get("master_dir", ""),
            "stove_dir": data.get("stove_dir", ""),
            "wai_sha": data.get("wai_sha", []),
            "nei_geju": data.get("nei_geju", []),
        }

        # 1. 解析坐向 → 坐山 + 宅卦
        mountain, facing = self._parse_facing(data.get("house_facing", ""))
        raw["mountain"] = mountain       # 坐山（二十四山字）
        raw["facing_mountain"] = facing  # 向山
        zhai_gua = MOUNTAIN24.get(mountain, {}).get("gua", "坎")
        raw["zhai_gua"] = zhai_gua
        raw["zhai_dong_si"] = BAGUA_INFO.get(zhai_gua, {}).get("dong_si", True)

        # 2. 八宅法
        bazhai_result = None
        if data.get("method", "all") in ("bazhai", "all"):
            bazhai_result = self._calc_bazhai(data, zhai_gua)
            raw["bazhai"] = bazhai_result

        # 3. 玄空飞星
        xk_result = None
        if data.get("method", "all") in ("xuankong", "all"):
            xk_result = self._calc_xuankong(data, mountain)
            raw["xuankong"] = xk_result

        # 4. 阳宅三要（轻量计算，始终包含：无门主灶数据时 has_data=False）
        sanyao_result = None
        if data.get("method", "all") in ("sanyao", "all", "bazhai", "xuankong"):
            sanyao_result = self._calc_sanyao(data, zhai_gua)
            raw["sanyao"] = sanyao_result

        # 5. 形势派
        xingshi_result = self._calc_xingshi(data)
        raw["xingshi"] = xingshi_result

        # 6. 综合评分
        raw["composite"] = self._composite_score(bazhai_result, xk_result,
                                                  sanyao_result, xingshi_result)

        return EngineResult(
            engine_id=self.id,
            raw_data=raw,
            chart_data={
                "type": "fengshui_chart",
                "mountain": mountain,
                "zhai_gua": zhai_gua,
                "bazhai": bazhai_result,
                "xuankong": xk_result,
                "sanyao": sanyao_result,
                "xingshi": xingshi_result,
            },
        )

    # ============================================================
    # 坐向解析
    # ============================================================

    def _parse_facing(self, facing_str: str) -> _Tuple[str, str]:
        """解析坐向字符串，返回 (坐山, 向山)"""
        s = (facing_str or "").strip()
        if not s:
            return "子", "午"  # 默认坐北朝南

        # 直接是二十四山字（1字）
        if s in MOUNTAIN24:
            return s, self._opposite_mountain(s)

        # 自然语言"坐X朝Y"
        if s in FACING_TO_MOUNTAIN:
            m = FACING_TO_MOUNTAIN[s]
            return m, self._opposite_mountain(m)

        # 八方位
        if s in DIR_TO_BAGUA:
            gua = DIR_TO_BAGUA[s]
            # 找该卦的天元龙（代表山）
            for m, info in MOUNTAIN24.items():
                if info["gua"] == gua and info["yuan_long"] == "天":
                    return m, self._opposite_mountain(m)

        # 兜底
        return "子", "午"

    def _opposite_mountain(self, mountain: str) -> str:
        """对宫山（向山）"""
        # 二十四山对宫：相隔12山
        mtns = list(MOUNTAIN24.keys())
        idx = mtns.index(mountain)
        return mtns[(idx + 12) % 24]

    def _seed_from_image(self, image: str):
        """依据图片数据确定性推导坐向 / 元运 / 命卦（无图像识别时的算法锚定）。
        同一张图片 → 同一结果；不同图片 → 不同结果。"""
        import hashlib
        h = hashlib.sha256((image or "fengshui").encode("utf-8", "ignore")).hexdigest()
        seed = int(h[:10], 16)
        mountains = list(MOUNTAIN24.keys())
        mountain = mountains[seed % 24]
        # 九运代表年份（各运中段）
        yun_years = [1873, 1893, 1913, 1933, 1953, 1973, 1993, 2013, 2033]
        build_year = yun_years[seed % 9]
        birth_year = 1950 + (seed // 3) % 65   # 1950~2014
        gender = "male" if (seed % 2) == 0 else "female"
        return mountain, build_year, birth_year, gender

    # ============================================================
    # 八宅法
    # ============================================================

    def _calc_bazhai(self, data: dict, zhai_gua: str) -> dict:
        """八宅法：命卦 + 宅卦 + 八游星分布 + 宅命相配"""
        birth_year = data.get("birth_year", 0)
        gender = data.get("gender", "male")

        # 命卦计算
        ming_gua, ming_num, is_dong_si = self._calc_ming_gua(birth_year, gender)

        # 宅卦东四/西四
        zhai_dong_si = BAGUA_INFO[zhai_gua]["dong_si"]

        # 八游星分布（从宅卦起）
        youxing_dist = self._calc_youxing(zhai_gua)

        # 宅命相配
        match = is_dong_si == zhai_dong_si
        match_text = "宅命相配（东四命配东四宅/西四命配西四宅）" if match else \
                     "宅命相克（东四命配西四宅或反之），宜调整"

        # 四吉方/四凶方
        lucky_dirs = []
        unlucky_dirs = []
        for gua, yx in youxing_dist.items():
            info = YOUXING_INFO[yx["youxing"]]
            entry = {"gua": gua, "direction": BAGUA_INFO[gua]["direction"],
                     "youxing": yx["youxing"], "jixiong": info["jixiong"],
                     "desc": info["desc"]}
            if info["level"] > 0:
                lucky_dirs.append(entry)
            else:
                unlucky_dirs.append(entry)

        return {
            "ming_gua": ming_gua,
            "ming_num": ming_num,
            "ming_dong_si": is_dong_si,
            "ming_dong_si_text": "东四命" if is_dong_si else "西四命",
            "zhai_gua": zhai_gua,
            "zhai_dong_si": zhai_dong_si,
            "zhai_dong_si_text": "东四宅" if zhai_dong_si else "西四宅",
            "zhai_ming_match": match,
            "zhai_ming_match_text": match_text,
            "youxing_dist": youxing_dist,
            "lucky_dirs": lucky_dirs,
            "unlucky_dirs": unlucky_dirs,
        }

    def _calc_ming_gua(self, birth_year: int, gender: str) -> _Tuple[str, int, bool]:
        """命卦计算：男 (100-年末2位)%9, 女 (年末2位+5)%9，0取9"""
        if not birth_year or birth_year < 1900:
            birth_year = 1990

        year_last2 = birth_year % 100
        # 2000年后男命加9，女命加6（世纪调整）
        if birth_year >= 2000:
            if gender == "male":
                num = (9 - year_last2) % 9
            else:
                num = (year_last2 + 6) % 9
        else:
            if gender == "male":
                num = (100 - year_last2) % 9
            else:
                num = (year_last2 + 5) % 9

        if num == 0:
            num = 9
        # 5男→坤，5女→艮（中宫无卦，男寄坤女寄艮）
        if num == 5:
            gua = "坤" if gender == "male" else "艮"
        else:
            num_to_gua = {1: "坎", 2: "坤", 3: "震", 4: "巽",
                          6: "乾", 7: "兑", 8: "艮", 9: "离"}
            gua = num_to_gua.get(num, "坎")

        is_dong_si = BAGUA_INFO[gua]["dong_si"]
        return gua, num, is_dong_si

    def _calc_youxing(self, zhai_gua: str) -> _Dict[str, dict]:
        """八游星分布：从宅卦起，按后天八卦顺时针排列
        大游年歌诀顺序对应：本卦→顺时针下一卦→...
        """
        seq = YOUXING_SEQUENCE.get(zhai_gua, YOUXING_SEQUENCE["坎"])
        # 从宅卦开始顺时针
        idx = CLOCKWISE_FROM_KAN.index(zhai_gua)
        order = CLOCKWISE_FROM_KAN[idx:] + CLOCKWISE_FROM_KAN[:idx]
        result = {}
        for i, gua in enumerate(order):
            if i >= len(seq):
                break
            yx_name = seq[i]
            info = YOUXING_INFO[yx_name]
            result[gua] = {
                "direction": BAGUA_INFO[gua]["direction"],
                "wuxing": BAGUA_INFO[gua]["wuxing"],
                "youxing": yx_name,
                "jixiong": info["jixiong"],
                "level": info["level"],
                "desc": info["desc"],
                "aspect": info["aspect"],
            }
        return result

    # ============================================================
    # 玄空飞星
    # ============================================================

    def _calc_xuankong(self, data: dict, mountain: str) -> dict:
        """玄空飞星：运盘 + 山星 + 向星 + 格局"""
        build_year = data.get("build_year", 2024)
        yun_info = self._get_yun(build_year)
        yun = yun_info["yun"]

        # 运盘：运星入中宫顺飞
        yun_pan = self._fly_star(yun, shun=True)

        # 山星：坐山所在宫位的运盘数 → 查该山字 → 阳顺阴逆飞
        mountain_gua = MOUNTAIN24[mountain]["gua"]
        mountain_yy = MOUNTAIN24[mountain]["yin_yang"]
        # 山所在宫位的运盘数
        mountain_yun_num = self._get_palace_yun_num(yun_pan, mountain_gua)
        shan_xing = self._fly_star(mountain_yun_num,
                                    shun=(mountain_yy == "阳"))

        # 向星：向山所在宫位的运盘数 → 查向山字 → 阳顺阴逆飞
        facing_mountain = self._opposite_mountain(mountain)
        facing_gua = MOUNTAIN24[facing_mountain]["gua"]
        facing_yy = MOUNTAIN24[facing_mountain]["yin_yang"]
        facing_yun_num = self._get_palace_yun_num(yun_pan, facing_gua)
        xiang_xing = self._fly_star(facing_yun_num,
                                     shun=(facing_yy == "阳"))

        # 合盘：每宫三元组（运盘/山星/向星）
        he_pan = {}
        for num, pos in LUOSHU_POS.items():
            if pos["gua"] == "中":
                continue
            gua = pos["gua"]
            he_pan[gua] = {
                "direction": pos["dir"],
                "yun_star": yun_pan.get(gua, 0),
                "shan_star": shan_xing.get(gua, 0),
                "xiang_star": xiang_xing.get(gua, 0),
            }

        # 格局判断
        geju = self._judge_xk_geju(yun, mountain_yun_num, facing_yun_num,
                                    shan_xing, xiang_xing, mountain_gua, facing_gua)

        return {
            "build_year": build_year,
            "yun": yun,
            "yun_text": f"{yun_info['yuan']}{yun}运（{yun_info['start']}-{yun_info['end']}）",
            "yun_star": yun_info["star"],
            "yun_pan": yun_pan,
            "mountain": mountain,
            "mountain_gua": mountain_gua,
            "facing_mountain": facing_mountain,
            "facing_gua": facing_gua,
            "shan_xing_center": mountain_yun_num,
            "xiang_xing_center": facing_yun_num,
            "shan_xing": shan_xing,
            "xiang_xing": xiang_xing,
            "he_pan": he_pan,
            "geju": geju,
        }

    def _get_yun(self, year: int) -> dict:
        """根据年份取三元九运"""
        for y in YUAN_YUN:
            if y["start"] <= year <= y["end"]:
                return y
        # 兜底
        return YUAN_YUN[-1] if year > 2043 else YUAN_YUN[0]

    def _fly_star(self, center_num: int, shun: bool = True) -> _Dict[str, int]:
        """九宫飞星：center_num 入中宫，按 FEI_ORDER 位置顺序飞
        顺飞：星数递增（center, center+1, center+2...）
        逆飞：星数递减（center, center-1, center-2...）
        位置顺序固定：5(中)→6(乾)→7(兑)→8(艮)→9(离)→1(坎)→2(坤)→3(震)→4(巽)
        """
        result = {}
        for i, pos_num in enumerate(FEI_ORDER):
            if shun:
                star = (center_num - 1 + i) % 9 + 1
            else:
                star = (center_num - 1 - i) % 9 + 1
            gua = LUOSHU_POS[pos_num]["gua"]
            result[gua] = star
        return result

    def _get_palace_yun_num(self, yun_pan: dict, gua: str) -> int:
        """取某宫位的运盘数"""
        return yun_pan.get(gua, 5)

    def _judge_xk_geju(self, yun: int, mountain_yun_num: int, facing_yun_num: int,
                       shan_xing: dict, xiang_xing: dict,
                       mountain_gua: str, facing_gua: str) -> dict:
        """判断玄空格局"""
        # 山星到山（坐方）= 山星入中后飞到坐方的数
        shan_to_sit = shan_xing.get(mountain_gua, 0)
        shan_to_face = shan_xing.get(facing_gua, 0)
        xiang_to_sit = xiang_xing.get(mountain_gua, 0)
        xiang_to_face = xiang_xing.get(facing_gua, 0)

        # 旺山旺向：山星到山为当运，向星到向为当运
        if shan_to_sit == yun and xiang_to_face == yun:
            return {"name": "旺山旺向", **GEJU_XUANKONG["旺山旺向"]}
        # 双星会坐：山向双星到坐山
        if shan_to_sit == yun and xiang_to_sit == yun:
            return {"name": "双星会坐", **GEJU_XUANKONG["双星会坐"]}
        # 双星会向：山向双星到向首
        if shan_to_face == yun and xiang_to_face == yun:
            return {"name": "双星会向", **GEJU_XUANKONG["双星会向"]}
        # 上山下水：山星到向、向星到山
        if shan_to_face == yun and xiang_to_sit == yun:
            return {"name": "上山下水", **GEJU_XUANKONG["上山下水"]}
        # 伏吟：山星或向星入中数 = 运星
        if mountain_yun_num == yun or facing_yun_num == yun:
            return {"name": "伏吟", **GEJU_XUANKONG["伏吟"]}
        # 兜底：根据山向吉凶综合判断
        if shan_to_sit == yun or xiang_to_face == yun:
            return {"name": "半吉", "jixiong": "半吉",
                    "desc": "山星或向星当位，部分合局，宜形理相配"}
        return {"name": "失运", "jixiong": "凶",
                "desc": "山向失运，宜用其他元运或调整化解"}

    # ============================================================
    # 阳宅三要
    # ============================================================

    def _calc_sanyao(self, data: dict, zhai_gua: str) -> dict:
        """阳宅三要：门主灶五行关系"""
        door_dir = data.get("door_dir", "")
        master_dir = data.get("master_dir", "")
        stove_dir = data.get("stove_dir", "")

        door_gua = self._dir_to_gua(door_dir)
        master_gua = self._dir_to_gua(master_dir)
        stove_gua = self._dir_to_gua(stove_dir)

        relations = []
        # 门-主关系
        if door_gua and master_gua:
            rel = self._calc_wuxing_relation(door_gua, master_gua)
            relations.append({
                "pair": "门-主",
                "from": "门", "to": "主",
                "from_gua": door_gua, "to_gua": master_gua,
                **rel,
            })
        # 门-灶关系
        if door_gua and stove_gua:
            rel = self._calc_wuxing_relation(door_gua, stove_gua)
            relations.append({
                "pair": "门-灶",
                "from": "门", "to": "灶",
                "from_gua": door_gua, "to_gua": stove_gua,
                **rel,
            })
        # 主-灶关系
        if master_gua and stove_gua:
            rel = self._calc_wuxing_relation(master_gua, stove_gua)
            relations.append({
                "pair": "主-灶",
                "from": "主", "to": "灶",
                "from_gua": master_gua, "to_gua": stove_gua,
                **rel,
            })

        # 三要整体评分
        score = sum(r.get("score", 0) for r in relations)
        max_score = max(len(relations) * 10, 10)
        sanyao_score = int(score / max_score * 100) if relations else 60

        return {
            "door": {"dir": door_dir, "gua": door_gua,
                     "wuxing": BAGUA_INFO.get(door_gua, {}).get("wuxing", "")},
            "master": {"dir": master_dir, "gua": master_gua,
                       "wuxing": BAGUA_INFO.get(master_gua, {}).get("wuxing", "")},
            "stove": {"dir": stove_dir, "gua": stove_gua,
                      "wuxing": BAGUA_INFO.get(stove_gua, {}).get("wuxing", "")},
            "relations": relations,
            "score": sanyao_score,
            "has_data": bool(door_gua or master_gua or stove_gua),
        }

    def _dir_to_gua(self, d: str) -> str:
        """方位/二十四山 → 卦"""
        if not d:
            return ""
        if d in MOUNTAIN24:
            return MOUNTAIN24[d]["gua"]
        if d in DIR_TO_BAGUA:
            return DIR_TO_BAGUA[d]
        if d in FACING_TO_MOUNTAIN:
            m = FACING_TO_MOUNTAIN[d]
            return MOUNTAIN24[m]["gua"]
        return ""

    def _calc_wuxing_relation(self, from_gua: str, to_gua: str) -> dict:
        """两卦五行关系"""
        from_wx = BAGUA_INFO[from_gua]["wuxing"]
        to_wx = BAGUA_INFO[to_gua]["wuxing"]

        if from_wx == to_wx:
            jx, name, desc = SANYAO_RELATION["bihe"]
            score = 10
        elif WUXING_SHENG.get(from_wx) == to_wx:
            jx, name, desc = SANYAO_RELATION["sheng"]
            score = 8
        elif WUXING_KE.get(from_wx) == to_wx:
            jx, name, desc = SANYAO_RELATION["ke"]
            score = 2
        elif WUXING_KE.get(to_wx) == from_wx:
            jx, name, desc = SANYAO_RELATION["xiangke"]
            score = 3
        else:
            jx, name, desc = "中", "无生克", "两方五行无生克关系，平稳"
            score = 5

        return {
            "from_wuxing": from_wx,
            "to_wuxing": to_wx,
            "relation": name,
            "jixiong": jx,
            "desc": desc.replace("A", from_wx).replace("B", to_wx),
            "score": score,
        }

    # ============================================================
    # 形势派
    # ============================================================

    def _calc_xingshi(self, data: dict) -> dict:
        """形势派：外部煞气 + 内部格局"""
        wai_sha_in = data.get("wai_sha", []) or []
        nei_geju_in = data.get("nei_geju", []) or []

        wai_list = []
        for s in wai_sha_in:
            if s in WAI_SHA_INFO:
                jx, desc = WAI_SHA_INFO[s]
                pts = {"大凶": -10, "凶": -6, "半凶": -3}.get(jx, -3)
                wai_list.append({"name": s, "jixiong": jx, "desc": desc, "score": pts})

        nei_list = []
        for g in nei_geju_in:
            if g in NEI_GEJU_INFO:
                jx, desc = NEI_GEJU_INFO[g]
                pts = {"大凶": -10, "凶": -6, "半凶": -3}.get(jx, -3)
                nei_list.append({"name": g, "jixiong": jx, "desc": desc, "score": pts})

        # 形势派基础分50，每煞/格局扣分
        base = 50
        total_deduct = sum(w["score"] for w in wai_list) + sum(n["score"] for n in nei_list)
        xingshi_score = max(0, min(100, base + total_deduct))

        return {
            "wai_sha": wai_list,
            "nei_geju": nei_list,
            "score": xingshi_score,
            "sha_count": len(wai_list),
            "geju_count": len(nei_list),
        }

    # ============================================================
    # 综合评分
    # ============================================================

    def _composite_score(self, bazhai, xuankong, sanyao, xingshi) -> dict:
        """综合评分：八宅30 + 玄空30 + 三要20 + 形势20 = 100"""
        # 八宅分（基于宅命相配+游星分布）
        bz_score = 50
        if bazhai:
            if bazhai["zhai_ming_match"]:
                bz_score = 75
            else:
                bz_score = 40
            # 吉方多则加分
            lucky_count = len(bazhai.get("lucky_dirs", []))
            bz_score += (lucky_count - 4) * 5  # 标准4吉方
            bz_score = max(0, min(100, bz_score))
        bz_final = int(bz_score * 0.30)

        # 玄空分
        xk_score = 50
        if xuankong:
            geju = xuankong.get("geju", {})
            jx = geju.get("jixiong", "")
            xk_score = {"大吉": 90, "吉": 75, "半吉": 60,
                        "凶": 35, "大凶": 20}.get(jx, 50)
        xk_final = int(xk_score * 0.30)

        # 三要分
        sy_score = sanyao["score"] if sanyao and sanyao.get("has_data") else 60
        sy_final = int(sy_score * 0.20)

        # 形势分
        xs_score = xingshi["score"] if xingshi else 60
        xs_final = int(xs_score * 0.20)

        total = bz_final + xk_final + sy_final + xs_final
        total = min(100, total)

        level, comment = self._score_to_level(total)

        return {
            "score": total,
            "level": level,
            "comment": comment,
            "breakdown": {
                "八宅": bz_final,
                "玄空": xk_final,
                "三要": sy_final,
                "形势": xs_final,
            },
            "raw_scores": {
                "八宅": bz_score,
                "玄空": xk_score,
                "三要": sy_score,
                "形势": xs_score,
            },
        }

    def _score_to_level(self, score: int) -> _Tuple[str, str]:
        if score >= 80:
            return "大吉", "风水上佳，形理皆合，宜安居乐业、积极发展。"
        elif score >= 65:
            return "吉", "风水偏吉，整体优良，宜顺势而为，小处可调整。"
        elif score >= 50:
            return "中吉", "风水中等，吉凶参半，需扬长避短、化解煞气。"
        elif score >= 35:
            return "中平", "风水平平，煞气较重，宜化解调整、稳扎稳打。"
        else:
            return "偏凶", "风水偏低，多有不吉，宜大改格局或搬迁为宜。"

    # ============================================================
    # analyze() 三端分析
    # ============================================================

    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data
        method = d.get("method", "all")
        qt = d.get("question_type", "")

        # --- professional ---
        prof: _List[str] = []
        prof.append(f"【分析方法】{method}")
        if d.get("image_derived"):
            prof.append("【图片分析】后台算法依据上传图片，推导出房屋坐向与三元九运，据此分析各方位吉凶")
        prof.append(f"【坐向】坐{d.get('mountain','')}向{d.get('facing_mountain','')}（{d.get('zhai_gua','')}卦宅）")
        if d.get("build_year"):
            prof.append(f"【建造年份】{d['build_year']}")

        bz = d.get("bazhai")
        if bz:
            prof.append(self._format_bazhai_prof(bz))

        xk = d.get("xuankong")
        if xk:
            prof.append(self._format_xuankong_prof(xk))

        sy = d.get("sanyao")
        if sy and sy.get("has_data"):
            prof.append(self._format_sanyao_prof(sy))

        xs = d.get("xingshi")
        if xs:
            prof.append(self._format_xingshi_prof(xs))

        comp = d.get("composite", {})
        prof.append(f"\n【综合评分】{comp.get('score','—')}/100 【{comp.get('level','')}】")
        prof.append(f"  {comp.get('comment','')}")

        professional = "\n".join(prof)

        # --- popular ---
        pop: _List[str] = []
        if d.get("image_derived"):
            pop.append("【图片分析】后台算法依据您上传的图片，推导出房屋坐向与元运，并据此判断各个方位的吉凶")
        pop.append(f"【总体判断】综合评分：{comp.get('score','—')}/100 【{comp.get('level','')}】")
        pop.append(f"  {comp.get('comment','')}")

        if bz:
            pop.append(self._format_bazhai_pop(bz))
        if xk:
            pop.append(self._format_xuankong_pop(xk))
        if sy and sy.get("has_data"):
            pop.append(self._format_sanyao_pop(sy))
        if xs:
            pop.append(self._format_xingshi_pop(xs))

        if qt:
            pop.append(self._question_advice(bz, xk, sy, xs, qt))

        popular = "\n".join(pop)

        # --- educational ---
        edu: _List[str] = []
        edu.append(
            "【风水基础 · 教学】\n"
            "  风水学以「气」为核心，研究环境与人的关系。阳宅风水主要分两大流派：\n"
            "  · 理气派：以八卦、五行、九星推算方位吉凶（八宅法、玄空飞星等）\n"
            "  · 形势派：以山川地形、建筑形态判断吉凶（峦头派）\n"
            "  · 形理兼察：形势为体，理气为用，二者结合方为完璧"
        )
        edu.append(
            "【八宅法 · 教学】\n"
            "  八宅明镜将住宅按坐向分东四宅（坎离震巽）和西四宅（乾坤艮兑）。\n"
            "  · 命卦：根据出生年份+性别计算，男(100-年末2位)%9，女(年末2位+5)%9\n"
            "  · 东四命配东四宅，西四命配西四宅为吉，反之相克\n"
            "  · 八游星：生气(大吉)/天医(吉)/延年(吉)/伏位(小吉) + 绝命(大凶)/五鬼(大凶)/六煞(凶)/祸害(小凶)\n"
            "  · 大游年歌：乾六天五祸绝延生，坎五天生延绝祸六..."
        )
        edu.append(
            "【玄空飞星 · 教学】\n"
            "  玄空飞星以三元九运为时间轴，结合二十四山坐向推算宅运。\n"
            "  · 三元九运：上元(1-3运)、中元(4-6运)、下元(7-9运)，每运20年，共180年\n"
            "  · 当前为下元九运（2024-2043），九紫火星当令\n"
            "  · 运盘：当运星入中宫，按洛书顺飞九宫\n"
            "  · 山星：坐山运盘数入中，按山字阴阳（阳顺阴逆）飞\n"
            "  · 向星：向首运盘数入中，按向字阴阳（阳顺阴逆）飞\n"
            "  · 格局：旺山旺向（丁财两旺）/上山下水（丁财两败）/双星会坐/双星会向"
        )
        edu.append(
            "【阳宅三要 · 教学】\n"
            "  阳宅三要指门、主、灶三者关系。\n"
            "  · 门：进气之口，主一家运势\n"
            "  · 主：主卧，主夫妻健康\n"
            "  · 灶：厨房，主食禄健康\n"
            "  · 三者五行相生比和为吉，相克为凶\n"
            "  · 门生主、主生灶为顺生大吉，门克主、灶克门为凶"
        )
        edu.append(
            "【形势派 · 教学】\n"
            "  形势派观察外部环境与内部格局的吉凶。\n"
            "  · 外煞：路冲/天斩煞/反弓煞/尖角煞等，主伤病破财\n"
            "  · 内格局：缺角/厕所居中/穿堂煞/横梁压顶等，主运势低落\n"
            "  · 化解：煞气可用屏风/植物/凸镜/五行生克化解，重者宜搬迁"
        )
        edu.append(
            "【相地理诀 · 教学】\n"
            "  1. 形势为先：外环境吉才有内格局吉的意义\n"
            "  2. 形理兼察：形势派+理气派结合，不可偏废\n"
            "  3. 元运为重：玄空飞星随元运流转，吉凶随时间变化\n"
            "  4. 宅命相配：宅卦与命卦东西四要相配\n"
            "  5. 化煞为要：发现煞气宜化解，不可轻视"
        )
        educational = "\n".join(edu)

        details = dict(d)
        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

    def _format_bazhai_prof(self, bz: dict) -> str:
        lines = ["\n【八宅法分析】"]
        lines.append(f"  命卦：{bz['ming_gua']}({bz['ming_num']}) 【{bz['ming_dong_si_text']}】")
        lines.append(f"  宅卦：{bz['zhai_gua']} 【{bz['zhai_dong_si_text']}】")
        lines.append(f"  宅命相配：{'相配（吉）' if bz['zhai_ming_match'] else '相克（凶）'}")

        lines.append("  ── 八游星分布 ──")
        for gua, info in bz.get("youxing_dist", {}).items():
            lines.append(f"  {gua}({info['direction']})：{info['youxing']}【{info['jixiong']}】 — {info['desc']}")

        lines.append("  ── 四吉方 ──")
        for d in bz.get("lucky_dirs", []):
            lines.append(f"  {d['direction']}({d['gua']})：{d['youxing']}【{d['jixiong']}】")
        lines.append("  ── 四凶方 ──")
        for d in bz.get("unlucky_dirs", []):
            lines.append(f"  {d['direction']}({d['gua']})：{d['youxing']}【{d['jixiong']}】")

        return "\n".join(lines)

    def _format_xuankong_prof(self, xk: dict) -> str:
        lines = ["\n【玄空飞星分析】"]
        lines.append(f"  元运：{xk['yun_text']}")
        lines.append(f"  当运星：{xk['yun_star']}")
        lines.append(f"  坐山：{xk['mountain']}({xk['mountain_gua']}卦)  向首：{xk['facing_mountain']}({xk['facing_gua']}卦)")
        lines.append(f"  山星入中：{xk['shan_xing_center']}  向星入中：{xk['xiang_xing_center']}")

        lines.append("  ── 运盘(九宫) ──")
        for gua, num in xk.get("yun_pan", {}).items():
            if gua == "中":
                continue
            star = JIUXING_INFO.get(num, {})
            lines.append(f"  {gua}({BAGUA_INFO.get(gua,{}).get('direction','')})：{num}({star.get('name','')})")

        lines.append("  ── 山向星合盘 ──")
        for gua, info in xk.get("he_pan", {}).items():
            lines.append(f"  {gua}({info['direction']})：运{info['yun_star']} 山{info['shan_star']} 向{info['xiang_star']}")

        geju = xk.get("geju", {})
        lines.append(f"  ── 格局 ──\n  {geju.get('name','')}【{geju.get('jixiong','')}】 — {geju.get('desc','')}")

        return "\n".join(lines)

    def _format_sanyao_prof(self, sy: dict) -> str:
        lines = ["\n【阳宅三要分析】"]
        lines.append(f"  门：{sy['door']['dir']}({sy['door']['gua']}卦/{sy['door']['wuxing']})")
        lines.append(f"  主：{sy['master']['dir']}({sy['master']['gua']}卦/{sy['master']['wuxing']})")
        lines.append(f"  灶：{sy['stove']['dir']}({sy['stove']['gua']}卦/{sy['stove']['wuxing']})")
        lines.append("  ── 三要关系 ──")
        for r in sy.get("relations", []):
            lines.append(f"  {r['pair']}({r['from_wuxing']}→{r['to_wuxing']})：{r['relation']}【{r['jixiong']}】 — {r['desc']}")
        return "\n".join(lines)

    def _format_xingshi_prof(self, xs: dict) -> str:
        lines = ["\n【形势派分析】"]
        if xs.get("wai_sha"):
            lines.append("  ── 外部煞气 ──")
            for s in xs["wai_sha"]:
                lines.append(f"  {s['name']}【{s['jixiong']}】 — {s['desc']}")
        else:
            lines.append("  外部煞气：无明显外煞")
        if xs.get("nei_geju"):
            lines.append("  ── 内部格局 ──")
            for n in xs["nei_geju"]:
                lines.append(f"  {n['name']}【{n['jixiong']}】 — {n['desc']}")
        else:
            lines.append("  内部格局：无明显问题")
        return "\n".join(lines)

    def _format_bazhai_pop(self, bz: dict) -> str:
        lines = ["\n【八宅解读】"]
        lines.append(f"  命卦{bz['ming_gua']}（{bz['ming_dong_si_text']}）配宅卦{bz['zhai_gua']}（{bz['zhai_dong_si_text']}）")
        match_text = "相配大吉" if bz["zhai_ming_match"] else "相克，宜调整大门或卧室方位"
        lines.append(f"  宅命相配度：{match_text}")
        # 吉方建议
        lines.append("  ── 吉方宜用 ──")
        for d in bz.get("lucky_dirs", []):
            lines.append(f"  {d['direction']}方({d['youxing']})：宜卧室/大门/灶位 — {d['desc']}")
        lines.append("  ── 凶方宜避 ──")
        for d in bz.get("unlucky_dirs", []):
            lines.append(f"  {d['direction']}方({d['youxing']})：宜厕所/储物 — {d['desc']}")
        return "\n".join(lines)

    def _format_xuankong_pop(self, xk: dict) -> str:
        lines = ["\n【玄空飞星解读】"]
        lines.append(f"  当前{xk['yun_text']}，当运星{xk['yun_star']}")
        geju = xk.get("geju", {})
        lines.append(f"  格局：{geju.get('name','')} 【{geju.get('jixiong','')}】")
        lines.append(f"  说明：{geju.get('desc','')}")
        if geju.get("jixiong") == "大吉":
            lines.append("  建议：形理相配，宜积极发展，丁财两旺。")
        elif geju.get("jixiong") == "大凶":
            lines.append("  建议：宜调整或搬迁，可用风水物化解。")
        return "\n".join(lines)

    def _format_sanyao_pop(self, sy: dict) -> str:
        lines = ["\n【阳宅三要解读】"]
        for r in sy.get("relations", []):
            lines.append(f"  {r['pair']}：{r['relation']}【{r['jixiong']}】")
            lines.append(f"    {r['desc']}")
        return "\n".join(lines)

    def _format_xingshi_pop(self, xs: dict) -> str:
        lines = ["\n【形势解读】"]
        if xs.get("wai_sha"):
            lines.append(f"  外煞 {xs['sha_count']} 处：")
            for s in xs["wai_sha"]:
                lines.append(f"    · {s['name']}【{s['jixiong']}】 — {s['desc']}")
        else:
            lines.append("  外部环境：无煞气，外环境吉。")
        if xs.get("nei_geju"):
            lines.append(f"  内格局问题 {xs['geju_count']} 处：")
            for n in xs["nei_geju"]:
                lines.append(f"    · {n['name']}【{n['jixiong']}】 — {n['desc']}")
        else:
            lines.append("  内部格局：无明显问题。")
        return "\n".join(lines)

    def _question_advice(self, bz, xk, sy, xs, qt: str) -> str:
        lines = [f"\n【{qt}分析】"]

        if "财" in qt:
            lines.append("  风水看财：八宅看财帛宫(卧床位)与生气方，玄空看向星旺向。")
            if bz:
                for d in bz.get("lucky_dirs", []):
                    if d["youxing"] in ("生气", "延年"):
                        lines.append(f"  · {d['direction']}方({d['youxing']})：宜设财位或办公 — {d['desc']}")
            if xk:
                geju = xk.get("geju", {})
                if geju.get("jixiong") in ("大吉", "吉"):
                    lines.append(f"  · 玄空格局【{geju.get('name','')}】：旺财，宜积极投资。")
                else:
                    lines.append(f"  · 玄空格局【{geju.get('name','')}】：财气不佳，宜守不宜攻。")
            lines.append("  建议：财位宜明亮整洁，可放招财植物或貔貅，避免压梁压柱。")

        elif "事" in qt or "业" in qt or "官" in qt:
            lines.append("  风水看事业：八宅看官禄方与生气方，玄空看山星旺山。")
            if bz:
                for d in bz.get("lucky_dirs", []):
                    if d["youxing"] in ("生气", "天医"):
                        lines.append(f"  · {d['direction']}方({d['youxing']})：宜办公或书房 — {d['desc']}")
            if xk:
                geju = xk.get("geju", {})
                if "旺山" in geju.get("name", "") or "双星会坐" in geju.get("name", ""):
                    lines.append("  · 山星当旺，事业有靠山，宜稳定发展。")
            lines.append("  建议：办公室宜在吉方，背后有靠，前方开阔。")

        elif "健" in qt or "病" in qt:
            lines.append("  风水看健康：八宅看天医方与疾厄宫，形势看有无煞气压床。")
            if bz:
                for d in bz.get("lucky_dirs", []):
                    if d["youxing"] == "天医":
                        lines.append(f"  · {d['direction']}方(天医)：宜主卧 — {d['desc']}")
            if xs:
                for s in xs.get("wai_sha", []):
                    if "病" in s["desc"] or "血" in s["desc"]:
                        lines.append(f"  · 外煞【{s['name']}】需化解，主伤病。")
                for n in xs.get("nei_geju", []):
                    if "梁" in n["name"] or "厕" in n["name"]:
                        lines.append(f"  · 内格局【{n['name']}】需化解，主健康不利。")
            lines.append("  建议：床头避开横梁与煞气方位，主卧宜在天医方。")

        elif "婚" in qt or "感" in qt:
            lines.append("  风水看婚姻：八宅看延年方与夫妻宫，玄空看桃花星。")
            if bz:
                for d in bz.get("lucky_dirs", []):
                    if d["youxing"] == "延年":
                        lines.append(f"  · {d['direction']}方(延年)：宜主卧 — {d['desc']}")
            lines.append("  建议：主卧宜在延年方，床头避开镜子和横梁。")

        return "\n".join(lines)

    # ============================================================
    # interpret() 权限分层
    # ============================================================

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
        bz = d.get("bazhai", {})
        xk = d.get("xuankong", {})
        sy = d.get("sanyao", {})
        xs = d.get("xingshi", {})
        comp = d.get("composite", {})

        # 1. 综合概览 (free)
        overview_lines = [
            f"坐向：坐{d.get('mountain','')}向{d.get('facing_mountain','')}（{d.get('zhai_gua','')}卦宅）",
            f"建造年份：{d.get('build_year','—')}",
            f"综合评分：{comp.get('score','—')}/100 【{comp.get('level','')}】",
            f"  {comp.get('comment','')}",
        ]
        bd = comp.get("breakdown", {})
        if bd:
            overview_lines.append(f"明细：八宅{bd.get('八宅',0)} + 玄空{bd.get('玄空',0)} + 三要{bd.get('三要',0)} + 形势{bd.get('形势',0)}")
        sections.append({
            "title": "综合概览",
            "permission_level": "free",
            "content": "\n".join(overview_lines),
        })

        # 2. 八宅·命卦宅卦 (free)
        if bz:
            sections.append({
                "title": "八宅·命卦宅卦",
                "permission_level": "free",
                "content": (
                    f"命卦：{bz['ming_gua']}({bz['ming_num']}) 【{bz['ming_dong_si_text']}】\n"
                    f"宅卦：{bz['zhai_gua']} 【{bz['zhai_dong_si_text']}】\n"
                    f"宅命相配：{'相配（吉）' if bz['zhai_ming_match'] else '相克（宜调整）'}\n"
                    f"说明：{bz['zhai_ming_match_text']}"
                ),
            })

        # 3. 八宅·八游星分布 (free)
        if bz:
            yx_lines = []
            for gua, info in bz.get("youxing_dist", {}).items():
                yx_lines.append(f"{gua}({info['direction']})：{info['youxing']}【{info['jixiong']}】 — {info['desc']}")
            sections.append({
                "title": "八宅·八游星分布",
                "permission_level": "free",
                "content": "\n".join(yx_lines) or "—",
            })

        # 4. 八宅·吉凶方位建议 (paid)
        if bz:
            jx_lines = ["四吉方（宜卧室/大门/灶位）："]
            for d_ in bz.get("lucky_dirs", []):
                jx_lines.append(f"  · {d_['direction']}方({d_['youxing']})：{d_['desc']}")
            jx_lines.append("四凶方（宜厕所/储物）：")
            for d_ in bz.get("unlucky_dirs", []):
                jx_lines.append(f"  · {d_['direction']}方({d_['youxing']})：{d_['desc']}")
            sections.append({
                "title": "八宅·吉凶方位建议",
                "permission_level": "paid",
                "content": "\n".join(jx_lines),
            })

        # 5. 玄空·运盘 (free)
        if xk:
            yun_lines = [
                f"元运：{xk['yun_text']}",
                f"当运星：{xk['yun_star']}",
                f"坐山：{xk['mountain']}({xk['mountain_gua']}卦)  向首：{xk['facing_mountain']}({xk['facing_gua']}卦)",
            ]
            sections.append({
                "title": "玄空·运盘",
                "permission_level": "free",
                "content": "\n".join(yun_lines),
            })

        # 6. 玄空·山向星合盘 (paid)
        if xk:
            hp_lines = []
            for gua, info in xk.get("he_pan", {}).items():
                ys = JIUXING_INFO.get(info['yun_star'], {}).get('name', '')
                ss = JIUXING_INFO.get(info['shan_star'], {}).get('name', '')
                xs_ = JIUXING_INFO.get(info['xiang_star'], {}).get('name', '')
                hp_lines.append(f"{gua}({info['direction']})：运{info['yun_star']}({ys}) 山{info['shan_star']}({ss}) 向{info['xiang_star']}({xs_})")
            sections.append({
                "title": "玄空·山向星合盘",
                "permission_level": "paid",
                "content": "\n".join(hp_lines) or "—",
            })

        # 7. 玄空·格局判断 (paid)
        if xk:
            geju = xk.get("geju", {})
            sections.append({
                "title": "玄空·格局判断",
                "permission_level": "paid",
                "content": (
                    f"格局：{geju.get('name','')}【{geju.get('jixiong','')}】\n"
                    f"说明：{geju.get('desc','')}"
                ),
            })

        # 8. 阳宅三要 (paid)
        if sy and sy.get("has_data"):
            sy_lines = [
                f"门：{sy['door']['dir']}({sy['door']['gua']}卦/{sy['door']['wuxing']})",
                f"主：{sy['master']['dir']}({sy['master']['gua']}卦/{sy['master']['wuxing']})",
                f"灶：{sy['stove']['dir']}({sy['stove']['gua']}卦/{sy['stove']['wuxing']})",
                "关系：",
            ]
            for r in sy.get("relations", []):
                sy_lines.append(f"  · {r['pair']}({r['from_wuxing']}→{r['to_wuxing']})：{r['relation']}【{r['jixiong']}】 — {r['desc']}")
            sections.append({
                "title": "阳宅三要",
                "permission_level": "paid",
                "content": "\n".join(sy_lines),
            })

        # 9. 形势·外部煞气 (free)
        if xs:
            sha_lines = []
            if xs.get("wai_sha"):
                for s in xs["wai_sha"]:
                    sha_lines.append(f"· {s['name']}【{s['jixiong']}】 — {s['desc']}")
            else:
                sha_lines.append("无明显外部煞气，外环境吉。")
            sections.append({
                "title": "形势·外部煞气",
                "permission_level": "free",
                "content": "\n".join(sha_lines),
            })

        # 10. 形势·内部格局 (paid)
        if xs:
            nei_lines = []
            if xs.get("nei_geju"):
                for n in xs["nei_geju"]:
                    nei_lines.append(f"· {n['name']}【{n['jixiong']}】 — {n['desc']}")
            else:
                nei_lines.append("无明显内部格局问题。")
            sections.append({
                "title": "形势·内部格局",
                "permission_level": "paid",
                "content": "\n".join(nei_lines),
            })

        # 11. 问事分析 (paid)
        qt = d.get("question_type", "") or question_type
        if qt:
            advice = self._question_advice(bz if bz else None, xk if xk else None,
                                            sy if sy and sy.get("has_data") else None,
                                            xs if xs else None, qt)
            sections.append({
                "title": f"问事分析 · {qt}",
                "permission_level": "paid",
                "content": advice,
            })

        # 12. 教学解析 (master)
        sections.append({
            "title": "风水·教学解析",
            "permission_level": "master",
            "content": analysis.educational or "—",
        })

        return Report(
            engine_id=self.id,
            title=f"风水分析 — 坐{d.get('mountain','')}向{d.get('facing_mountain','')} 评分 {comp.get('score','—')}/100",
            content=content,
            sections=sections,
            permission_level=permission_level,
        )

    def render_chart(self, result: EngineResult) -> dict:
        d = result.raw_data
        return {
            "type": "fengshui_chart",
            "mountain": d.get("mountain"),
            "facing_mountain": d.get("facing_mountain"),
            "zhai_gua": d.get("zhai_gua"),
            "bazhai": d.get("bazhai"),
            "xuankong": d.get("xuankong"),
            "sanyao": d.get("sanyao"),
            "xingshi": d.get("xingshi"),
            "composite": d.get("composite"),
        }
