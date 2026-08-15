# -*- coding: utf-8 -*-
"""
S10 大六壬引擎（三式之一）
四课三传 + 九宗门 + 十二天将 + 课体格局 + 神煞 + 类神

核心流程：
  月将加占时 → 排天地盘 → 推四课 → 九宗门定三传 → 排十二天将 → 判课体格局

输入：年月日时（公历）
输出：
  · 天地盘（月将加占时，天盘旋转）
  · 四课（日干支寄宫 → 天盘上神）
  · 三传（初传/中传/末传，九宗门推演）
  · 十二天将（贵人定盘，昼夜顺逆）
  · 课体格局（元首/重审/涉害/遥克/昴星/别责/伏吟/返吟/八专）
  · 神煞（驿马/华盖/劫煞）
  · 三端分析 + 权限分层 sections
"""

from typing import List as _List, Dict as _Dict, Tuple as _Tuple, Optional as _Optional
from datetime import datetime

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)
from zhouyi.foundation.calendar_engine.ganzhi import get_day_ganzhi, get_hour_ganzhi
from zhouyi.foundation.tiangan_dizhi_engine import DI_ZHI, TIAN_GAN


# ============================================================
# 一、基础常量
# ============================================================

TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

GAN_YIN_YANG = {
    "甲": "阳", "丙": "阳", "戊": "阳", "庚": "阳", "壬": "阳",
    "乙": "阴", "丁": "阴", "己": "阴", "辛": "阴", "癸": "阴",
}

ZHI_YIN_YANG = {
    "子": "阳", "寅": "阳", "辰": "阳", "午": "阳", "申": "阳", "戌": "阳",
    "丑": "阴", "卯": "阴", "巳": "阴", "未": "阴", "酉": "阴", "亥": "阴",
}

GAN_WUXING = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火",
    "戊": "土", "己": "土", "庚": "金", "辛": "金",
    "壬": "水", "癸": "水",
}

ZHI_WUXING = {
    "寅": "木", "卯": "木", "巳": "火", "午": "火",
    "申": "金", "酉": "金", "亥": "水", "子": "水",
    "辰": "土", "戌": "土", "丑": "土", "未": "土",
}

SHENG = {"金": "水", "水": "木", "木": "火", "火": "土", "土": "金"}
KE = {"金": "木", "木": "土", "土": "水", "水": "火", "火": "金"}


# ============================================================
# 二、大六壬专用常量
# ============================================================

# 月将名（十二天将名/月将名）
YUEJIANG_NAMES = {
    "子": "神后", "丑": "大吉", "寅": "功曹", "卯": "太冲",
    "辰": "天罡", "巳": "太乙", "午": "胜光", "未": "小吉",
    "申": "传送", "酉": "从魁", "戌": "河魁", "亥": "登明",
}

# 24节气→月将映射（月将在中气时换将）
TERM_YUEJIANG = {
    "小寒": "丑", "大寒": "子",
    "立春": "子", "雨水": "亥",
    "惊蛰": "亥", "春分": "戌",
    "清明": "戌", "谷雨": "酉",
    "立夏": "酉", "小满": "申",
    "芒种": "申", "夏至": "未",
    "小暑": "未", "大暑": "午",
    "立秋": "午", "处暑": "巳",
    "白露": "巳", "秋分": "辰",
    "寒露": "辰", "霜降": "卯",
    "立冬": "卯", "小雪": "寅",
    "大雪": "寅", "冬至": "丑",
}

# 日干寄宫
GAN_JI_GONG = {
    "甲": "寅", "乙": "辰", "丙": "巳", "戊": "巳",
    "丁": "未", "己": "未", "庚": "申", "辛": "戌",
    "壬": "亥", "癸": "丑",
}

# 天干五合
GAN_HE = {
    "甲": "己", "己": "甲", "乙": "庚", "庚": "乙",
    "丙": "辛", "辛": "丙", "丁": "壬", "壬": "丁",
    "戊": "癸", "癸": "戊",
}

# 六冲
LIU_CHONG = {
    "子": "午", "午": "子", "丑": "未", "未": "丑",
    "寅": "申", "申": "寅", "卯": "酉", "酉": "卯",
    "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳",
}

# 三刑
SAN_XING = {
    "寅": "巳", "巳": "申", "申": "寅",
    "丑": "戌", "戌": "未", "未": "丑",
    "子": "卯", "卯": "子",
    "辰": "辰", "午": "午", "酉": "酉", "亥": "亥",
}

# 驿马
YI_MA = {
    "申": "寅", "子": "寅", "辰": "寅",
    "寅": "申", "午": "申", "戌": "申",
    "巳": "亥", "酉": "亥", "丑": "亥",
    "亥": "巳", "卯": "巳", "未": "巳",
}

# 华盖
HUA_GAI = {
    "申": "辰", "子": "辰", "辰": "辰",
    "寅": "戌", "午": "戌", "戌": "戌",
    "巳": "丑", "酉": "丑", "丑": "丑",
    "亥": "未", "卯": "未", "未": "未",
}

# 劫煞
JIE_SHA = {
    "申": "巳", "子": "巳", "辰": "巳",
    "寅": "亥", "午": "亥", "戌": "亥",
    "巳": "寅", "酉": "寅", "丑": "寅",
    "亥": "申", "卯": "申", "未": "申",
}

# 阳贵（昼贵）
YANG_GUI = {
    "甲": "丑", "戊": "丑", "庚": "丑",
    "乙": "子", "己": "子",
    "丙": "亥", "丁": "亥",
    "壬": "巳", "癸": "巳",
    "辛": "午",
}

# 阴贵（夜贵）
YIN_GUI = {
    "甲": "未", "戊": "未", "庚": "未",
    "乙": "申", "己": "申",
    "丙": "酉", "丁": "酉",
    "壬": "卯", "癸": "卯",
    "辛": "寅",
}

# 十二天将名（排列顺序：贵人→螣蛇→朱雀→六合→勾陈→青龙→天空→白虎→太常→玄武→太阴→天后）
TIANJIANG_NAMES = [
    "贵人", "螣蛇", "朱雀", "六合", "勾陈", "青龙",
    "天空", "白虎", "太常", "玄武", "太阴", "天后",
]

# 天将吉凶属性 + 含义
TIANJIANG_INFO = {
    "贵人": ("吉", "主朝廷、官贵、贵人提拔，逢凶化吉，百事皆宜"),
    "螣蛇": ("凶", "主虚惊、怪异、缠绕、惊恐，火光官非，噩梦惊忧"),
    "朱雀": ("凶", "主口舌、文书、是非、信息，官讼口角，音信往来"),
    "六合": ("吉", "主婚姻、和合、交易、媒妁，成合之事，谈判有成"),
    "勾陈": ("凶", "主阻滞、勾连、争讼、田土，拖延牵连，事多迟滞"),
    "青龙": ("吉", "主财帛、喜庆、升迁、婚姻，富贵吉庆，财禄丰盈"),
    "天空": ("凶", "主空亡、虚诈、欺诈、无成，空事无成，虚花无实"),
    "白虎": ("凶", "主血光、丧服、疾病、道路，凶伤灾祸，刀伤车祸"),
    "太常": ("吉", "主衣食、官服、婚姻、祭祀，衣食喜庆，升迁加薪"),
    "玄武": ("凶", "主盗贼、遗失、暗昧、水灾，暗中损失，阴谋诡计"),
    "太阴": ("吉", "主阴私、暗助、婢妾、财喜，暗中相助，贵人暗扶"),
    "天后": ("吉", "主妇女、婚姻、恩泽、喜事，妇人吉庆，婚姻和美"),
}

# 课体格局 {name: {"jixiong": ..., "desc": ...}}
KETI_INFO = {
    "元首": {"jixiong": "吉", "desc": "只有一课上克下，君臣俯首，万事顺遂，凡事大吉"},
    "重审": {"jixiong": "半吉", "desc": "只有一课下克上，反复审察，事多反复，需谨慎"},
    "知一": {"jixiong": "半吉", "desc": "多克取比和者，择近而从，近者先得，取舍之间"},
    "涉害": {"jixiong": "凶", "desc": "比法仍多取涉深，艰难险阻，历苦方成，事多艰辛"},
    "遥克": {"jixiong": "半吉", "desc": "四课无克取遥克，远事相侵，外来干预，防远忧"},
    "昴星": {"jixiong": "半吉", "desc": "无遥克取昴星，仰望天机，独断专行，机密之事"},
    "别责": {"jixiong": "半吉", "desc": "四课不全别取合，另寻出路，借力成事，需外援"},
    "伏吟": {"jixiong": "凶", "desc": "月将加时天地静，伏藏不动，静以待变，事多伏匿"},
    "返吟": {"jixiong": "凶", "desc": "月将冲时天地动，反复无常，动则生变，事多反复"},
    "八专": {"jixiong": "半吉", "desc": "干支同位两课成，独资专断，独断独行，事不由己"},
}

# 类神：问事类型 → 对应天将
LEISHEN_MAP = {
    "求财": ("青龙", "太阴", "财星（日干所克之五行）"),
    "财运": ("青龙", "太阴", "财星（日干所克之五行）"),
    "求官": ("贵人", "青龙", "官星（克日干之五行）"),
    "事业": ("贵人", "青龙", "官星（克日干之五行）"),
    "考试": ("朱雀", "贵人", "文书星（朱雀主文）"),
    "学业": ("朱雀", "贵人", "文书星（朱雀主文）"),
    "婚姻": ("六合", "天后", "六合主和合，天后主妇人"),
    "感情": ("六合", "天后", "六合主和合，天后主妇人"),
    "疾病": ("白虎", "天空", "白虎主病，天空主空亡"),
    "健康": ("白虎", "天空", "白虎主病，天空主空亡"),
    "官司": ("朱雀", "勾陈", "朱雀主口舌，勾陈主阻滞"),
    "出行": ("白虎", "驿马", "白虎主道路，驿马主远行"),
    "失物": ("玄武", "太阴", "玄武主盗贼，太阴主暗藏"),
    "寻人": ("玄武", "六合", "玄武主暗昧，六合主和合"),
}

# 四孟四仲四季
SI_MENG = ["寅", "申", "巳", "亥"]

# 旺相休囚死 (季节旺衰)
WANG_XIANG = {
    "春": {"木": "旺", "火": "相", "水": "休", "金": "囚", "土": "死"},
    "夏": {"火": "旺", "土": "相", "木": "休", "水": "囚", "金": "死"},
    "秋": {"金": "旺", "水": "相", "土": "休", "火": "囚", "木": "死"},
    "冬": {"水": "旺", "木": "相", "金": "休", "土": "囚", "火": "死"},
}


def _get_season(month: int) -> str:
    """公历月份→季节（简化：3-5春 6-8夏 9-11秋 12-2冬）"""
    if 3 <= month <= 5:
        return "春"
    elif 6 <= month <= 8:
        return "夏"
    elif 9 <= month <= 11:
        return "秋"
    else:
        return "冬"


def _check_ke(top: str, bottom: str) -> bool:
    """上克下：top五行克bottom五行"""
    return KE.get(ZHI_WUXING.get(top, "")) == ZHI_WUXING.get(bottom, "")


def _check_zei(top: str, bottom: str) -> bool:
    """下克上（贼）：bottom五行克top五行"""
    return KE.get(ZHI_WUXING.get(bottom, "")) == ZHI_WUXING.get(top, "")


def _check_bi(top: str, day_gan: str) -> bool:
    """上神与日干比和（同阴阳）"""
    return ZHI_YIN_YANG.get(top, "") == GAN_YIN_YANG.get(day_gan, "")


def _relationship(top: str, bottom: str) -> str:
    """上下神五行关系"""
    tw = ZHI_WUXING.get(top, "")
    bw = ZHI_WUXING.get(bottom, "")
    if not tw or not bw:
        return "无"
    if KE.get(tw) == bw:
        return "克"
    if KE.get(bw) == tw:
        return "贼"
    if SHENG.get(tw) == bw:
        return "生"
    if SHENG.get(bw) == tw:
        return "受生"
    if tw == bw:
        return "比"
    return "无"


# ============================================================
# 三、大六壬主引擎
# ============================================================

class DaliurenEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "daliuren"

    @property
    def name(self) -> str:
        return "大六壬"

    @property
    def priority(self) -> str:
        return "P1"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {"name": "year", "type": "int", "required": True,
                 "label": "年份", "description": "公历年"},
                {"name": "month", "type": "int", "required": True,
                 "label": "月份", "description": "公历月"},
                {"name": "day", "type": "int", "required": True,
                 "label": "日期", "description": "公历日"},
                {"name": "hour", "type": "int", "required": True,
                 "label": "时辰(0-23)", "description": "24小时制时辰"},
                {"name": "question_type", "type": "str", "required": False,
                 "label": "问事类型", "description": "事业/婚姻/财运/健康/出行/官司/失物等"},
            ]
        }

    # ============================================================
    # cast() 排盘
    # ============================================================

    def cast(self, input_data: EngineInput) -> EngineResult:
        data = input_data.data
        year = data["year"]
        month = data["month"]
        day = data["day"]
        hour = data["hour"]
        qt = (data.get("question_type") or input_data.question_type or "").strip()
        dt = datetime(year, month, day, hour)

        # 日干支、时干支
        day_gz = get_day_ganzhi(year, month, day)
        hour_gz = get_hour_ganzhi(day_gz[:1], hour)
        day_gan = day_gz[:1]
        day_zhi = day_gz[1:]
        hour_zhi = hour_gz[1:]

        # 定月将
        yuejiang = self._calc_yuejiang(dt)

        # 排天地盘
        tianpan = self._arrange_tianpan(yuejiang, hour_zhi)
        is_fuyin = (tianpan == DI_ZHI.copy())
        is_fanyin = all(tianpan[i] == LIU_CHONG[DI_ZHI[i]] for i in range(12))

        # 推四课
        four_ke = self._calc_four_ke(day_gz, tianpan)

        # 推三传（九宗门）
        three_chuan, keti = self._calc_three_chuan(
            four_ke, tianpan, day_gan, day_zhi,
            is_fuyin, is_fanyin
        )

        # 排十二天将
        tianjiang = self._arrange_tianjiang(day_gan, hour_zhi, tianpan)

        # 三传天将
        chuan_tianjiang = self._get_chuan_tianjiang(three_chuan, tianpan, tianjiang)

        # 神煞
        shensha = self._calc_shensha(day_zhi)

        # 日辰旺衰
        wangshuai = self._calc_wangshuai(day_gan, day_zhi, month)

        # 四课关系
        ke_relations = [_relationship(k["top"], k["bottom"]) for k in four_ke]

        raw = {
            "datetime": str(dt),
            "year": year, "month": month, "day": day, "hour": hour,
            "day_gz": day_gz, "hour_gz": hour_gz,
            "day_gan": day_gan, "day_zhi": day_zhi, "hour_zhi": hour_zhi,
            "yuejiang": yuejiang,
            "yuejiang_name": YUEJIANG_NAMES.get(yuejiang, ""),
            "tianpan": tianpan,
            "dipan": DI_ZHI.copy(),
            "is_fuyin": is_fuyin,
            "is_fanyin": is_fanyin,
            "four_ke": four_ke,
            "ke_relations": ke_relations,
            "three_chuan": three_chuan,
            "chuan_tianjiang": chuan_tianjiang,
            "keti": keti,
            "tianjiang": tianjiang,
            "shensha": shensha,
            "wangshuai": wangshuai,
            "question_type": qt,
            "season": _get_season(month),
        }

        return EngineResult(
            engine_id=self.id,
            raw_data=raw,
            chart_data={
                "type": "daliuren_chart",
                "tianpan": tianpan,
                "dipan": DI_ZHI.copy(),
                "four_ke": four_ke,
                "three_chuan": three_chuan,
                "tianjiang": tianjiang,
            },
        )

    # ============================================================
    # 核心排盘方法
    # ============================================================

    def _calc_yuejiang(self, dt: datetime) -> str:
        """定月将（根据节气）"""
        try:
            from zhouyi.foundation.calendar_engine.solar_terms import get_current_term
            term = get_current_term(dt)
            if term and term.name in TERM_YUEJIANG:
                return TERM_YUEJIANG[term.name]
        except Exception:
            pass
        # 回退：按月份近似
        month_map = {
            1: "子", 2: "亥", 3: "戌", 4: "酉", 5: "申", 6: "未",
            7: "午", 8: "巳", 9: "辰", 10: "卯", 11: "寅", 12: "丑",
        }
        return month_map.get(dt.month, "亥")

    def _arrange_tianpan(self, yuejiang: str, hour_zhi: str) -> _List[str]:
        """排天盘：月将加占时，天盘旋转"""
        yue_idx = DI_ZHI.index(yuejiang)
        hour_idx = DI_ZHI.index(hour_zhi)
        offset = (yue_idx - hour_idx) % 12
        return [DI_ZHI[(i + offset) % 12] for i in range(12)]

    def _calc_four_ke(self, day_gz: str, tianpan: _List[str]) -> _List[dict]:
        """
        推四课：
          第一课：日干寄宫 → 天盘上神
          第二课：第一课上神 → 天盘再上神
          第三课：日支 → 天盘上神
          第四课：第三课上神 → 天盘再上神
        """
        day_gan = day_gz[:1]
        day_zhi = day_gz[1:]

        gan_gong = GAN_JI_GONG.get(day_gan, "寅")
        gan_gong_idx = DI_ZHI.index(gan_gong)
        zhi_idx = DI_ZHI.index(day_zhi)

        ke1_top = tianpan[gan_gong_idx]
        ke1_bottom = gan_gong

        ke2_top = tianpan[DI_ZHI.index(ke1_top)]
        ke2_bottom = ke1_top

        ke3_top = tianpan[zhi_idx]
        ke3_bottom = day_zhi

        ke4_top = tianpan[DI_ZHI.index(ke3_top)]
        ke4_bottom = ke3_top

        return [
            {"top": ke1_top, "bottom": ke1_bottom, "label": "第一课(日干)"},
            {"top": ke2_top, "bottom": ke2_bottom, "label": "第二课(干上神)"},
            {"top": ke3_top, "bottom": ke3_bottom, "label": "第三课(日支)"},
            {"top": ke4_top, "bottom": ke4_bottom, "label": "第四课(支上神)"},
        ]

    def _get_shangshen(self, zhi: str, tianpan: _List[str]) -> str:
        """取天盘上神"""
        return tianpan[DI_ZHI.index(zhi)]

    # ============================================================
    # 九宗门定三传
    # ============================================================

    def _calc_three_chuan(
        self, four_ke: _List[dict], tianpan: _List[str],
        day_gan: str, day_zhi: str,
        is_fuyin: bool, is_fanyin: bool,
    ) -> _Tuple[_List[dict], dict]:
        """
        九宗门推三传
        返回 (three_chuan, keti_info)
        """
        # 检测四课上下克
        ke_list = []  # 上克下
        zei_list = []  # 下克上
        for i, ke in enumerate(four_ke):
            if _check_ke(ke["top"], ke["bottom"]):
                ke_list.append(i)
            if _check_zei(ke["top"], ke["bottom"]):
                zei_list.append(i)

        all_ke = ke_list + zei_list  # 先贼后克（贼优先）
        is_bazhuan = self._is_bazhuan(day_gan, day_zhi)

        # 1. 有克 → 贼克法系统
        if all_ke:
            return self._zeikei(four_ke, tianpan, day_gan, ke_list, zei_list)

        # 2. 无克 → 特殊课体
        if is_fuyin:
            return self._fuyin(tianpan, day_gan, day_zhi)
        if is_fanyin:
            return self._fanyin(tianpan, day_zhi)
        if is_bazhuan:
            return self._bazhuan(four_ke, tianpan)

        # 3. 遥克法
        yaoke_result = self._yaoke(four_ke, tianpan, day_gan)
        if yaoke_result:
            return yaoke_result

        # 4. 别责法（四课不全）
        if self._is_kebuquan(four_ke):
            return self._bieze(four_ke, tianpan, day_gan, day_zhi)

        # 5. 昴星法
        return self._maoxing(tianpan, day_gan)

    def _is_bazhuan(self, day_gan: str, day_zhi: str) -> bool:
        """检测八专日（干支同位）"""
        bazhuan_days = {
            ("甲", "寅"), ("丁", "未"), ("戊", "午"),
            ("己", "未"), ("庚", "申"), ("癸", "丑"),
        }
        return (day_gan, day_zhi) in bazhuan_days

    def _is_kebuquan(self, four_ke: _List[dict]) -> bool:
        """检测四课不全（有重复课）"""
        seen = set()
        for ke in four_ke:
            pair = (ke["top"], ke["bottom"])
            if pair in seen:
                return True
            seen.add(pair)
        return False

    def _zeikei(
        self, four_ke: _List[dict], tianpan: _List[str],
        day_gan: str, ke_list: _List[int], zei_list: _List[int],
    ) -> _Tuple[_List[dict], dict]:
        """贼克法系统（元首/重审/知一/涉害）"""

        # 优先取贼（下克上），无贼取克（上克下）
        candidates = zei_list if zei_list else ke_list
        keti_name = "重审" if zei_list else "元首"

        if len(candidates) == 1:
            # 只有一个克/贼 → 元首或重审
            idx = candidates[0]
            chu = four_ke[idx]["top"]
            keti = {"name": keti_name, **KETI_INFO.get(keti_name, {"jixiong": "", "desc": ""})}
            return self._build_three_chuan(chu, tianpan), keti

        # 多个克/贼 → 比用法（取与日干比和者）
        bi_candidates = [i for i in candidates if _check_bi(four_ke[i]["top"], day_gan)]

        if len(bi_candidates) == 1:
            idx = bi_candidates[0]
            chu = four_ke[idx]["top"]
            keti = {"name": "知一", **KETI_INFO.get("知一", {"jixiong": "", "desc": ""})}
            return self._build_three_chuan(chu, tianpan), keti

        if len(bi_candidates) > 1:
            # 比法仍多 → 涉害法
            return self._shehai(four_ke, tianpan, day_gan, bi_candidates)

        # 无比和者 → 仍用涉害法取全部候选
        return self._shehai(four_ke, tianpan, day_gan, candidates)

    def _shehai(
        self, four_ke: _List[dict], tianpan: _List[str],
        day_gan: str, candidates: _List[int],
    ) -> _Tuple[_List[dict], dict]:
        """涉害法：取涉害最深者为初传"""
        best_idx = candidates[0]
        best_count = -1
        best_is_meng = False

        for idx in candidates:
            top = four_ke[idx]["top"]
            top_idx = DI_ZHI.index(top)
            ben_wei = top_idx  # 上神本位

            # 上神当前所在的地盘位置
            curr_pos = tianpan.index(top)

            # 从当前位置逆行回本位，计数被克的地支
            count = 0
            pos = curr_pos
            while pos != ben_wei:
                pos = (pos - 1) % 12
                branch = DI_ZHI[pos]
                if KE.get(ZHI_WUXING.get(top, "")) == ZHI_WUXING.get(branch, ""):
                    count += 1

            is_meng = top in SI_MENG

            if count > best_count or (count == best_count and is_meng and not best_is_meng):
                best_count = count
                best_idx = idx
                best_is_meng = is_meng

        chu = four_ke[best_idx]["top"]
        keti = {"name": "涉害", **KETI_INFO.get("涉害", {"jixiong": "", "desc": ""})}
        return self._build_three_chuan(chu, tianpan), keti

    def _yaoke(
        self, four_ke: _List[dict], tianpan: _List[str],
        day_gan: str,
    ) -> _Optional[_Tuple[_List[dict], dict]]:
        """遥克法：四课无上下克，取上神与日干有克者"""
        gan_wx = GAN_WUXING.get(day_gan, "")

        # 先取上神克日干者（神克日）
        shen_ke_day = []
        for i, ke in enumerate(four_ke):
            top_wx = ZHI_WUXING.get(ke["top"], "")
            if KE.get(top_wx, "") == gan_wx:
                shen_ke_day.append(i)

        if shen_ke_day:
            if len(shen_ke_day) == 1:
                chu = four_ke[shen_ke_day[0]]["top"]
            else:
                # 取比和者
                bi = [i for i in shen_ke_day if _check_bi(four_ke[i]["top"], day_gan)]
                if len(bi) == 1:
                    chu = four_ke[bi[0]]["top"]
                else:
                    chu = four_ke[shen_ke_day[0]]["top"]
            keti = {"name": "遥克", **KETI_INFO.get("遥克", {"jixiong": "", "desc": ""})}
            return self._build_three_chuan(chu, tianpan), keti

        # 再取日干克上神者（日克神）
        day_ke_shen = []
        for i, ke in enumerate(four_ke):
            top_wx = ZHI_WUXING.get(ke["top"], "")
            if KE.get(gan_wx, "") == top_wx:
                day_ke_shen.append(i)

        if day_ke_shen:
            if len(day_ke_shen) == 1:
                chu = four_ke[day_ke_shen[0]]["top"]
            else:
                bi = [i for i in day_ke_shen if _check_bi(four_ke[i]["top"], day_gan)]
                if len(bi) == 1:
                    chu = four_ke[bi[0]]["top"]
                else:
                    chu = four_ke[day_ke_shen[0]]["top"]
            keti = {"name": "遥克", **KETI_INFO.get("遥克", {"jixiong": "", "desc": ""})}
            return self._build_three_chuan(chu, tianpan), keti

        return None

    def _maoxing(
        self, tianpan: _List[str], day_gan: str,
    ) -> _Tuple[_List[dict], dict]:
        """昴星法：无遥克，阳日取酉上神，阴日取酉下神"""
        is_yang = GAN_YIN_YANG.get(day_gan, "") == "阳"
        you_idx = DI_ZHI.index("酉")

        if is_yang:
            # 阳日仰视：取酉上神
            chu = tianpan[you_idx]
        else:
            # 阴日俯视：取酉下神（天盘酉所在的地盘位）
            chu = DI_ZHI[tianpan.index("酉")]

        keti = {"name": "昴星", **KETI_INFO.get("昴星", {"jixiong": "", "desc": ""})}
        return self._build_three_chuan(chu, tianpan), keti

    def _bieze(
        self, four_ke: _List[dict], tianpan: _List[str],
        day_gan: str, day_zhi: str,
    ) -> _Tuple[_List[dict], dict]:
        """别责法：四课不全，取合神"""
        is_yang = GAN_YIN_YANG.get(day_gan, "") == "阳"

        if is_yang:
            # 阳日取日干合神寄宫的天盘上神
            he_gan = GAN_HE.get(day_gan, day_gan)
            he_gong = GAN_JI_GONG.get(he_gan, "寅")
            chu = tianpan[DI_ZHI.index(he_gong)]
        else:
            # 阴日取日支三合局长生位的天盘上神
            sanhe_changsheng = {
                "申": "申", "子": "申", "辰": "申",
                "寅": "寅", "午": "寅", "戌": "寅",
                "巳": "巳", "酉": "巳", "丑": "巳",
                "亥": "亥", "卯": "亥", "未": "亥",
            }
            cs = sanhe_changsheng.get(day_zhi, day_zhi)
            chu = tianpan[DI_ZHI.index(cs)]

        keti = {"name": "别责", **KETI_INFO.get("别责", {"jixiong": "", "desc": ""})}
        return self._build_three_chuan(chu, tianpan), keti

    def _fuyin(
        self, tianpan: _List[str], day_gan: str, day_zhi: str,
    ) -> _Tuple[_List[dict], dict]:
        """伏吟法：天地盘伏吟，无克时取干支寄宫"""
        is_yang = GAN_YIN_YANG.get(day_gan, "") == "阳"

        if is_yang:
            # 阳日取日干寄宫
            chu = GAN_JI_GONG.get(day_gan, "寅")
        else:
            # 阴日取日支
            chu = day_zhi

        # 中传 = 初传之刑，末传 = 中传之刑
        zhong = SAN_XING.get(chu, chu)
        if zhong == chu:
            # 自刑：中传取天盘上神
            zhong = tianpan[DI_ZHI.index(chu)]
        mo = SAN_XING.get(zhong, zhong)
        if mo == zhong:
            mo = tianpan[DI_ZHI.index(zhong)]

        three = [
            {"name": "初传", "zhi": chu},
            {"name": "中传", "zhi": zhong},
            {"name": "末传", "zhi": mo},
        ]
        keti = {"name": "伏吟", **KETI_INFO.get("伏吟", {"jixiong": "", "desc": ""})}
        return three, keti

    def _fanyin(
        self, tianpan: _List[str], day_zhi: str,
    ) -> _Tuple[_List[dict], dict]:
        """返吟法：天地盘返吟，无克时取驿马"""
        ma = YI_MA.get(day_zhi, "寅")
        return self._build_three_chuan(ma, tianpan), \
            {"name": "返吟", **KETI_INFO.get("返吟", {"jixiong": "", "desc": ""})}

    def _bazhuan(
        self, four_ke: _List[dict], tianpan: _List[str],
    ) -> _Tuple[_List[dict], dict]:
        """八专法：干支同位，取日干上神"""
        chu = four_ke[0]["top"]
        keti = {"name": "八专", **KETI_INFO.get("八专", {"jixiong": "", "desc": ""})}
        return self._build_three_chuan(chu, tianpan), keti

    def _build_three_chuan(
        self, chu: str, tianpan: _List[str],
    ) -> _List[dict]:
        """由初传推三传：中传=初传上神，末传=中传上神"""
        zhong = tianpan[DI_ZHI.index(chu)]
        mo = tianpan[DI_ZHI.index(zhong)]
        return [
            {"name": "初传", "zhi": chu},
            {"name": "中传", "zhi": zhong},
            {"name": "末传", "zhi": mo},
        ]

    # ============================================================
    # 十二天将排布
    # ============================================================

    def _arrange_tianjiang(
        self, day_gan: str, hour_zhi: str, tianpan: _List[str],
    ) -> dict:
        """
        排十二天将
        1. 定昼夜贵人
        2. 贵人落地盘位（天盘贵人支所在的地盘位）
        3. 昼顺行，夜逆行
        """
        hour_idx = DI_ZHI.index(hour_zhi)
        # 卯(3)到申(8)为昼，酉(9)到寅(2)为夜
        is_day = 3 <= hour_idx <= 8

        if is_day:
            gui_zhi = YANG_GUI.get(day_gan, "丑")
            gui_type = "昼贵（阳贵）"
        else:
            gui_zhi = YIN_GUI.get(day_gan, "未")
            gui_type = "夜贵（阴贵）"

        # 贵人支在天盘上的位置 → 对应地盘位
        gui_pos = tianpan.index(gui_zhi)

        # 排十二天将
        generals = [None] * 12  # generals[i] = 天将名 at 地盘位i
        for i, name in enumerate(TIANJIANG_NAMES):
            if is_day:
                pos = (gui_pos + i) % 12  # 顺行
            else:
                pos = (gui_pos - i) % 12  # 逆行
            generals[pos] = name

        # 构建天将盘详情
        pan = []
        for i in range(12):
            gen_name = generals[i]
            jx, meaning = TIANJIANG_INFO.get(gen_name, ("", ""))
            pan.append({
                "dipan_zhi": DI_ZHI[i],
                "tianpan_zhi": tianpan[i],
                "general": gen_name,
                "jixiong": jx,
                "meaning": meaning,
            })

        return {
            "generals": generals,
            "pan": pan,
            "is_day": is_day,
            "gui_zhi": gui_zhi,
            "gui_pos": gui_pos,
            "gui_type": gui_type,
        }

    def _get_chuan_tianjiang(
        self, three_chuan: _List[dict],
        tianpan: _List[str], tianjiang: dict,
    ) -> _List[dict]:
        """取三传天将"""
        result = []
        for chuan in three_chuan:
            zhi = chuan["zhi"]
            pos = tianpan.index(zhi)
            gen_name = tianjiang["generals"][pos]
            jx, meaning = TIANJIANG_INFO.get(gen_name, ("", ""))
            result.append({
                "name": chuan["name"],
                "zhi": zhi,
                "general": gen_name,
                "jixiong": jx,
                "meaning": meaning,
                "wuxing": ZHI_WUXING.get(zhi, ""),
                "yin_yang": ZHI_YIN_YANG.get(zhi, ""),
            })
        return result

    # ============================================================
    # 神煞 & 旺衰
    # ============================================================

    def _calc_shensha(self, day_zhi: str) -> dict:
        """神煞计算"""
        return {
            "yima": YI_MA.get(day_zhi, ""),
            "huagai": HUA_GAI.get(day_zhi, ""),
            "jiesha": JIE_SHA.get(day_zhi, ""),
        }

    def _calc_wangshuai(self, day_gan: str, day_zhi: str, month: int) -> dict:
        """日辰旺衰"""
        season = _get_season(month)
        gan_wx = GAN_WUXING.get(day_gan, "")
        zhi_wx = ZHI_WUXING.get(day_zhi, "")
        wangxiang = WANG_XIANG.get(season, {})
        return {
            "season": season,
            "gan_wuxing": gan_wx,
            "gan_status": wangxiang.get(gan_wx, ""),
            "zhi_wuxing": zhi_wx,
            "zhi_status": wangxiang.get(zhi_wx, ""),
        }

    # ============================================================
    # analyze() 三端分析
    # ============================================================

    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data
        assessment = self._composite_assessment(d)

        # --- professional 专业层 ---
        prof: _List[str] = []
        prof.append(f"【占时】{d['datetime']}")
        prof.append(f"【日干支】{d['day_gz']}　【时干支】{d['hour_gz']}")
        prof.append(f"【月将】{d['yuejiang']}（{d['yuejiang_name']}）")

        # 天地盘
        prof.append(f"\n【天地盘】（地盘↓ 天盘↑）")
        for i in range(12):
            prof.append(f"  {DI_ZHI[i]} ↑ {d['tianpan'][i]}")
        if d["is_fuyin"]:
            prof.append("  ⚠ 天地盘伏吟（月将加占时，天地盘重叠）")
        elif d["is_fanyin"]:
            prof.append("  ⚠ 天地盘返吟（月将与占时相冲，天地盘对冲）")

        # 四课
        prof.append(f"\n【四课】")
        for i, ke in enumerate(d["four_ke"]):
            rel = d["ke_relations"][i]
            rel_str = f" [{rel}]" if rel != "无" else ""
            prof.append(f"  {ke['label']}：{ke['top']} / {ke['bottom']}{rel_str}")

        # 三传
        ct = d["chuan_tianjiang"]
        prof.append(f"\n【三传】")
        for c in ct:
            prof.append(f"  {c['name']}：{c['zhi']}（{c['wuxing']}·{c['yin_yang']}）"
                        f" 乘 {c['general']}【{c['jixiong']}】")
            prof.append(f"    {c['meaning']}")

        # 课体
        keti = d["keti"]
        prof.append(f"\n【课体格局】{keti['name']}【{keti.get('jixiong', '')}】")
        prof.append(f"  {keti.get('desc', '')}")

        # 十二天将盘
        tj = d["tianjiang"]
        prof.append(f"\n【十二天将盘】{tj['gui_type']} 贵人={tj['gui_zhi']}（地盘{DI_ZHI[tj['gui_pos']]}位）"
                    f" {'昼顺行' if tj['is_day'] else '夜逆行'}")
        for p in tj["pan"]:
            prof.append(f"  {p['dipan_zhi']}↑{p['tianpan_zhi']} → {p['general']}【{p['jixiong']}】")

        # 神煞
        ss = d["shensha"]
        prof.append(f"\n【神煞】驿马={ss['yima']} 华盖={ss['huagai']} 劫煞={ss['jiesha']}")

        # 旺衰
        ws = d["wangshuai"]
        prof.append(f"\n【日辰旺衰】{ws['season']}季 天干{d['day_gan']}({ws['gan_wuxing']})={ws['gan_status']}　"
                    f"地支{d['day_zhi']}({ws['zhi_wuxing']})={ws['zhi_status']}")

        # 综合判断
        prof.append(f"\n【综合判断】{assessment['score']}/100 【{assessment['level']}】")
        prof.append(f"  {assessment['comment']}")

        professional = "\n".join(prof)

        # --- popular 通俗解读 ---
        pop: _List[str] = []
        pop.append(f"【总体判断】{d['day_gz']}日{d['hour_zhi']}时占卜")
        pop.append(f"  课体：{keti['name']}【{keti.get('jixiong', '')}】 — {keti.get('desc', '')}")
        pop.append(f"  综合评分：{assessment['score']}/100 【{assessment['level']}】")
        pop.append(f"  {assessment['comment']}")

        # 三传解读
        pop.append(f"\n【事之发展】")
        for c in ct:
            phase = {"初传": "事之始", "中传": "事之中", "末传": "事之终"}.get(c["name"], "")
            jx_comment = "吉利顺遂" if c["jixiong"] == "吉" else "多有波折" if c["jixiong"] == "凶" else "吉凶参半"
            pop.append(f"  {c['name']}（{phase}）：{c['zhi']}乘{c['general']} → {jx_comment}")
            pop.append(f"    {c['meaning']}")

        # 问事方向
        qt = d.get("question_type", "")
        if qt:
            ls = LEISHEN_MAP.get(qt)
            if ls:
                pop.append(f"\n【{qt}分析】")
                pop.append(f"  类神：{ls[0]}、{ls[1]} — {ls[2]}")
                # 查找类神在三传中的位置
                for c in ct:
                    if c["general"] in (ls[0], ls[1]):
                        pop.append(f"  ✓ {c['general']}在{c['name']}（{c['zhi']}），{c['meaning']}")
                # 查找类神在天将盘中的位置
                for p in tj["pan"]:
                    if p["general"] in (ls[0], ls[1]) and p["dipan_zhi"] not in [c["zhi"] for c in ct]:
                        pop.append(f"  · {p['general']}在地盘{p['dipan_zhi']}位（天盘{p['tianpan_zhi']}）")

                # 针对性建议
                if "财" in qt:
                    pop.append(f"  建议：青龙旺相则财源广进，若落空亡或受克则财来财去。")
                elif "婚" in qt or "感" in qt:
                    pop.append(f"  建议：六合天后吉则婚姻和美，若乘凶将或受冲则缘薄多波。")
                elif "病" in qt or "健" in qt:
                    pop.append(f"  建议：白虎临初传病重，临末传病退，天空主虚病。")
                elif "官" in qt:
                    pop.append(f"  建议：朱雀勾陈旺则讼凶，贵人青龙吉则官运亨通。")
                elif "行" in qt:
                    yima = ss["yima"]
                    pop.append(f"  建议：驿马在{yima}，马临生旺则出行顺利，马受克则旅途多艰。")

        # 神煞提示
        pop.append(f"\n【神煞提示】")
        pop.append(f"  驿马({ss['yima']})：主远行、变动、迁移")
        pop.append(f"  华盖({ss['huagai']})：主孤独、艺术、宗教")
        pop.append(f"  劫煞({ss['jiesha']})：主突发、灾祸、惊险")

        popular = "\n".join(pop)

        # --- educational 教学解析 ---
        edu: _List[str] = []
        edu.append(
            "【大六壬基础 · 教学】\n"
            "  大六壬与太乙神数、奇门遁甲并称「三式」，以推算日常事务见长。\n"
            "  核心流程：月将加占时 → 排天地盘 → 推四课 → 九宗门定三传 → 排十二天将\n"
            "  · 月将：太阳所在宫位，按中气换将（雨水后亥将、春分后戌将...）\n"
            "  · 天地盘：地盘固定（子丑寅卯...），天盘以月将加占时旋转\n"
            "  · 四课：日干寄宫和日支各取天盘上神，再各取上神之天盘上神，共四课\n"
            "  · 三传：初传（事之始）→中传（事之中）→末传（事之终）\n"
            "  · 天将：贵人领衔的十二位天神，分吉将凶将，乘于天盘之上"
        )
        edu.append(
            "【九宗门 · 教学】\n"
            "  定初传的九种方法（按优先级）：\n"
            "  ① 贼克法：四课中有上下克，取克者为初传\n"
            "    · 一克为元首课（吉），一贼为重审课（半吉）\n"
            "    · 多克用比用法取与日干比和者 → 知一课\n"
            "    · 比法仍多用涉害法取涉深者 → 涉害课\n"
            "  ② 遥克法：无上下克，取上神与日干遥克者\n"
            "  ③ 昴星法：无遥克，阳日取酉上神，阴日取酉下神\n"
            "  ④ 别责法：四课不全（有重复），取干合或支合\n"
            "  ⑤ 伏吟法：天地盘重叠，取干支寄宫，传取三刑\n"
            "  ⑥ 返吟法：天地盘对冲，无克取驿马\n"
            "  ⑦ 八专法：干支同位，四课只两课，取干上神"
        )
        edu.append(
            "【日干寄宫 · 教学】\n"
            "  甲寄寅，乙寄辰，丙戊寄巳，丁己寄未，庚寄申，辛寄戌，壬寄亥，癸寄丑\n"
            "  天干没有固定地支，需寄在地支宫位上才能推四课"
        )
        edu.append(
            "【十二天将 · 教学】\n"
            "  吉将：贵人（主官贵）、六合（主和合）、青龙（主财）、太常（主衣食）、太阴（主暗助）、天后（主妇女）\n"
            "  凶将：螣蛇（主惊恐）、朱雀（主口舌）、勾陈（主阻滞）、天空（主空亡）、白虎（主血光）、玄武（主盗贼）\n"
            "  贵人定法：昼用阳贵，夜用阴贵（卯-申时为昼，酉-寅时为夜）\n"
            "  口诀：甲戊庚牛羊，乙己鼠猴乡，丙丁猪鸡位，壬癸蛇兔藏，六辛逢马虎"
        )
        edu.append(
            "【三传含义 · 教学】\n"
            "  初传 = 事之始（起因、开端），最为重要，决定课体格局\n"
            "  中传 = 事之中（过程、发展），承上启下\n"
            "  末传 = 事之终（结果、结局），看事之归宿\n"
            "  三传乘吉将则事顺，乘凶将则事逆；初中末依次吉则大吉，依次凶则大凶"
        )
        edu.append(
            "【课体格局 · 教学】\n"
            "  元首课（吉）：一上克下，君臣俯首，凡事顺遂\n"
            "  重审课（半吉）：一下克上，反复审察，事多反复\n"
            "  伏吟课（凶）：天地静伏，伏藏不动\n"
            "  返吟课（凶）：天地对冲，反复无常\n"
            "  课体决定整体吉凶基调，再以三传天将细断"
        )
        educational = "\n".join(edu)

        details = dict(d)
        details["assessment"] = assessment

        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

    def _composite_assessment(self, d: dict) -> dict:
        """综合评分：课体30 + 三传天将30 + 初传日干关系20 + 天将盘整体20 = 100"""
        # 1. 课体格局 30分
        keti = d["keti"]
        keti_jx = keti.get("jixiong", "")
        keti_score = {"吉": 28, "半吉": 18, "凶": 8}.get(keti_jx, 15)

        # 2. 三传天将 30分
        ct = d["chuan_tianjiang"]
        chuan_score = 0
        for c in ct:
            if c["jixiong"] == "吉":
                chuan_score += 10
            elif c["jixiong"] == "凶":
                chuan_score += 3
            else:
                chuan_score += 6
        chuan_score = min(30, chuan_score)

        # 3. 初传与日干关系 20分
        day_gan = d["day_gan"]
        chu = ct[0]
        chu_wx = chu["wuxing"]
        gan_wx = GAN_WUXING.get(day_gan, "")
        rel_score = 10
        if SHENG.get(chu_wx, "") == gan_wx:
            rel_score = 20  # 初传生日干，大吉
        elif KE.get(chu_wx, "") == gan_wx:
            rel_score = 5   # 初传克日干，不吉
        elif SHENG.get(gan_wx, "") == chu_wx:
            rel_score = 12  # 日干生初传，泄气
        elif KE.get(gan_wx, "") == chu_wx:
            rel_score = 16  # 日干克初传，得财
        elif chu_wx == gan_wx:
            rel_score = 14  # 比和

        # 4. 天将盘整体 20分
        pan = d["tianjiang"]["pan"]
        ji_count = sum(1 for p in pan if p["jixiong"] == "吉")
        xiong_count = sum(1 for p in pan if p["jixiong"] == "凶")
        pan_score = int(10 + (ji_count - xiong_count) * 0.8)
        pan_score = max(0, min(20, pan_score))

        total = keti_score + chuan_score + rel_score + pan_score
        total = max(0, min(100, int(total)))

        if total >= 80:
            level = "大吉"
            comment = "课体吉顺，三传得力，天将辅吉，事可大成，宜积极行动。"
        elif total >= 65:
            level = "吉"
            comment = "整体偏吉，虽有波折但无大碍，顺势而为可获成功。"
        elif total >= 50:
            level = "中吉"
            comment = "吉凶参半，事有可为但需审慎，宜静观其变后再动。"
        elif total >= 35:
            level = "中平"
            comment = "平淡无奇，事多停滞，不宜冒进，宜守不宜攻。"
        else:
            level = "偏凶"
            comment = "课体凶险，三传不顺，事多阻碍，宜退守避祸，不宜轻动。"

        return {
            "score": total,
            "level": level,
            "comment": comment,
            "breakdown": {
                "keti": keti_score,
                "chuan_tianjiang": chuan_score,
                "chu_day_rel": rel_score,
                "pan_overall": pan_score,
            },
        }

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
        ct = d.get("chuan_tianjiang", [])
        keti = d.get("keti", {})
        assessment = d.get("assessment", {})
        tj = d.get("tianjiang", {})

        # 1. 课盘概览 (free)
        sections.append({
            "title": "课盘概览",
            "permission_level": "free",
            "content": (
                f"占时：{d.get('datetime', '')}\n"
                f"日干支：{d.get('day_gz', '')}　时干支：{d.get('hour_gz', '')}\n"
                f"月将：{d.get('yuejiang', '')}（{d.get('yuejiang_name', '')}）\n"
                f"课体：{keti.get('name', '')}【{keti.get('jixiong', '')}】\n"
                f"综合评分：{assessment.get('score', '—')}/100 【{assessment.get('level', '')}】\n"
                f"  {assessment.get('comment', '')}"
            ),
        })

        # 2. 四课 (free)
        four_ke = d.get("four_ke", [])
        ke_lines = []
        for i, ke in enumerate(four_ke):
            rel = d.get("ke_relations", [""] * 4)[i] if i < len(d.get("ke_relations", [])) else ""
            rel_str = f" [{rel}]" if rel and rel != "无" else ""
            ke_lines.append(f"{ke['label']}：{ke['top']} / {ke['bottom']}{rel_str}")
        sections.append({
            "title": "四课",
            "permission_level": "free",
            "content": "\n".join(ke_lines) or "—",
        })

        # 3. 三传 (free)
        chuan_lines = []
        for c in ct:
            chuan_lines.append(
                f"{c['name']}：{c['zhi']}（{c['wuxing']}·{c['yin_yang']}）"
                f" 乘{c['general']}【{c['jixiong']}】"
            )
        sections.append({
            "title": "三传·天将",
            "permission_level": "free",
            "content": "\n".join(chuan_lines) or "—",
        })

        # 4. 课体格局详解 (free)
        sections.append({
            "title": "课体格局",
            "permission_level": "free",
            "content": (
                f"课体：{keti.get('name', '')}【{keti.get('jixiong', '')}】\n"
                f"{keti.get('desc', '')}"
            ),
        })

        # 5. 天将盘详解 (paid)
        pan = tj.get("pan", [])
        pan_lines = [
            f"{'昼贵' if tj.get('is_day') else '夜贵'}：{tj.get('gui_zhi', '')}"
            f"（{tj.get('gui_type', '')}）"
        ]
        for p in pan:
            pan_lines.append(
                f"  {p['dipan_zhi']}↑{p['tianpan_zhi']} → {p['general']}【{p['jixiong']}】"
            )
        sections.append({
            "title": "十二天将盘",
            "permission_level": "paid",
            "content": "\n".join(pan_lines) or "—",
        })

        # 6. 三传天将详解 (paid)
        detail_lines = []
        for c in ct:
            phase = {"初传": "事之始", "中传": "事之中", "末传": "事之终"}.get(c["name"], "")
            detail_lines.append(f"{c['name']}（{phase}）：{c['zhi']}乘{c['general']}【{c['jixiong']}】")
            detail_lines.append(f"  {c['meaning']}")
        sections.append({
            "title": "三传详解·事之发展",
            "permission_level": "paid",
            "content": "\n".join(detail_lines) or "—",
        })

        # 7. 神煞 (paid)
        ss = d.get("shensha", {})
        sections.append({
            "title": "神煞·驿马华盖",
            "permission_level": "paid",
            "content": (
                f"驿马({ss.get('yima', '')})：主远行、变动、迁移\n"
                f"华盖({ss.get('huagai', '')})：主孤独、艺术、宗教缘\n"
                f"劫煞({ss.get('jiesha', '')})：主突发、灾祸、惊险"
            ),
        })

        # 8. 类神分析（问事方向）(paid)
        qt = d.get("question_type", "") or question_type
        if qt and qt in LEISHEN_MAP:
            ls = LEISHEN_MAP[qt]
            ls_lines = [f"问事类型：{qt}", f"类神：{ls[0]}、{ls[1]} — {ls[2]}"]
            for c in ct:
                if c["general"] in (ls[0], ls[1]):
                    ls_lines.append(f"✓ {c['general']}在{c['name']}（{c['zhi']}）— {c['meaning']}")
            for p in pan:
                if p["general"] in (ls[0], ls[1]):
                    ls_lines.append(f"· {p['general']}在地盘{p['dipan_zhi']}位（天盘{p['tianpan_zhi']}）")
            sections.append({
                "title": f"类神分析 · {qt}",
                "permission_level": "paid",
                "content": "\n".join(ls_lines),
            })

        # 9. 日辰旺衰 (paid)
        ws = d.get("wangshuai", {})
        sections.append({
            "title": "日辰旺衰",
            "permission_level": "paid",
            "content": (
                f"季节：{ws.get('season', '')}\n"
                f"天干{d.get('day_gan', '')}({ws.get('gan_wuxing', '')})：{ws.get('gan_status', '')}\n"
                f"地支{d.get('day_zhi', '')}({ws.get('zhi_wuxing', '')})：{ws.get('zhi_status', '')}"
            ),
        })

        # 10. 教学解析 (master)
        sections.append({
            "title": "大六壬·教学解析",
            "permission_level": "master",
            "content": analysis.educational or "—",
        })

        return Report(
            engine_id=self.id,
            title=f"大六壬课盘 — {d.get('day_gz', '')}日{d.get('hour_zhi', '')}时 · {keti.get('name', '')}课",
            content=content,
            sections=sections,
            permission_level=permission_level,
        )

    def render_chart(self, result: EngineResult) -> dict:
        d = result.raw_data
        return {
            "type": "daliuren_chart",
            "data": {
                "tianpan": d["tianpan"],
                "dipan": d["dipan"],
                "four_ke": d["four_ke"],
                "three_chuan": d["three_chuan"],
                "chuan_tianjiang": d["chuan_tianjiang"],
                "tianjiang": d["tianjiang"],
                "keti": d["keti"],
            },
        }
