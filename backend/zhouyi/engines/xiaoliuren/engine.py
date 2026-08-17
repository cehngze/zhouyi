"""
S11 小六壬引擎
六宫定位 + 三步数算 + 分类速断 + 三端解读

输入: 农历月日时 或 公历日期(自动转农历)
排盘: 从大安起顺数月份→月宫(起因) → 顺数日子→日宫(过程) → 顺数时辰→时宫(结果)
分析: 三宫吉凶走势 + 六宫分类断辞(事业/婚姻/财运/健康/出行/求谋) + 三端解读
"""

from datetime import datetime
from typing import List as _List, Dict as _Dict, Optional

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)


# ============================================================
# 一、六宫完整数据
# ============================================================

LIU_GONG: _List[_Dict] = [
    {
        "name": "大安", "index": 1, "wuxing": "木", "fangwei": "东方",
        "shen": "青龙", "jixiong": "大吉", "season": "春",
        "shishen": "比肩", "number": "1、4、8",
        "shijue": "大安事事昌，求谋在东方，失物去不远，宅舍保安康。",
        "duanyu": "事事和合，安定不动，利于静守，不利武事。",
        "body": "肝胆、四肢、神经系统",
        "classify": {
            "事业": "工作稳定，适合守成，不宜大动。有贵人相助，但需耐心等待。",
            "婚姻": "感情稳定和合，已成者美满，未成者需慢慢培养。",
            "财运": "财源平稳，不求自来之小财，不宜投机冒险。",
            "健康": "身体康健，注意肝胆调养，勿过劳。",
            "出行": "出行平安，但未必有收获，宜稳不宜急。",
            "求谋": "所求之事可成，但需时日，不可急躁。",
            "失物": "失物在东方或附近，可寻回。",
            "官司": "官司和缓，宜调解不宜争讼。",
        },
    },
    {
        "name": "留连", "index": 2, "wuxing": "土", "fangwei": "南偏东",
        "shen": "勾陈", "jixiong": "中平偏凶", "season": "四季月",
        "shishen": "偏印", "number": "2、5、8",
        "shijue": "留连事难成，求谋日未明，官事凡有理，去者未回程。",
        "duanyu": "事迟难决，纠缠拖延，暗中阴谋，宜忍耐等待。",
        "body": "脾胃、消化系统、肌肉",
        "classify": {
            "事业": "工作拖延不顺，事情纠缠难清，需防小人暗算。",
            "婚姻": "感情纠缠不清，拖延难定，有第三者介入之象。",
            "财运": "财运迟滞，钱财进出缓慢，不宜借贷。",
            "健康": "慢性病缠绵，脾胃不和，需长期调养。",
            "出行": "出行受阻，拖延滞留，不宜远行。",
            "求谋": "所求难成，或成而迟延，宜另寻他路。",
            "失物": "失物难寻，或在他方，东南方向可试。",
            "官司": "官司缠绵不决，长期拖延，宜速了结。",
        },
    },
    {
        "name": "速喜", "index": 3, "wuxing": "火", "fangwei": "南方",
        "shen": "朱雀", "jixiong": "大吉", "season": "夏",
        "shishen": "食神", "number": "3、6、9",
        "shijue": "速喜喜来临，求财南方寻，失物午时见，官事有福音。",
        "duanyu": "喜事速来，有信至，有贵人在南方，凡事快速吉利。",
        "body": "心脏、眼目、血液系统",
        "classify": {
            "事业": "工作顺利，有升迁之喜，喜事速来，好消息将至。",
            "婚姻": "感情急速发展，有喜事临门，婚事可成。",
            "财运": "财运速来，求财在南方，有意外之喜。",
            "健康": "身体无碍，心跳加速为吉象，注意勿过亢。",
            "出行": "出行大吉，速去速回，有意外收获。",
            "求谋": "所求速成，喜事临门，宜抓住时机。",
            "失物": "失物可寻，午时前后在南方找到。",
            "官司": "官司有理，有好消息，速决为吉。",
        },
    },
    {
        "name": "赤口", "index": 4, "wuxing": "金", "fangwei": "西方",
        "shen": "白虎", "jixiong": "凶", "season": "秋",
        "shishen": "七杀", "number": "4、7、10",
        "shijue": "赤口主口舌，非是皆为凶，失物当有见，官事有刑伤。",
        "duanyu": "口舌争讼，惊恐伤灾，办事不顺，宜防争斗。",
        "body": "肺、呼吸系统、牙齿、筋骨",
        "classify": {
            "事业": "工作有口舌是非，上司压制，需谨言慎行。",
            "婚姻": "感情争吵不和，口舌争斗，恐有分离之象。",
            "财运": "财运有损，因口舌破财，不宜投资。",
            "健康": "身体有伤灾，注意肺呼吸系统，防刀伤。",
            "出行": "出行不利，防口舌争斗，西方不宜。",
            "求谋": "所求不顺，有阻碍争讼，宜退不宜进。",
            "失物": "失物难寻，或已损坏，西方可寻。",
            "官司": "官司不利，有刑伤，宜和解勿争。",
        },
    },
    {
        "name": "小吉", "index": 5, "wuxing": "木", "fangwei": "北偏东",
        "shen": "六合", "jixiong": "吉", "season": "春",
        "shishen": "正财", "number": "1、5、7",
        "shijue": "小吉最相宜，逢之百事吉，阴人来报喜，失物在坤维。",
        "duanyu": "小有吉利，凡事和合，宜求谋，有贵人在西南。",
        "body": "肝胆、筋骨、手足",
        "classify": {
            "事业": "工作小顺，有贵人提携，稳步上升。",
            "婚姻": "感情和合美满，有媒人说合，婚事可成。",
            "财运": "财运小吉，有正财进益，宜稳健经营。",
            "健康": "身体尚可，小病可愈，注意休息。",
            "出行": "出行吉利，有贵人相助，满载而归。",
            "求谋": "所求可成，小有收获，宜合伙协力。",
            "失物": "失物可寻，西南方向，有人拾得。",
            "官司": "官司有利，有人调解，和气解决。",
        },
    },
    {
        "name": "空亡", "index": 6, "wuxing": "水", "fangwei": "北方",
        "shen": "玄武", "jixiong": "凶", "season": "冬",
        "shishen": "偏财", "number": "2、6、10",
        "shijue": "空亡事不祥，行人有灾殃，求谋皆不利，凡事莫强求。",
        "duanyu": "万事空亡，凡事不成，谋为徒劳，宜守不宜进。",
        "body": "肾、泌尿系统、耳",
        "classify": {
            "事业": "工作落空，计划难成，不宜变动，宜守不宜进。",
            "婚姻": "感情空虚，难有结果，恐有分离之象。",
            "财运": "财运空虚，钱财落空，不宜投资求财。",
            "健康": "身体虚弱，肾气不足，需谨慎调养。",
            "出行": "出行不利，徒劳无功，防遗失欺骗。",
            "求谋": "所求难成，谋为徒劳，宜另择时机。",
            "失物": "失物难寻，已失散或被藏匿。",
            "官司": "官司不利，证据不足，恐有空败。",
        },
    },
]

# 六宫名→索引映射
GONG_INDEX = {g["name"]: g["index"] for g in LIU_GONG}

# 时辰地支→序数
SHICHEN_MAP = {
    "子": 1, "丑": 2, "寅": 3, "卯": 4,
    "辰": 5, "巳": 6, "午": 7, "未": 8,
    "申": 9, "酉": 10, "戌": 11, "亥": 12,
}

# 时辰时间段
SHICHEN_TIME = {
    1: "子时(23-01)", 2: "丑时(01-03)", 3: "寅时(03-05)", 4: "卯时(05-07)",
    5: "辰时(07-09)", 6: "巳时(09-11)", 7: "午时(11-13)", 8: "未时(13-15)",
    9: "申时(15-17)", 10: "酉时(17-19)", 11: "戌时(19-21)", 12: "亥时(21-23)",
}


def _count_gong(start: int, count: int) -> int:
    """
    从 start 宫起，顺数 count 步 → 落宫
    六宫循环: 1→2→3→4→5→6→1→...
    注: start 宫为第1步，数到 count 为止
    """
    return ((start - 1 + count - 1) % 6) + 1


def _hour_to_shichen(hour: int, minute: int = 0) -> int:
    """24小时制 → 时辰序数(子=1...亥=12)"""
    # 子时: 23:00-01:00 (跨日)
    if hour == 23 or hour == 0:
        return 1
    return ((hour + 1) // 2) + 1


# ============================================================
# 主引擎类
# ============================================================
class XiaoliurenEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "xiaoliuren"

    @property
    def name(self) -> str:
        return "小六壬"

    @property
    def priority(self) -> str:
        return "P0"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {"name": "method", "type": "enum", "required": True,
                 "options": ["time", "number", "random"], "default": "time",
                 "label": "起卦方式",
                 "options_labels": {"time": "时间起卦", "number": "数字起卦", "random": "随机起卦"},
                 "description": "小六壬起卦方式（参考梅花易数：时间 / 数字 / 随机）"},
                {"name": "calendar_type", "type": "enum", "required": False,
                 "options": ["solar", "lunar"], "default": "solar",
                 "label": "历法类型",
                 "options_labels": {"solar": "公历", "lunar": "农历"},
                 "description": "时间起卦时：公历自动转农历（默认公历）"},
                {"name": "year", "type": "int", "required": False,
                 "label": "年", "description": "时间起卦：年份（公历）"},
                {"name": "month", "type": "int", "required": False,
                 "label": "月", "description": "时间起卦：农历/公历月份"},
                {"name": "day", "type": "int", "required": False,
                 "label": "日", "description": "时间起卦：农历/公历日期"},
                {"name": "hour", "type": "int", "required": False,
                 "label": "时(0-23)", "description": "时间起卦：出生时(24小时制)"},
                {"name": "num1", "type": "int", "required": False,
                 "label": "数字一", "description": "数字起卦：第一数（对应农历月）"},
                {"name": "num2", "type": "int", "required": False,
                 "label": "数字二", "description": "数字起卦：第二数（对应农历日）"},
                {"name": "num3", "type": "int", "required": False,
                 "label": "数字三", "description": "数字起卦：第三数（对应时辰1-12）"},
                {"name": "question_type", "type": "str", "required": False,
                 "label": "问事类型", "description": "问事类型(事业/婚姻/财运/健康/出行/求谋/失物/官司)"},
            ]
        }

    # ---------------- cast ----------------
    def _to_lunar(self, year: int, month: int, day: int):
        """公历转农历，返回 (lunar_month, lunar_day, solar_str)"""
        solar_str = f"{year}年{month}月{day}日"
        try:
            from zhouyi.foundation.calendar_engine.converter import solar_to_lunar
            lunar = solar_to_lunar(year, month, day)
            lunar_month = lunar.month
            lunar_day = lunar.day
            if hasattr(lunar, "is_leap") and lunar.is_leap:
                lunar_month = lunar.month  # 闰月仍按当月数
        except Exception:
            lunar_month = month
            lunar_day = day
        return lunar_month, lunar_day, solar_str

    def cast(self, input_data: EngineInput) -> EngineResult:
        data = input_data.data
        method = (data.get("method") or "time").strip()
        qt = (data.get("question_type") or input_data.question_type or "").strip()

        # ---- 按起卦方式确定 农历月、农历日、时辰序数、来源说明 ----
        if method == "number":
            # 数字起卦：num1→农历月, num2→农历日, num3→时辰(1-12)
            n1 = int(data.get("num1") or 1)
            n2 = int(data.get("num2") or 1)
            n3 = int(data.get("num3") or 1)
            lunar_month = ((n1 - 1) % 12) + 1
            lunar_day = ((n2 - 1) % 30) + 1
            shichen = ((n3 - 1) % 12) + 1
            input_calendar = "数字起卦"
            solar_str = f"数字起卦：{n1}、{n2}、{n3}（月{lunar_month}/日{lunar_day}/时辰{shichen}）"
        elif method == "random":
            import random
            year = random.randint(1900, 2100)
            month = random.randint(1, 12)
            day = random.randint(1, 28)
            hour = random.randint(0, 23)
            lunar_month, lunar_day, solar_str = self._to_lunar(year, month, day)
            shichen = _hour_to_shichen(hour, 0)
            input_calendar = "随机起卦"
            solar_str = f"随机起卦：{year}年{month}月{day}日 时辰{shichen}"
        else:  # time（默认）
            cal_type = data.get("calendar_type", "solar")
            if cal_type == "lunar":
                lunar_month = int(data.get("month") or 1)
                lunar_day = int(data.get("day") or 1)
                solar_str = f"农历{lunar_month}月{lunar_day}日"
            else:
                year = int(data.get("year") or datetime.now().year)
                month = int(data.get("month") or 1)
                day = int(data.get("day") or 1)
                lunar_month, lunar_day, solar_str = self._to_lunar(year, month, day)
            hour = int(data.get("hour") or 12)
            shichen = _hour_to_shichen(hour, 0)
            input_calendar = "农历" if cal_type == "lunar" else "公历"

        # ---- 三步数算（共用） ----
        # 第一步: 从大安(1)起，顺数月份数 → 月宫(起因)
        month_gong_idx = _count_gong(1, lunar_month)
        # 第二步: 从月宫起，顺数日数 → 日宫(过程)
        day_gong_idx = _count_gong(month_gong_idx, lunar_day)
        # 第三步: 从日宫起，顺数时辰数 → 时宫(结果)
        time_gong_idx = _count_gong(day_gong_idx, shichen)

        month_info = LIU_GONG[month_gong_idx - 1]
        day_info = LIU_GONG[day_gong_idx - 1]
        time_info = LIU_GONG[time_gong_idx - 1]

        # 三宫吉凶走势
        trend = self._analyze_trend(month_info, day_info, time_info)

        raw = {
            "input_calendar": input_calendar,
            "method": method,
            "solar_str": solar_str,
            "lunar_month": lunar_month,
            "lunar_day": lunar_day,
            "shichen": shichen,
            "shichen_str": SHICHEN_TIME.get(shichen, f"时辰{shichen}"),
            "month_gong": month_info,
            "day_gong": day_info,
            "time_gong": time_info,
            "trend": trend,
            "question_type": qt,
            # 数算路径
            "calc_path": {
                "step1": f"大安起，顺数{lunar_month}步 → 月宫「{month_info['name']}」({month_info['jixiong']})",
                "step2": f"{month_info['name']}起，顺数{lunar_day}步 → 日宫「{day_info['name']}」({day_info['jixiong']})",
                "step3": f"{day_info['name']}起，顺数{shichen}步 → 时宫「{time_info['name']}」({time_info['jixiong']})",
            },
        }

        return EngineResult(
            engine_id=self.id,
            raw_data=raw,
            chart_data={
                "type": "xiaoliuren_chart",
                "month_gong": month_info,
                "day_gong": day_info,
                "time_gong": time_info,
                "trend": trend,
                "calc_path": raw["calc_path"],
            },
        )

    def _analyze_trend(self, month_g: dict, day_g: dict, time_g: dict) -> _Dict[str, object]:
        """三宫走势分析"""
        m_ji = "吉" in month_g["jixiong"]
        d_ji = "吉" in day_g["jixiong"]
        t_ji = "吉" in time_g["jixiong"]

        ji_count = sum([m_ji, d_ji, t_ji])
        xiong_count = 3 - ji_count

        # 走势判断
        if ji_count == 3:
            overall = "大吉"
            trend_desc = "三宫皆吉，事事顺遂，大吉之象"
            advice = "宜进取、宜行大事，把握时机"
        elif xiong_count == 3:
            overall = "大凶"
            trend_desc = "三宫皆凶，诸事不宜，大凶之象"
            advice = "宜守不宜进，静待时机转变"
        elif m_ji and d_ji and not t_ji:
            overall = "先吉后凶"
            trend_desc = "起因好、过程顺，但结果有变，先吉后凶"
            advice = "虎头蛇尾之象，需在后期格外谨慎"
        elif m_ji and not d_ji and t_ji:
            overall = "先难后易"
            trend_desc = "起因好但过程受阻，最终转好，先难后易"
            advice = "坚持到底终有转机，不可半途而废"
        elif not m_ji and d_ji and t_ji:
            overall = "渐入佳境"
            trend_desc = "起因不利但过程转好，结果更佳，渐入佳境"
            advice = "先苦后甜，坚持下去会越来越好"
        elif not m_ji and not d_ji and t_ji:
            overall = "否极泰来"
            trend_desc = "起因过程皆凶，但结果转吉，否极泰来"
            advice = "坚持到最后终有转机，不可放弃"
        elif m_ji and not d_ji and not t_ji:
            overall = "先吉后衰"
            trend_desc = "起因好但中途开始恶化，先吉后衰"
            advice = "宜急收手，不宜拖延，速速了断"
        elif not m_ji and d_ji and not t_ji:
            overall = "昙花一现"
            trend_desc = "起因不利，中途短暂好转，最终仍凶"
            advice = "勿被短暂好转迷惑，保持谨慎"
        else:
            overall = "中平"
            trend_desc = "吉凶参半，需结合问事具体分析"
            advice = "宜平稳行事，不宜大举"

        return {
            "overall": overall,
            "trend_desc": trend_desc,
            "advice": advice,
            "ji_count": ji_count,
            "xiong_count": xiong_count,
            "m_ji": m_ji, "d_ji": d_ji, "t_ji": t_ji,
        }

    # ---------------- analyze ----------------
    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data
        mg = d["month_gong"]
        dg = d["day_gong"]
        tg = d["time_gong"]
        trend = d["trend"]
        qt = d.get("question_type", "")

        # ---- professional 排盘文本 ----
        prof: _List[str] = []
        prof.append(f"【起卦】{d.get('input_calendar','')}  {d.get('solar_str','')}")
        prof.append(f"【农历】{d['lunar_month']}月{d['lunar_day']}日  {d['shichen_str']}")
        prof.append(f"【问事】{qt or '未指定'}")
        prof.append("")
        prof.append("【三步数算】")
        prof.append(f"  第一步: {d['calc_path']['step1']}")
        prof.append(f"  第二步: {d['calc_path']['step2']}")
        prof.append(f"  第三步: {d['calc_path']['step3']}")
        prof.append("")
        prof.append("┌──────┬────┬────┬────┬────┬──────┐")
        prof.append("│ 三宫 │宫名│五行│方位│六神│ 吉凶 │")
        prof.append("├──────┼────┼────┼────┼────┼──────┤")
        for label, g in (("月宫(起因)", mg), ("日宫(过程)", dg), ("时宫(结果)", tg)):
            prof.append(
                f"│{label:<6}│ {g['name']} │ {g['wuxing']} │{g['fangwei']:<4}│{g['shen']:<4}│{g['jixiong']:<6}│"
            )
        prof.append("└──────┴────┴────┴────┴────┴──────┘")
        prof.append("")
        prof.append("【诗诀】")
        prof.append(f"  月宫「{mg['name']}」: {mg['shijue']}")
        prof.append(f"  日宫「{dg['name']}」: {dg['shijue']}")
        prof.append(f"  时宫「{tg['name']}」: {tg['shijue']}")
        prof.append("")
        prof.append(f"【断语】{tg['duanyu']}")
        prof.append(f"【走势】{trend['overall']} — {trend['trend_desc']}")
        prof.append(f"【建议】{trend['advice']}")

        # 问事分类断辞
        if qt and qt in tg["classify"]:
            prof.append(f"【{qt}断辞】{tg['classify'][qt]}")

        professional = "\n".join(prof)

        # ---- popular 通俗解读 ----
        pop: _List[str] = []
        pop.append(f"【总体判断】{trend['overall']} — {trend['trend_desc']}")
        pop.append(f"  · 起因({mg['name']}): {'吉' if trend['m_ji'] else '凶'} — {mg['duanyu']}")
        pop.append(f"  · 过程({dg['name']}): {'吉' if trend['d_ji'] else '凶'} — {dg['duanyu']}")
        pop.append(f"  · 结果({tg['name']}): {'吉' if trend['t_ji'] else '凶'} — {tg['duanyu']}")
        pop.append(f"  · 吉凶比: {trend['ji_count']}吉 {trend['xiong_count']}凶")
        pop.append("")
        pop.append(f"【行动建议】{trend['advice']}")

        # 问事分类白话
        if qt and qt in tg["classify"]:
            pop.append(f"【{qt}详解】{tg['classify'][qt]}")
        elif qt:
            pop.append(f"【{qt}】暂无该分类的专项断辞，请参考总体判断。")

        # 时宫详细解读
        pop.append(f"【结果宫「{tg['name']}」详解】")
        pop.append(f"  · 五行: {tg['wuxing']}  方位: {tg['fangwei']}  六神: {tg['shen']}")
        pop.append(f"  · 对应身体: {tg['body']}")
        pop.append(f"  · 幸运数字: {tg['number']}")
        pop.append(f"  · 诗诀: {tg['shijue']}")

        popular = "\n".join(pop)

        # ---- educational 教学解析 ----
        edu: _List[str] = []
        edu.append(
            "【小六壬基础】小六壬又称「诸葛亮马前课」，是一种简便速断的占卜法。\n"
            "  以农历月、日、时三个数字，在六宫中依次顺数，三步定位。"
        )
        edu.append(
            "【六宫顺序与吉凶】\n"
            "  ① 大安(青龙·木·东方) — 大吉，事事和合\n"
            "  ② 留连(勾陈·土·南偏东) — 中平偏凶，事迟难决\n"
            "  ③ 速喜(朱雀·火·南方) — 大吉，喜事速来\n"
            "  ④ 赤口(白虎·金·西方) — 凶，口舌争讼\n"
            "  ⑤ 小吉(六合·木·北偏东) — 吉，小有吉利\n"
            "  ⑥ 空亡(玄武·水·北方) — 凶，万事空亡"
        )
        edu.append(
            "【三步数算 · 教学口诀】\n"
            "  正月从大安起，顺数月数 → 月宫（看起因）\n"
            "  再从月宫起，顺数日数 → 日宫（看过程）\n"
            "  再从日宫起，顺数时辰 → 时宫（看结果）\n"
            "  注: 时辰序数 子=1 丑=2 寅=3 卯=4 辰=5 巳=6 午=7 未=8 申=9 酉=10 戌=11 亥=12\n"
            f"  本案: 农历{d['lunar_month']}月{d['lunar_day']}日 {d['shichen_str']}"
        )
        edu.append(
            f"【本案数算过程】\n"
            f"  ① 大安(1)起，顺数{d['lunar_month']}步 → {mg['name']}({mg['index']}) [月宫·起因]\n"
            f"  ② {mg['name']}({mg['index']})起，顺数{d['lunar_day']}步 → {dg['name']}({dg['index']}) [日宫·过程]\n"
            f"  ③ {dg['name']}({dg['index']})起，顺数{d['shichen']}步 → {tg['name']}({tg['index']}) [时宫·结果]"
        )
        edu.append(
            "【三宫含义 · 教学】\n"
            "  · 月宫 = 起因：事情的起因、背景、初始状态\n"
            "  · 日宫 = 过程：事情的发展、变化、中间经过\n"
            "  · 时宫 = 结果：事情的结局、最终走向\n"
            "  断卦以时宫（结果）为主，月日宫为辅，三者走势综合判断。"
        )
        edu.append(
            "【走势九型 · 教学】\n"
            "  · 三吉 = 大吉    · 三凶 = 大凶\n"
            "  · 吉吉凶 = 先吉后凶    · 吉凶吉 = 先难后易\n"
            "  · 凶吉吉 = 渐入佳境    · 凶凶吉 = 否极泰来\n"
            "  · 吉凶凶 = 先吉后衰    · 凶吉凶 = 昙花一现\n"
            "  · 混合 = 中平\n"
            f"  本案走势: {trend['overall']} — {trend['trend_desc']}"
        )
        edu.append(
            "【六宫断辞口诀】\n"
            "  大安事事昌，求谋在东方\n"
            "  留连事难成，求谋日未明\n"
            "  速喜喜来临，求财南方寻\n"
            "  赤口主口舌，官事有刑伤\n"
            "  小吉最相宜，逢之百事吉\n"
            "  空亡事不祥，凡事莫强求"
        )

        educational = "\n".join(edu)

        # ---- details 结构化 ----
        details = {
            "lunar_month": d["lunar_month"],
            "lunar_day": d["lunar_day"],
            "shichen": d["shichen"],
            "shichen_str": d["shichen_str"],
            "solar_str": d.get("solar_str", ""),
            "month_gong": mg,
            "day_gong": dg,
            "time_gong": tg,
            "trend": trend,
            "calc_path": d["calc_path"],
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

        # sections 结构化
        sections: _List[dict] = []
        mg = d.get("month_gong", {})
        dg = d.get("day_gong", {})
        tg = d.get("time_gong", {})
        trend = d.get("trend", {})

        # 1. 基本信息
        items = []
        if d.get("input_calendar") == "公历" and d.get("solar_str"):
            items.append(f"公历: {d['solar_str']}")
        elif d.get("solar_str"):
            items.append(d["solar_str"])
        items.append(f"农历: {d.get('lunar_month','')}月{d.get('lunar_day','')}日")
        items.append(f"时辰: {d.get('shichen_str','')}")
        if d.get("question_type"):
            items.append(f"问事: {d['question_type']}")
        sections.append({"title": "基本信息", "content": "\n".join(items)})

        # 2. 三步数算
        cp = d.get("calc_path", {})
        sections.append({
            "title": "三步数算",
            "content": (
                f"第一步(月宫): {cp.get('step1','')}\n"
                f"第二步(日宫): {cp.get('step2','')}\n"
                f"第三步(时宫): {cp.get('step3','')}"
            ),
        })

        # 3. 三宫定位
        sections.append({
            "title": "三宫定位",
            "content": (
                f"月宫(起因): {mg.get('name','')} — {mg.get('jixiong','')} ({mg.get('wuxing','')}/{mg.get('shen','')})\n"
                f"日宫(过程): {dg.get('name','')} — {dg.get('jixiong','')} ({dg.get('wuxing','')}/{dg.get('shen','')})\n"
                f"时宫(结果): {tg.get('name','')} — {tg.get('jixiong','')} ({tg.get('wuxing','')}/{tg.get('shen','')})"
            ),
        })

        # 4. 诗诀
        sections.append({
            "title": "六宫诗诀",
            "content": (
                f"月宫「{mg.get('name','')}」: {mg.get('shijue','')}\n"
                f"日宫「{dg.get('name','')}」: {dg.get('shijue','')}\n"
                f"时宫「{tg.get('name','')}」: {tg.get('shijue','')}"
            ),
        })

        # 5. 走势判断
        sections.append({
            "title": "走势判断",
            "content": (
                f"{trend.get('overall','')} — {trend.get('trend_desc','')}\n"
                f"吉凶比: {trend.get('ji_count',0)}吉 {trend.get('xiong_count',0)}凶\n"
                f"建议: {trend.get('advice','')}"
            ),
        })

        # 6. 结果宫详解
        sections.append({
            "title": f"结果宫「{tg.get('name','')}」详解",
            "content": (
                f"断语: {tg.get('duanyu','')}\n"
                f"五行: {tg.get('wuxing','')}  方位: {tg.get('fangwei','')}  六神: {tg.get('shen','')}\n"
                f"对应身体: {tg.get('body','')}\n"
                f"幸运数字: {tg.get('number','')}"
            ),
        })

        # 7. 问事分类断辞
        qt = d.get("question_type", "")
        if qt and tg.get("classify", {}).get(qt):
            sections.append({"title": f"{qt}断辞", "content": tg["classify"][qt]})

        # 8. 权限说明
        if permission_level == "free":
            sections.append({
                "title": "权限说明",
                "content": "（免费层：展示完整排盘+诗诀+走势。升级付费可获「通俗解读（总体判断·行动建议·结果宫详解·问事专项）」；升级大师可获「教学解析（六宫基础·三步数算·走势九型·断辞口诀）」。）",
            })
        elif permission_level == "paid":
            sections.append({
                "title": "权限说明",
                "content": "（付费层：已开启通俗解读。升级大师可获完整教学解析。）",
            })

        title = f"小六壬速断 — {tg.get('name','')}（{trend.get('overall','')}）"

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
            "type": "xiaoliuren_chart",
            "month_gong": d.get("month_gong", {}),
            "day_gong": d.get("day_gong", {}),
            "time_gong": d.get("time_gong", {}),
            "trend": d.get("trend", {}),
            "calc_path": d.get("calc_path", {}),
        }
