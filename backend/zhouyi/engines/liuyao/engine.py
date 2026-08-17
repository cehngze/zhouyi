"""
S9 六爻预测引擎
纳甲装卦 + 六亲推断

与S1周易共享起卦方式, 但通过纳甲装卦后将预测重心从卦辞爻辞解读转移到六亲关系推断
"""

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)
from zhouyi.foundation.bagua_engine import get_hexagram_by_yao, generate_bian_gua
from zhouyi.foundation.wuxing_engine import get_wuxing, get_relation, TIAN_GAN_WUXING, DI_ZHI_WUXING
from zhouyi.foundation.tiangan_dizhi_engine import DI_ZHI

# =====================================================================
#  六爻基础查表
# =====================================================================

# --- 八纯卦的六爻 pattern（[初爻, 二爻, 三爻, 四爻, 五爻, 上爻], 1=阳 0=阴） ---
PURE_GUAG_YAO = {
    "乾": [1, 1, 1, 1, 1, 1],
    "兑": [1, 1, 0, 1, 1, 0],
    "离": [1, 0, 1, 1, 0, 1],
    "震": [1, 0, 0, 1, 0, 0],
    "巽": [0, 1, 1, 0, 1, 1],
    "坎": [0, 1, 0, 0, 1, 0],
    "艮": [0, 0, 1, 0, 0, 1],
    "坤": [0, 0, 0, 0, 0, 0],
}

# --- 京房纳甲：八经卦 × 6爻 地支（阳顺阴逆，从初爻到上爻） ---
NAZHI_TABLE = {
    "乾": ["子", "寅", "辰", "午", "申", "戌"],
    "震": ["子", "寅", "辰", "午", "申", "戌"],
    "坎": ["寅", "辰", "午", "申", "戌", "子"],
    "艮": ["辰", "午", "申", "戌", "子", "寅"],
    "坤": ["未", "巳", "卯", "丑", "亥", "酉"],
    "巽": ["丑", "亥", "酉", "未", "巳", "卯"],
    "离": ["卯", "丑", "亥", "酉", "未", "巳"],
    "兑": ["巳", "卯", "丑", "亥", "酉", "未"],
}

# --- 京房纳甲：宫首 → 内卦/外卦 天干（乾坤两宫分内外，其余六宫统一） ---
NAGAN_TABLE = {
    "乾": {"inner": "甲", "outer": "壬"},
    "坤": {"inner": "乙", "outer": "癸"},
    "坎": {"inner": "戊", "outer": "戊"},
    "离": {"inner": "己", "outer": "己"},
    "震": {"inner": "庚", "outer": "庚"},
    "巽": {"inner": "辛", "outer": "辛"},
    "艮": {"inner": "丙", "outer": "丙"},
    "兑": {"inner": "丁", "outer": "丁"},
}

# --- 根据 yao3（三爻，顺序=[初,二,三] = 从下往上）判断属于哪个经卦（八卦） ---
_YAO3_TRIGRAM = {
    (1, 1, 1): "乾",   # ☰ 阳阳阳
    (1, 1, 0): "兑",   # ☱ 阳阳阴
    (1, 0, 1): "离",   # ☲ 阳阴阳
    (1, 0, 0): "震",   # ☳ 阳阴阴
    (0, 1, 1): "巽",   # ☴ 阴阳阳
    (0, 1, 0): "坎",   # ☵ 阴阳阴
    (0, 0, 1): "艮",   # ☶ 阴阴阳
    (0, 0, 0): "坤",   # ☷ 阴阴阴
}


def _get_trigram(yao3: list) -> str:
    """[初,二,三] 三爻 → 经卦名"""
    return _YAO3_TRIGRAM.get(tuple(yao3), "乾")


# =====================================================================
#  八宫六十四卦生成：以八纯卦为母，按一世→二世→三世→四世→五世→游魂→归魂 依次变爻
#  产出：YAO_LOOKUP[tuple(yao)] = (宫名(pure_gua_name), 世位(0-5))
#  世位映射：6=本宫(上爻=世位5) / 0=一世(世位0) / 1=二世(世位1) / 2=三世(世位2)
#           3=四世(世位3) / 4=五世(世位4) / 游魂=3 / 归魂=2
# =====================================================================

def _generate_palace_lookup() -> dict:
    lookup = {}
    for palace, pure in PURE_GUAG_YAO.items():
        # 本宫（六世）：世爻=5（上爻）
        lookup[tuple(pure)] = (palace, 5)

        yao = list(pure)
        # 一世：初爻变，世位0
        yao[0] ^= 1
        lookup[tuple(yao)] = (palace, 0)
        # 二世：二爻变，世位1
        yao[1] ^= 1
        lookup[tuple(yao)] = (palace, 1)
        # 三世：三爻变，世位2
        yao[2] ^= 1
        lookup[tuple(yao)] = (palace, 2)
        # 四世：四爻变，世位3
        yao[3] ^= 1
        lookup[tuple(yao)] = (palace, 3)
        # 五世：五爻变，世位4
        yao[4] ^= 1
        lookup[tuple(yao)] = (palace, 4)
        # 游魂：五爻之后再变第四爻（外卦下爻退回），世位3
        yao[3] ^= 1
        lookup[tuple(yao)] = (palace, 3)
        # 归魂：游魂后内三爻全部变回纯卦，世位2
        yao[0] = pure[0]
        yao[1] = pure[1]
        yao[2] = pure[2]
        lookup[tuple(yao)] = (palace, 2)
    return lookup


YAO_PALACE_SHI = _generate_palace_lookup()


class LiuyaoEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "liuyao"

    @property
    def name(self) -> str:
        return "六爻预测"

    @property
    def priority(self) -> str:
        return "P0"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {"name": "method", "type": "enum", "required": True,
                 "options": ["coins", "time", "number", "manual", "random"],
                 "label": "起卦方式",
                 "options_labels": {"coins": "金钱卦", "time": "时间起卦", "number": "数字起卦", "manual": "手动排卦", "random": "随机起卦"},
                 "description": "起卦方式"},
                {"name": "year", "type": "int", "required": False, "label": "年份", "description": "时间起卦: 年份"},
                {"name": "month", "type": "int", "required": False, "label": "农历月份", "description": "时间起卦: 月(农历)"},
                {"name": "day", "type": "int", "required": False, "label": "农历日期", "description": "时间起卦: 日(农历)"},
                {"name": "hour", "type": "int", "required": False, "label": "时辰(1-12)", "description": "时间起卦: 时辰(1-12)"},
                {"name": "num1", "type": "int", "required": False, "label": "第一个数字", "description": "数字起卦: 第一个数"},
                {"name": "num2", "type": "int", "required": False, "label": "第二个数字", "description": "数字起卦: 第二个数"},
                {"name": "coins_result", "type": "list[int]", "required": False,
                 "label": "金钱卦-抛掷结果(6-9,6次)",
                 "description": "金钱卦: 6次抛掷结果(6-9)"},
                {"name": "manual_yao", "type": "list[int]", "required": False,
                 "label": "6爻阴阳(0阴1阳)",
                 "description": "手动排卦: 6爻(0阴1阳)"},
                {"name": "dong_yao", "type": "list[int]", "required": False,
                 "label": "动爻索引(0-5)",
                 "description": "动爻索引(0-5)"},
                {"name": "question_type", "type": "str", "required": False,
                 "label": "问事类型(求财/求官/婚姻/疾病等)",
                 "description": "问事类型(求财/求官/婚姻/疾病等)"},
                {"name": "day_ganzhi", "type": "str", "required": False,
                 "label": "占问日干支(如甲子)",
                 "description": "占问日干支(用于月建日建/六神)"},
            ]
        }

    def cast(self, input_data: EngineInput) -> EngineResult:
        data = input_data.data
        method = data.get("method", "coins")

        # 起卦 (复用周易引擎逻辑)
        from zhouyi.engines.zhouyi.engine import ZhouyiEngine
        zhouyi = ZhouyiEngine()
        zhouyi_result = zhouyi.cast(input_data)
        yao = zhouyi_result.raw_data["yao"]
        dong = zhouyi_result.raw_data["dong_yao"]
        ben_gua = zhouyi_result.raw_data["ben_gua"]

        # 纳甲装卦
        najia = self._install_najia(yao)

        # 定世应
        shi_yao, ying_yao = self._calc_shi_ying(yao)

        # 排六亲
        day_gan = data.get("day_ganzhi", "甲子")[:1]
        liuqin = self._calc_liuqin(najia, day_gan)

        # 排六神
        liushen = self._calc_liushen(day_gan)

        # 变卦
        bian_yao = generate_bian_gua(yao, dong) if dong else yao
        bian_gua = get_hexagram_by_yao(bian_yao) if dong else ""

        return EngineResult(
            engine_id=self.id,
            raw_data={
                "yao": yao,
                "dong_yao": dong,
                "ben_gua": ben_gua,
                "bian_gua": bian_gua,
                "najia": najia,
                "shi_yao": shi_yao,
                "ying_yao": ying_yao,
                "liuqin": liuqin,
                "liushen": liushen,
                "day_gan": day_gan,
                "question_type": data.get("question_type", ""),
            },
            chart_data={"type": "liuyao_chart", "yao": yao, "dong_yao": dong},
        )

    def analyze(self, result: EngineResult) -> Analysis:
        data = result.raw_data
        professional = (
            f"本卦: {data['ben_gua']}\n"
            f"变卦: {data.get('bian_gua', '无')}\n"
            f"动爻: {data['dong_yao']}\n"
            f"世爻: 第{data['shi_yao']+1}爻, 应爻: 第{data['ying_yao']+1}爻\n"
            f"六亲: {data['liuqin']}\n"
            f"六神: {data['liushen']}\n"
        )

        # 用神选取
        yongshen = self._select_yongshen(data.get("question_type", ""), data["liuqin"])
        professional += f"用神: {yongshen}\n"

        return Analysis(engine_id=self.id, professional=professional, details=data)

    def interpret(self, analysis: Analysis,
                  permission_level: str = "free",
                  question_type: str = "") -> Report:
        content = analysis.professional
        data = analysis.details
        if permission_level in ("paid", "master", "admin", "super_admin"):
            content += "\n\n【通俗解读】\n" + self._popular_interpret(data)
        if permission_level in ("master", "admin", "super_admin"):
            content += "\n\n【教学解析】\n" + self._educational_interpret(data)
        return Report(
            engine_id=self.id,
            title=f"六爻预测 — {analysis.details.get('ben_gua', '')}",
            content=content, sections=[], permission_level=permission_level,
        )

    # ===== 解读层（规则化生成，不接 LLM） =====

    def _popular_interpret(self, data: dict) -> str:
        """付费层通俗解读：基于实测排盘数据，给出结构化、口语化的参考论断。"""
        ben_gua = data.get("ben_gua", "")
        bian_gua = data.get("bian_gua", "") or "无"
        dong = data.get("dong_yao", []) or []
        shi = data.get("shi_yao", 0)
        ying = data.get("ying_yao", 0)
        liuqin = data.get("liuqin", []) or []
        liushen = data.get("liushen", []) or []
        q_type = data.get("question_type", "") or "未指定"

        yongshen = self._select_yongshen(q_type, liuqin)
        ys_pos = [item["yao_index"] for item in liuqin if item.get("liuqin") == yongshen]
        if ys_pos:
            ys_desc = f"用神「{yongshen}」在本卦中出现 {len(ys_pos)} 处，落于第 {', '.join(str(p + 1) for p in ys_pos)} 爻"
            shen_at = [liushen[p] for p in ys_pos if p < len(liushen)]
            if shen_at:
                ys_desc += f"，临「{'/'.join(shen_at)}」"
        else:
            ys_desc = f"用神「{yongshen}」未直接上卦（可查伏神），需结合变卦与世应综合判断"

        dong_desc = "、".join(str(i + 1) for i in dong) if dong else "无"

        lines = [
            f"您本次占得「{ben_gua}」卦，所问之事（{q_type}）以「{yongshen or '用神待定'}」为核心用神。",
            f"世爻代表您自己，落于第 {shi + 1} 爻；应爻代表对方或外部环境，落于第 {ying + 1} 爻。",
            f"动爻在第 {dong_desc} 爻，由此化出变卦「{bian_gua}」，说明事情正在或即将发生转变。",
            ys_desc + "。",
            "六神（青龙、朱雀多主吉；白虎、玄武、螣蛇、勾陈主迟滞或隐忧）叠加在动爻与用神之上，可进一步判断吉凶趋势。",
            "整体以「用神旺衰、世应生克、动变走向」三者合参方得定论，以下排盘仅供直观参考。",
        ]
        return "\n".join(lines)

    def _educational_interpret(self, data: dict) -> str:
        """命理师层教学解析：讲清推算方法，并结合本次实算数据演示。"""
        ben_gua = data.get("ben_gua", "")
        bian_gua = data.get("bian_gua", "") or "无"
        dong = data.get("dong_yao", []) or []
        najia = data.get("najia", []) or []
        shi = data.get("shi_yao", 0)
        ying = data.get("ying_yao", 0)
        liuqin = data.get("liuqin", []) or []
        liushen = data.get("liushen", []) or []
        day_gan = data.get("day_gan", "甲")
        q_type = data.get("question_type", "") or "未指定"

        najia_str = "；".join(
            f"第{i + 1}爻 {n.get('gan', '')}{n.get('zhi', '')}" for i, n in enumerate(najia)
        ) if najia else "（未装卦）"
        liuqin_str = "，".join(item.get("liuqin", "") for item in liuqin)
        yongshen = self._select_yongshen(q_type, liuqin)
        dong_desc = "、".join(str(i + 1) for i in dong) if dong else "无"

        lines = [
            "一、纳甲装卦：为六爻配上天干地支，是六爻区别于《周易》卦辞占的核心。各爻干支如下——" + najia_str + "。",
            f"二、定世应：本卦「{ben_gua}」世爻在第 {shi + 1} 爻，应爻在第 {ying + 1} 爻（世为我、应为彼/环境）。",
            f"三、排六亲：以占问日干「{day_gan}」为我，各爻地支五行与日干论生克——生我者父母、同我者兄弟、我生者子孙、我克者妻财、克我者官鬼。本卦六亲自初爻至上为：{liuqin_str}。",
            f"四、用神选取：问「{q_type}」取「{yongshen or '需据具体事类定'}」为用神。",
            f"五、六神参断：自初爻起六神依次为——{'、'.join(liushen)}（青龙、朱雀多主吉；白虎、玄武、螣蛇、勾陈主迟滞或隐忧）。",
            f"六、动变断法：动爻在第 {dong_desc} 爻，动则变，变卦即事态转化之象；观用神在动变中的进退、世应之间的生克，可断吉凶趋势。",
        ]
        return "\n".join(lines)

    def render_chart(self, result: EngineResult) -> dict:
        return {"type": "liuyao_svg", "data": result.raw_data}

    # ===== 纳甲装卦 =====

    def _install_najia(self, yao: list) -> list:
        """
        纳甲装卦：为六爻配天干地支。
        - 地支：按下卦/上卦两个经卦查表（京房纳甲：阳顺阴逆）
        - 天干：按该卦所属八宫查表（乾内甲外壬 / 坤内乙外癸 / 坎戊 离己 震庚 巽辛 艮丙 兑丁）
        """
        key = tuple(yao)
        if key not in YAO_PALACE_SHI:
            # 若 yao 不在64卦范围内，返回甲子占位（保持兜底兼容）
            return [{"yao_index": i, "gan": "甲", "zhi": "子"} for i in range(6)]

        palace, _ = YAO_PALACE_SHI[key]
        inner = _get_trigram(yao[:3])   # 下卦（经卦）
        outer = _get_trigram(yao[3:6])  # 上卦（经卦）

        inner_gan = NAGAN_TABLE[palace]["inner"]
        outer_gan = NAGAN_TABLE[palace]["outer"]

        inner_zhi = NAZHI_TABLE[inner][:3]  # 初 二 三
        outer_zhi = NAZHI_TABLE[outer][3:6]  # 四 五 上

        najia = []
        for i in range(6):
            if i < 3:
                najia.append({"yao_index": i, "gan": inner_gan, "zhi": inner_zhi[i]})
            else:
                najia.append({"yao_index": i, "gan": outer_gan, "zhi": outer_zhi[i - 3]})
        return najia

    def _calc_shi_ying(self, yao: list) -> tuple:
        """
        定世应：
        - 本宫卦（八纯卦）→ 世爻=5（上爻），应=2
        - 一世→世0应3，二世→世1应4，三世→世2应5
        - 四世→世3应0，五世→世4应1
        - 游魂→世3应0，归魂→世2应5
        """
        key = tuple(yao)
        if key not in YAO_PALACE_SHI:
            return 2, 5  # 兜底：三世卦
        _, shi = YAO_PALACE_SHI[key]
        ying = (shi + 3) % 6
        return shi, ying

    def _calc_liuqin(self, najia: list, day_gan: str) -> list:
        """
        排六亲
        以日干为我, 确定各爻地支与日干的六亲关系
        生我=父母, 同我=兄弟, 我生=子孙, 我克=妻财, 克我=官鬼
        """
        day_wx = TIAN_GAN_WUXING.get(day_gan, "木")
        liuqin = []
        for item in najia:
            zhi = item.get("zhi", "子")
            zhi_wx = DI_ZHI_WUXING.get(zhi, "水")
            relation = get_relation(day_wx, zhi_wx)

            qin_map = {
                "被生": "父母", "比和": "兄弟", "生": "子孙",
                "克": "妻财", "被克": "官鬼",
            }
            liuqin.append({
                "yao_index": item["yao_index"],
                "liuqin": qin_map.get(relation, ""),
            })
        return liuqin

    def _calc_liushen(self, day_gan: str) -> list:
        """
        排六神 (根据日干定起点)
        甲乙→青龙, 丙丁→朱雀, 戊→勾陈, 己→螣蛇, 庚辛→白虎, 壬癸→玄武
        从初爻起, 按 青龙→朱雀→勾陈→螣蛇→白虎→玄武 排列
        """
        start_map = {
            "甲": "青龙", "乙": "青龙",
            "丙": "朱雀", "丁": "朱雀",
            "戊": "勾陈", "己": "螣蛇",
            "庚": "白虎", "辛": "白虎",
            "壬": "玄武", "癸": "玄武",
        }
        order = ["青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武"]
        start = start_map.get(day_gan, "青龙")
        start_idx = order.index(start)

        return [order[(start_idx + i) % 6] for i in range(6)]

    def _select_yongshen(self, question_type: str, liuqin: list) -> str:
        """用神选取"""
        yongshen_map = {
            "求财": "妻财", "求官": "官鬼", "求名": "父母",
            "求子": "子孙", "求合作": "兄弟",
            "婚姻": "妻财", "疾病": "官鬼", "失物": "妻财",
        }
        return yongshen_map.get(question_type, "")

