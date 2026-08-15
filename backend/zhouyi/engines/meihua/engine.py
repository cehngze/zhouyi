"""
S2 梅花易数引擎
体用生克 + 三端断卦（主卦/互卦/变卦）

与 S1 周易共享八卦卦象，但断卦以「体用五行生克」为核心，不主用卦辞。
起卦方式：时间 / 数字 / 方位 / 字数 / 物象 / 报数 / 随机
断卦层次：主卦（起始）→ 互卦（过程）→ 变卦（结局）三端体用生克
权限分层：professional（专业术语）/ popular（白话解读）/ educational（教学解析）
"""

from typing import List as _List, Dict as _Dict, Any as _Any, Tuple as _Tuple

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)
from zhouyi.foundation.bagua_engine import (
    BAGUA_YAO, BAGUA_SYMBOL, XIANTIAN_NUM, HOUTIAN_FANGWEI,
    BAGUA_WUXING, BAGUA_YIN_YANG,
    get_hexagram_by_yao, get_hexagram_info,
    generate_bian_gua, generate_hu_gua,
)
from zhouyi.foundation.wuxing_engine import (
    get_relation, get_sheng, get_ke, get_sheng_by, get_ke_by,
    get_season_status, WUXING,
)


# 八卦类象表（物象起卦 / 教学用）
BAGUA_WUXIANG = {
    "乾": ["天", "君", "父", "马", "首", "金", "玉", "圆"],
    "兑": ["泽", "少女", "口", "羊", "毁折", "喜悦", "言说"],
    "离": ["火", "日", "中女", "雉", "目", "电", "文书", "甲胄"],
    "震": ["雷", "长男", "龙", "足", "动", "声", "竹木"],
    "巽": ["风", "长女", "鸡", "股", "木", "绳", "长", "入"],
    "坎": ["水", "中男", "豕", "耳", "险", "陷", "血", "车"],
    "艮": ["山", "少男", "狗", "手", "止", "门", "径", "石"],
    "坤": ["地", "母", "牛", "腹", "众", "布", "釜", "柔顺"],
}

# 先天数 → 卦 反查（避免每次列表推导）
_XIANTIAN_INV = {v: k for k, v in XIANTIAN_NUM.items()}

# 卦数（先天数）用于应期
def _gua_num(gua: str) -> int:
    """返回卦的先天数（乾1 兑2 离3 震4 巽5 坎6 艮7 坤8）"""
    return XIANTIAN_NUM.get(gua, 0)


def _trigram_of(yao3: _List[int]) -> str:
    """三爻 → 经卦名"""
    for gua, pat in BAGUA_YAO.items():
        if yao3 == pat:
            return gua
    return "乾"


def _relation_human(rel: str) -> str:
    """体用关系 → 人话短句"""
    return {
        "生":   "用生体（他生我）— 大吉，他人助我，事易成",
        "被生": "体生用（我生他）— 泄耗，我付出多，事难成或需努力",
        "克":   "用克体（他克我）— 凶，外力压制，事不成或有大阻",
        "被克": "体克用（我克他）— 小吉，我制之，需力可成",
        "比和": "体用比和（同类）— 中吉，势均，平稳相助",
    }.get(rel, "未知关系")


def _relation_grade(rel: str) -> str:
    """体用关系 → 吉凶等级"""
    return {
        "生":   "大吉",
        "被生": "小凶（泄耗）",
        "克":   "凶",
        "被克": "小吉",
        "比和": "中吉",
    }.get(rel, "未知")


# 月份 → 季节
def _month_to_season(month: int) -> str:
    """农历月份 → 四季（以正月建寅为春始）"""
    # 寅卯春（正二三月） 巳午夏（四五六） 申酉秋（七八九） 亥子冬（十冬腊）
    # 简化：1-3春 4-6夏 7-9秋 10-12冬
    if month in (1, 2, 3):
        return "春"
    if month in (4, 5, 6):
        return "夏"
    if month in (7, 8, 9):
        return "秋"
    return "冬"


# 关系 → 推荐行动
_RELATION_ACTION = {
    "生":   "顺势而为，把握良机；外缘已至，宜主动接纳。",
    "被生": "宜守不宜攻，节流重于开源；付出有度，避免透支。",
    "克":   "避其锋芒，暂缓行动；寻求调解或转圜之策，忌硬碰。",
    "被克": "我占主动，宜进取但勿过；稳扎稳打可破局。",
    "比和": "宜和同协力，借助同道；平和中求进取，忌独断。",
}


class MeihuaEngine(DivinationEngine):
    """S2 梅花易数引擎"""

    @property
    def id(self) -> str:
        return "meihua"

    @property
    def name(self) -> str:
        return "梅花易数"

    @property
    def priority(self) -> str:
        return "P0"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {
                    "name": "method", "type": "enum", "required": True,
                    "options": ["time", "number", "fangwei", "zishu", "wuxiang", "baoshu", "random"],
                    "label": "起卦方式",
                    "options_labels": {
                        "time": "时间起卦", "number": "数字起卦", "fangwei": "方位起卦",
                        "zishu": "字数起卦", "wuxiang": "物象起卦", "baoshu": "报数起卦",
                        "random": "随机起卦",
                    },
                    "description": "梅花易数起卦方式",
                },
                {"name": "year", "type": "int", "required": False, "label": "年份", "description": "时间起卦: 年份"},
                {"name": "month", "type": "int", "required": False, "label": "农历月份", "description": "时间起卦: 月(农历)"},
                {"name": "day", "type": "int", "required": False, "label": "农历日期", "description": "时间起卦: 日(农历)"},
                {"name": "hour", "type": "int", "required": False, "label": "时辰(1-12)", "description": "时间起卦: 时辰(1-12)"},
                {"name": "num1", "type": "int", "required": False, "label": "第一个数字", "description": "数字/报数起卦: 第一个数"},
                {"name": "num2", "type": "int", "required": False, "label": "第二个数字", "description": "数字/报数起卦: 第二个数"},
                {"name": "num3", "type": "int", "required": False, "label": "第三个数字", "description": "数字/报数起卦: 第三个数（参与动爻）"},
                {"name": "fangwei", "type": "str", "required": False, "label": "方位", "description": "方位起卦: 方位(东/南/西/北/东南/西南/东北/西北)"},
                {"name": "text", "type": "str", "required": False, "label": "文字", "description": "字数起卦: 两字以上文字"},
                {"name": "wuxiang", "type": "str", "required": False, "label": "物象描述", "description": "物象起卦: 物象关键词(天/泽/火/雷/风/水/山/地 或 具体物)"},
                {"name": "question_type", "type": "str", "required": False, "label": "问事类型", "description": "问事类型"},
            ]
        }

    # =========================================================================
    # 1) cast() — 起卦 + 体用识别 + 互变卦生成
    # =========================================================================

    def cast(self, input_data: EngineInput) -> EngineResult:
        data = input_data.data
        method = data.get("method", "time")
        question_type = (data.get("question_type") or input_data.question_type or "").strip()

        # 1.1 起卦得到 6 爻 + 动爻
        if method == "time":
            yao, dong, meta = self._cast_time(
                data.get("year", 2026), data.get("month", 1),
                data.get("day", 1), data.get("hour", 1),
            )
        elif method == "number":
            yao, dong, meta = self._cast_number(
                data.get("num1", 1), data.get("num2", 2), data.get("num3"))
        elif method == "baoshu":
            yao, dong, meta = self._cast_baoshu(
                data.get("num1", 1), data.get("num2", 2), data.get("num3"))
        elif method == "fangwei":
            yao, dong, meta = self._cast_fangwei(
                data.get("fangwei", "东"), data.get("hour", 1),
            )
        elif method == "zishu":
            yao, dong, meta = self._cast_zishu(data.get("text", "梅花"))
        elif method == "wuxiang":
            yao, dong, meta = self._cast_wuxiang(data.get("wuxiang", "天"), data.get("hour", 1))
        elif method == "random":
            yao, dong, meta = self._cast_random()
        else:
            yao, dong, meta = self._cast_time(2026, 1, 1, 1)

        # 1.2 经卦识别
        lower_gua = _trigram_of(yao[:3])   # 下卦（内卦）
        upper_gua = _trigram_of(yao[3:6])  # 上卦（外卦）
        ben_gua_name = get_hexagram_by_yao(yao)

        # 1.3 体用判定（梅花核心：动爻所在卦为「用」，不动卦为「体」）
        # 多动爻跨上下卦时，以「首个动爻」为准（邵子传统）
        first_dong = dong[0] if dong else 0
        if first_dong >= 3:
            # 动爻在上卦 → 上卦为用、下卦为体
            ti_gua, yong_gua = lower_gua, upper_gua
            ti_pos, yong_pos = "下卦（内）", "上卦（外）"
        else:
            # 动爻在下卦 → 下卦为用、上卦为体
            ti_gua, yong_gua = upper_gua, lower_gua
            ti_pos, yong_pos = "上卦（外）", "下卦（内）"

        # 1.4 五行 + 体用关系（主卦）
        ti_wx = BAGUA_WUXING.get(ti_gua, "")
        yong_wx = BAGUA_WUXING.get(yong_gua, "")
        relation_main = get_relation(ti_wx, yong_wx)

        # 1.5 互卦（过程）
        hu_yao = generate_hu_gua(yao)
        hu_name = get_hexagram_by_yao(hu_yao)
        hu_lower = _trigram_of(hu_yao[:3])
        hu_upper = _trigram_of(hu_yao[3:6])
        # 互卦的体用：沿用主卦体用位置（体仍在原位）
        if first_dong >= 3:
            hu_ti, hu_yong = hu_lower, hu_upper
        else:
            hu_ti, hu_yong = hu_upper, hu_lower
        hu_ti_wx = BAGUA_WUXING.get(hu_ti, "")
        hu_yong_wx = BAGUA_WUXING.get(hu_yong, "")
        relation_hu = get_relation(hu_ti_wx, hu_yong_wx)

        # 1.6 变卦（结局）
        bian_yao = generate_bian_gua(yao, dong) if dong else yao
        bian_name = get_hexagram_by_yao(bian_yao) if dong else ""
        if dong:
            bian_lower = _trigram_of(bian_yao[:3])
            bian_upper = _trigram_of(bian_yao[3:6])
            if first_dong >= 3:
                bian_ti, bian_yong = bian_lower, bian_upper
            else:
                bian_ti, bian_yong = bian_upper, bian_lower
            bian_ti_wx = BAGUA_WUXING.get(bian_ti, "")
            bian_yong_wx = BAGUA_WUXING.get(bian_yong, "")
            relation_bian = get_relation(bian_ti_wx, bian_yong_wx)
        else:
            bian_lower = bian_upper = bian_ti = bian_yong = ""
            bian_ti_wx = bian_yong_wx = ""
            relation_bian = ""

        # 1.7 体卦旺衰（月令）
        month = data.get("month") or meta.get("month") or 1
        season = _month_to_season(month)
        ti_status = get_season_status(ti_wx, season) if ti_wx else ""

        # 1.8 应期推断（卦数 + 动爻数）
        # 邵子法：上卦数+下卦数+动爻数 = 应期总数；按时间单位（日/月/年）解读
        upper_num = _gua_num(upper_gua)
        lower_num = _gua_num(lower_gua)
        dong_num = (first_dong + 1) if dong else 0
        yingqi_total = upper_num + lower_num + dong_num

        return EngineResult(
            engine_id=self.id,
            raw_data={
                "method": method,
                "question_type": question_type,
                "yao": yao,
                "dong_yao": dong,
                "first_dong": first_dong,
                "upper_gua": upper_gua,
                "lower_gua": lower_gua,
                "ben_gua": ben_gua_name,
                "upper_symbol": BAGUA_SYMBOL.get(upper_gua, ""),
                "lower_symbol": BAGUA_SYMBOL.get(lower_gua, ""),
                # 体用（主卦）
                "ti_gua": ti_gua, "yong_gua": yong_gua,
                "ti_pos": ti_pos, "yong_pos": yong_pos,
                "ti_wx": ti_wx, "yong_wx": yong_wx,
                "relation_main": relation_main,
                # 互卦
                "hu_gua": hu_name, "hu_yao": hu_yao,
                "hu_ti": hu_ti, "hu_yong": hu_yong,
                "hu_ti_wx": hu_ti_wx, "hu_yong_wx": hu_yong_wx,
                "relation_hu": relation_hu,
                # 变卦
                "bian_gua": bian_name, "bian_yao": bian_yao,
                "bian_ti": bian_ti, "bian_yong": bian_yong,
                "bian_ti_wx": bian_ti_wx, "bian_yong_wx": bian_yong_wx,
                "relation_bian": relation_bian,
                # 旺衰
                "season": season, "month": month,
                "ti_status": ti_status,
                # 应期
                "upper_num": upper_num, "lower_num": lower_num, "dong_num": dong_num,
                "yingqi_total": yingqi_total,
                # 起卦元数据
                "cast_meta": meta,
            },
            chart_data={
                "type": "meihua_chart",
                "yao": yao,
                "dong_yao": dong,
                "upper_gua": upper_gua,
                "lower_gua": lower_gua,
                "ti_gua": ti_gua,
                "yong_gua": yong_gua,
                "hu_gua": hu_name,
                "bian_gua": bian_name,
            },
        )

    # =========================================================================
    # 2) analyze() — 三端体用生克 + 三层文本
    # =========================================================================

    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data
        qt = d.get("question_type", "")

        # ---------- professional 层 ----------
        prof: _List[str] = []
        prof.append(f"【起卦】{d.get('cast_meta', {}).get('desc', '')}")
        prof.append(
            f"【主卦】{d.get('lower_symbol','')}{d.get('upper_symbol','')} "
            f"{d.get('ben_gua','')}（{d.get('upper_gua','')}上{d.get('lower_gua','')}下）"
        )
        prof.append(
            f"【体用】体卦：{d.get('ti_gua','')}（{d.get('ti_pos','')}，五行{d.get('ti_wx','')}）  "
            f"用卦：{d.get('yong_gua','')}（{d.get('yong_pos','')}，五行{d.get('yong_wx','')}）"
        )
        prof.append(f"【动爻】第{d.get('first_dong',0)+1}爻（共{len(d.get('dong_yao',[]))}爻动）")

        # 主卦体用关系
        rel_main = d.get("relation_main", "")
        prof.append(f"【主卦·体用】{_relation_human(rel_main)}  →  {_relation_grade(rel_main)}")

        # 互卦
        if d.get("hu_gua"):
            prof.append(
                f"【互卦·过程】{d.get('hu_gua','')}  "
                f"体{d.get('hu_ti','')}({d.get('hu_ti_wx','')}) / 用{d.get('hu_yong','')}({d.get('hu_yong_wx','')})  "
                f"→ {_relation_human(d.get('relation_hu',''))}"
            )

        # 变卦
        if d.get("bian_gua"):
            prof.append(
                f"【变卦·结局】{d.get('bian_gua','')}  "
                f"体{d.get('bian_ti','')}({d.get('bian_ti_wx','')}) / 用{d.get('bian_yong','')}({d.get('bian_yong_wx','')})  "
                f"→ {_relation_human(d.get('relation_bian',''))}"
            )
        else:
            prof.append("【变卦·结局】无动爻，以主卦之象通断")

        # 旺衰
        if d.get("ti_status"):
            prof.append(
                f"【体卦旺衰】时值{d.get('season','')}令，体卦{d.get('ti_gua','')}（{d.get('ti_wx','')}）"
                f"处于「{d.get('ti_status','')}」位"
            )

        # 应期
        if d.get("yingqi_total"):
            prof.append(
                f"【应期参考】上卦数{d.get('upper_num',0)} + 下卦数{d.get('lower_num',0)} + 动爻数{d.get('dong_num',0)}"
                f" = {d.get('yingqi_total',0)}（按时间单位：近则日，中则月，远则年）"
            )

        professional = "\n".join(prof)

        # ---------- popular 层 ----------
        pop: _List[str] = []

        # 主卦白话断语
        rel_main = d.get("relation_main", "")
        grade_main = _relation_grade(rel_main)
        pop.append(f"【当下·主卦】{_relation_human(rel_main)}。整体态势：{grade_main}。")
        if _RELATION_ACTION.get(rel_main):
            pop.append(f"  行动建议：{_RELATION_ACTION[rel_main]}")

        # 过程
        rel_hu = d.get("relation_hu", "")
        if rel_hu:
            pop.append(f"【过程·互卦】事情发展中段：{_relation_human(rel_hu)} → {_relation_grade(rel_hu)}。")
            if _RELATION_ACTION.get(rel_hu):
                pop.append(f"  过程建议：{_RELATION_ACTION[rel_hu]}")

        # 结局
        rel_bian = d.get("relation_bian", "")
        if rel_bian:
            pop.append(f"【结局·变卦】最终走向：{_relation_human(rel_bian)} → {_relation_grade(rel_bian)}。")
            if _RELATION_ACTION.get(rel_bian):
                pop.append(f"  结局建议：{_RELATION_ACTION[rel_bian]}")
        else:
            pop.append("【结局】无动爻，主卦即终局，参看主卦断语。")

        # 三端综合吉凶
        pop.append(self._synthesis_judge(d))

        # 问事分类点题
        if qt:
            pop.append(self._question_advice(qt, rel_main, rel_hu, rel_bian, d.get("ti_status", "")))

        # 旺衰白话
        ts = d.get("ti_status", "")
        if ts:
            wang_map = {"旺": "体卦正当令、力量最盛，谋为易成", "相": "体卦次旺、力量充足",
                        "休": "体卦休养、力量平平", "囚": "体卦受困、力量不足",
                        "死": "体卦极弱、宜守不宜进"}
            pop.append(f"【体卦状态】{wang_map.get(ts, '状态不明')}（{ts}）")

        popular = "\n".join(pop)

        # ---------- educational 层 ----------
        edu: _List[str] = []
        edu.append(
            "【梅花易数·源流】梅花易数相传为邵康节（邵雍）观梅折花时偶得，"
            "以「体用生克」为断卦核心，不重卦辞爻辞，而以五行生克关系断吉凶。"
        )
        edu.append(
            "【体用判定】动爻所在之卦为「用卦」（他人/外境/事情客体），"
            "不动之卦为「体卦」（自己/主体）。体为主、用为客；体宜受生、不宜受克。"
        )
        edu.append(
            "【五行生克口诀】\n"
            "  · 用生体 → 大吉（他人助我）\n"
            "  · 体用比和 → 中吉（势均相助）\n"
            "  · 体克用 → 小吉（我制之，需力可成）\n"
            "  · 体生用 → 泄耗（我付出，事难成）\n"
            "  · 用克体 → 凶（外力克我，事不成）"
        )

        # 本案三端关系详解
        edu.append(
            f"【本案三端】\n"
            f"  · 主卦：体{d.get('ti_gua','')}({d.get('ti_wx','')}) {self._rel_arrow(rel_main)} 用{d.get('yong_gua','')}({d.get('yong_wx','')})  → {_relation_grade(rel_main)}\n"
            f"  · 互卦：体{d.get('hu_ti','')}({d.get('hu_ti_wx','')}) {self._rel_arrow(rel_hu)} 用{d.get('hu_yong','')}({d.get('hu_yong_wx','')})  → {_relation_grade(rel_hu)}\n"
            f"  · 变卦：体{d.get('bian_ti','')}({d.get('bian_ti_wx','')}) {self._rel_arrow(rel_bian)} 用{d.get('bian_yong','')}({d.get('bian_yong_wx','')})  → {_relation_grade(rel_bian)}"
        )

        # 旺衰教学
        edu.append(
            "【体卦旺衰】五行在四季有「旺相休囚死」之分：\n"
            "  春：木旺、火相、水休、金囚、土死\n"
            "  夏：火旺、土相、木休、水囚、金死\n"
            "  秋：金旺、水相、土休、火囚、木死\n"
            "  冬：水旺、木相、金休、土囚、火死\n"
            f"  本案时值{d.get('season','')}令，体卦{d.get('ti_gua','')}({d.get('ti_wx','')})为「{d.get('ti_status','')}」"
            f"——{'体旺则能任用，吉上加吉' if d.get('ti_status') in ('旺','相') else ('体弱则难任用，虽生亦减力' if d.get('ti_status') in ('囚','死') else '体卦平和，以生克关系为主')}。"
        )

        # 应期教学
        edu.append(
            f"【应期推法】邵子法：上卦先天数{d.get('upper_num',0)} + 下卦先天数{d.get('lower_num',0)} + 动爻数{d.get('dong_num',0)}"
            f" = {d.get('yingqi_total',0)}。单位取法：近事取日、中事取月、远事取年；"
            "另可参体卦与用卦之数差、动爻所在爻位（初爻近、上爻远）综合判断。"
        )

        # 物象补充
        ti_gua = d.get("ti_gua", "")
        yong_gua = d.get("yong_gua", "")
        if ti_gua in BAGUA_WUXIANG and yong_gua in BAGUA_WUXIANG:
            edu.append(
                f"【卦象类比】体卦{ti_gua}象：{'、'.join(BAGUA_WUXIANG[ti_gua][:5])}；"
                f"用卦{yong_gua}象：{'、'.join(BAGUA_WUXIANG[yong_gua][:5])}。"
                "可据此把抽象的体用关系具象化（如体坤用乾 → 地承天、母从父之象）。"
            )

        edu.append(
            "【读法参考】梅花断卦三要素：①看体用生克定主吉凶；"
            "②参互卦看中段转化；③看变卦知最终结局。"
            "再辅以旺衰定力量、应期定时日，则吉凶可断、趋避有方。"
        )

        educational = "\n".join(edu)

        # ---------- details 结构化 ----------
        details = {
            "method": d.get("method"),
            "ben_gua": d.get("ben_gua"),
            "upper_gua": d.get("upper_gua"),
            "lower_gua": d.get("lower_gua"),
            "upper_symbol": d.get("upper_symbol"),
            "lower_symbol": d.get("lower_symbol"),
            "ti_gua": d.get("ti_gua"),
            "yong_gua": d.get("yong_gua"),
            "ti_wx": d.get("ti_wx"),
            "yong_wx": d.get("yong_wx"),
            "ti_pos": d.get("ti_pos"),
            "yong_pos": d.get("yong_pos"),
            "dong_yao": d.get("dong_yao"),
            "first_dong": d.get("first_dong"),
            "relation_main": rel_main,
            "grade_main": _relation_grade(rel_main),
            "hu_gua": d.get("hu_gua"),
            "relation_hu": rel_hu,
            "grade_hu": _relation_grade(rel_hu),
            "bian_gua": d.get("bian_gua"),
            "relation_bian": rel_bian,
            "grade_bian": _relation_grade(rel_bian) if rel_bian else "",
            "season": d.get("season"),
            "ti_status": d.get("ti_status"),
            "yingqi_total": d.get("yingqi_total"),
            "upper_num": d.get("upper_num"),
            "lower_num": d.get("lower_num"),
            "dong_num": d.get("dong_num"),
        }

        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

    # =========================================================================
    # 3) interpret() — 按权限分层 + sections
    # =========================================================================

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

        # 起卦信息
        meta_desc = (d.get("method") or "") + "起卦"
        sections.append({"title": "起卦方式", "content": meta_desc})

        # 主卦
        ben = d.get("ben_gua", "")
        sym = (d.get("lower_symbol") or "") + (d.get("upper_symbol") or "")
        main_content = "\n".join([x for x in [
            f"{sym} {ben}（{d.get('upper_gua','')}上{d.get('lower_gua','')}下）",
            f"体卦：{d.get('ti_gua','')}（{d.get('ti_pos','')}，{d.get('ti_wx','')}）",
            f"用卦：{d.get('yong_gua','')}（{d.get('yong_pos','')}，{d.get('yong_wx','')}）",
            f"体用关系：{_relation_human(d.get('relation_main',''))}",
            f"吉凶：{d.get('grade_main','')}",
        ] if x])
        sections.append({"title": "主卦·当下", "content": main_content})

        # 互卦
        if d.get("hu_gua"):
            hu_content = "\n".join([
                f"{d.get('hu_gua','')}（互卦，代表过程）",
                f"体用：{_relation_human(d.get('relation_hu',''))}",
                f"吉凶：{d.get('grade_hu','')}",
            ])
            sections.append({"title": "互卦·过程", "content": hu_content})

        # 变卦
        if d.get("bian_gua"):
            bian_content = "\n".join([
                f"{d.get('bian_gua','')}（变卦，代表结局）",
                f"体用：{_relation_human(d.get('relation_bian',''))}",
                f"吉凶：{d.get('grade_bian','')}",
            ])
            sections.append({"title": "变卦·结局", "content": bian_content})
        else:
            sections.append({"title": "变卦·结局", "content": "无动爻，以主卦通断"})

        # 旺衰
        if d.get("ti_status"):
            sections.append({
                "title": "体卦旺衰",
                "content": f"时值{d.get('season','')}令，体卦{d.get('ti_gua','')}({d.get('ti_wx','')})为「{d.get('ti_status','')}」",
            })

        # 应期
        if d.get("yingqi_total"):
            sections.append({
                "title": "应期参考",
                "content": f"卦数合计 {d.get('yingqi_total',0)}（上{d.get('upper_num',0)} + 下{d.get('lower_num',0)} + 动{d.get('dong_num',0)}）",
            })

        # 权限说明
        note = ""
        if permission_level == "free":
            note = "（免费层：展示专业排盘。升级付费可获「通俗解读」，升级大师可获「教学解析」含源流、旺衰、应期详解。）"
        elif permission_level == "paid":
            note = "（付费层：已开启通俗解读。升级大师可获教学解析：梅花源流、体用口诀、旺衰、应期推法等。）"
        if note:
            sections.append({"title": "权限说明", "content": note})

        # title
        ti = d.get("ti_gua", "")
        yong = d.get("yong_gua", "")
        ben = d.get("ben_gua", "")
        sym = (d.get("lower_symbol") or "") + (d.get("upper_symbol") or "")
        title = f"梅花易数 · {sym} {ben}（体{ti}用{yong}）" if ben else "梅花易数"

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
            "type": "meihua_svg",
            "yao": d.get("yao", []),
            "dong_yao": d.get("dong_yao", []),
            "upper_gua": d.get("upper_gua", ""),
            "lower_gua": d.get("lower_gua", ""),
            "ti_gua": d.get("ti_gua", ""),
            "yong_gua": d.get("yong_gua", ""),
            "hu_gua": d.get("hu_gua", ""),
            "bian_gua": d.get("bian_gua", ""),
        }

    # =========================================================================
    # 4) 起卦方法实现
    # =========================================================================

    def _cast_time(self, year: int, month: int, day: int, hour: int) -> _Tuple[_List[int], _List[int], dict]:
        """
        时间起卦（梅花法定式）
        上卦 = (年数 + 月数 + 日数) % 8
        下卦 = (年数 + 月数 + 日数 + 时数) % 8
        动爻 = (年数 + 月数 + 日数 + 时数) % 6
        年数取生肖序：子1 丑2 ... 亥12（与农历年份对应）
        """
        # 年数：以地支序为准（年份 mod 12，0→12）
        year_num = year % 12 or 12
        upper = (year_num + month + day) % 8 or 8
        lower = (year_num + month + day + hour) % 8 or 8
        dong_idx = (year_num + month + day + hour) % 6 or 6

        upper_gua = _XIANTIAN_INV[upper]
        lower_gua = _XIANTIAN_INV[lower]
        yao = BAGUA_YAO[lower_gua] + BAGUA_YAO[upper_gua]
        dong = [dong_idx - 1]
        meta = {
            "desc": f"时间起卦：{year}年{month}月{day}日 时辰{hour}（年数{year_num}）",
            "year_num": year_num, "month": month, "upper": upper, "lower": lower, "dong_idx": dong_idx,
        }
        return yao, dong, meta

    def _cast_number(self, num1: int, num2: int, num3: int = 0) -> _Tuple[_List[int], _List[int], dict]:
        """
        数字起卦（三数法，num3 可缺省）
        上卦 = num1 % 8
        下卦 = num2 % 8
        动爻 = (num1 + num2 + num3) % 6  ← num3 缺省为 0，等价于两数法
        """
        upper = num1 % 8 or 8
        lower = num2 % 8 or 8
        dong_idx = (num1 + num2 + (num3 or 0)) % 6 or 6
        upper_gua = _XIANTIAN_INV[upper]
        lower_gua = _XIANTIAN_INV[lower]
        yao = BAGUA_YAO[lower_gua] + BAGUA_YAO[upper_gua]
        dong = [dong_idx - 1]
        n3_desc = f"、第三数{num3}（动爻参）" if num3 else ""
        meta = {"desc": f"数字起卦：第一数{num1}（上卦{upper_gua}）、第二数{num2}（下卦{lower_gua}）{n3_desc}", "month": 1}
        return yao, dong, meta

    def _cast_baoshu(self, num1: int, num2: int, num3: int = 0) -> _Tuple[_List[int], _List[int], dict]:
        """
        报数起卦（与数字起卦同算法，但语义为「心中默念问事后报数」）
        与 number 共享算法，meta 描述不同
        """
        yao, dong, _ = self._cast_number(num1, num2, num3)
        n3_desc = f"、{num3}" if num3 else ""
        meta = {"desc": f"报数起卦：默念问事后报数 {num1}、{num2}{n3_desc}", "month": 1}
        return yao, dong, meta

    def _cast_fangwei(self, fangwei: str, hour: int) -> _Tuple[_List[int], _List[int], dict]:
        """
        方位起卦
        上卦 = 来人方位对应的八卦（后天方位 → 先天卦数）
        下卦 = 时辰数 % 8
        动爻 = (上卦数 + 下卦数 + 时辰数) % 6  ← 修正：邵子法以方位+时辰合算
        """
        # 后天方位 → 卦
        FANGWEI_TO_GUA = {
            "东": "震", "东南": "巽", "南": "离", "西南": "坤",
            "西": "兑", "西北": "乾", "北": "坎", "东北": "艮",
        }
        fw = fangwei.strip()
        upper_gua = FANGWEI_TO_GUA.get(fw, "乾")
        upper_num = XIANTIAN_NUM[upper_gua]

        lower = hour % 8 or 8
        lower_gua = _XIANTIAN_INV[lower]
        lower_num = lower

        dong_idx = (upper_num + lower_num + hour) % 6 or 6
        yao = BAGUA_YAO[lower_gua] + BAGUA_YAO[upper_gua]
        dong = [dong_idx - 1]
        meta = {"desc": f"方位起卦：来人方位「{fw}」→ 上卦{upper_gua}；时辰{hour} → 下卦{lower_gua}", "month": 1}
        return yao, dong, meta

    def _cast_zishu(self, text: str) -> _Tuple[_List[int], _List[int], dict]:
        """
        字数起卦
        - 单字：笔画数 % 8 为上卦，笔画数 % 8 为下卦（同字上下同）
        - 两字：第一字笔画为上卦，第二字笔画为下卦
        - 三字以上：前半字数为上卦、后半字数为下卦；动爻 = 总笔画 % 6
        简化笔画计算（仅取 unicode 笔画近似：用 len 或简单映射；此处用字数法为主）
        """
        text = (text or "").strip()
        if not text:
            text = "梅花"
        chars = list(text)
        n = len(chars)
        if n == 1:
            # 单字：用 unicode 码点 % 8 近似
            strokes = ord(chars[0]) % 64 + 1
            upper = strokes % 8 or 8
            lower = upper
            dong_idx = (strokes * 2) % 6 or 6
        elif n == 2:
            s1 = ord(chars[0]) % 64 + 1
            s2 = ord(chars[1]) % 64 + 1
            upper = s1 % 8 or 8
            lower = s2 % 8 or 8
            dong_idx = (s1 + s2) % 6 or 6
        else:
            # 多字：前半字数和 % 8 为上，后半字数和 % 8 为下
            half = n // 2
            s1 = sum(ord(c) % 64 + 1 for c in chars[:half]) if half > 0 else 1
            s2 = sum(ord(c) % 64 + 1 for c in chars[half:]) if n - half > 0 else 1
            upper = s1 % 8 or 8
            lower = s2 % 8 or 8
            dong_idx = (s1 + s2) % 6 or 6

        upper_gua = _XIANTIAN_INV[upper]
        lower_gua = _XIANTIAN_INV[lower]
        yao = BAGUA_YAO[lower_gua] + BAGUA_YAO[upper_gua]
        dong = [dong_idx - 1]
        meta = {"desc": f"字数起卦：文字「{text[:10]}{'…' if len(text)>10 else ''}」共{n}字 → 上卦{upper_gua} 下卦{lower_gua}", "month": 1}
        return yao, dong, meta

    def _cast_wuxiang(self, wuxiang: str, hour: int) -> _Tuple[_List[int], _List[int], dict]:
        """
        物象起卦
        上卦 = 物象对应的八卦
        下卦 = 时辰数 % 8
        动爻 = (上卦数 + 下卦数 + 时辰数) % 6
        """
        keyword = (wuxiang or "").strip()
        # 物象 → 卦映射（关键词匹配）
        WUXIANG_TO_GUA = {
            "天": "乾", "云": "乾", "圆": "乾", "马": "乾",
            "泽": "兑", "口": "兑", "羊": "兑", "喜": "兑",
            "火": "离", "日": "离", "电": "离", "目": "离", "文": "离",
            "雷": "震", "龙": "震", "足": "震", "动": "震", "声": "震",
            "风": "巽", "鸡": "巽", "木": "巽", "绳": "巽",
            "水": "坎", "雨": "坎", "雪": "坎", "豕": "坎", "车": "坎",
            "山": "艮", "石": "艮", "门": "艮", "狗": "艮", "止": "艮",
            "地": "坤", "牛": "坤", "布": "坤", "母": "坤",
        }
        upper_gua = "乾"
        for k, v in WUXIANG_TO_GUA.items():
            if k in keyword:
                upper_gua = v
                break
        upper_num = XIANTIAN_NUM[upper_gua]
        lower = hour % 8 or 8
        lower_gua = _XIANTIAN_INV[lower]
        lower_num = lower
        dong_idx = (upper_num + lower_num + hour) % 6 or 6
        yao = BAGUA_YAO[lower_gua] + BAGUA_YAO[upper_gua]
        dong = [dong_idx - 1]
        meta = {"desc": f"物象起卦：物象「{keyword}」→ 上卦{upper_gua}；时辰{hour} → 下卦{lower_gua}", "month": 1}
        return yao, dong, meta

    def _cast_random(self) -> _Tuple[_List[int], _List[int], dict]:
        import random
        upper = random.randint(1, 8)
        lower = random.randint(1, 8)
        dong_idx = random.randint(1, 6)
        upper_gua = _XIANTIAN_INV[upper]
        lower_gua = _XIANTIAN_INV[lower]
        yao = BAGUA_YAO[lower_gua] + BAGUA_YAO[upper_gua]
        dong = [dong_idx - 1]
        meta = {"desc": f"随机起卦：上卦{upper_gua} 下卦{lower_gua} 动第{dong_idx}爻", "month": 1}
        return yao, dong, meta

    # =========================================================================
    # 5) 辅助：综合吉凶判断 + 问事分类 + 关系箭头
    # =========================================================================

    def _rel_arrow(self, rel: str) -> str:
        """关系 → 箭头符号"""
        return {
            "生": "←生—", "被生": "—生→",
            "克": "←克—", "被克": "—克→",
            "比和": "=比和=",
        }.get(rel, "?")

    def _synthesis_judge(self, d: dict) -> str:
        """三端综合吉凶：主卦为始、互卦为中、变卦为终"""
        rel_main = d.get("relation_main", "")
        rel_hu = d.get("relation_hu", "")
        rel_bian = d.get("relation_bian", "")

        # 关系打分：生=+2 比和=+1 被克=+1 克=-1 被生=-1（体生用为泄）
        score_map = {"生": 2, "比和": 1, "被克": 1, "克": -1, "被生": -1}
        s1 = score_map.get(rel_main, 0)
        s2 = score_map.get(rel_hu, 0)
        s3 = score_map.get(rel_bian, 0) if rel_bian else 0
        total = s1 + s2 + s3

        if total >= 4:
            verdict = "三端俱吉，大吉之象——事必成，宜果断进取。"
        elif total >= 2:
            verdict = "吉多于凶，整体向好——虽有波折，终可成功。"
        elif total == 0:
            verdict = "吉凶参半，中平之局——宜稳守待变，不冒进。"
        elif total >= -2:
            verdict = "凶多于吉，先难后易——宜退守蓄势，待时而动。"
        else:
            verdict = "三端俱凶，大不利——宜暂缓其事，避其锋芒，待时再谋。"

        return f"【三端综合】主{s1} + 互{s2} + 变{s3} = {total}。{verdict}"

    def _question_advice(self, qt: str, rel_main: str, rel_hu: str, rel_bian: str, ti_status: str) -> str:
        """按问事类型 + 体用关系给 1 句话建议"""
        # 基础吉凶
        is_ji = rel_main in ("生", "比和") or (rel_main == "被克" and ti_status in ("旺", "相"))
        is_xiong = rel_main in ("克",) or (rel_main == "被生" and ti_status in ("死", "囚"))

        advice_map = {
            "事业": ("事业升迁、工作谋为", "上下同心、贵人提携", "上级压制、同事掣肘"),
            "财运": ("求财问利", "财来就我、收益可观", "破财耗损、投资宜慎"),
            "婚恋": ("婚恋感情", "情投意合、良缘可成", "口舌是非、缘分未到"),
            "学业": ("学业考试", "文思通畅、考运亨通", "心神不宁、需防失误"),
            "健康": ("健康疾病", "调养得宜、康复有望", "病势缠绵、宜速就医"),
            "出行": ("出行远行", "一路平安、出行有利", "路途多阻、宜改期"),
            "官司": ("官讼是非", "理直气壮、胜诉可期", "理屈受屈、宜和解"),
        }
        info = advice_map.get(qt, (f"「{qt}」", "顺势可为", "宜谨慎"))

        if is_ji:
            return f"【{qt}建议】{info[0]}：{info[1]}。"
        if is_xiong:
            return f"【{qt}建议】{info[0]}：{info[2]}。"
        return f"【{qt}建议】{info[0]}：吉凶参半，宜审时度势、稳中求进。"
