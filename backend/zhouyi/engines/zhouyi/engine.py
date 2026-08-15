"""
S1 周易占卜引擎
起卦 + 多体系解卦 (卦辞爻辞义理解读)

起卦方式: 金钱卦/时间起卦/数字起卦/手动排卦/随机起卦
解卦层次: 卦辞爻辞彖象传 + 白话解读 + 梅花/纳甲辅助
"""

from typing import Optional, List as _List, Dict as _Dict, Any as _Any

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)
from zhouyi.foundation.bagua_engine import (
    BAGUA_YAO, get_hexagram_by_yao, generate_bian_gua,
    generate_hu_gua, generate_cuo_gua, generate_zong_gua,
    get_hexagram_info, get_hexagram_info_by_name, BAGUA_SYMBOL,
)


def _yao6_info(yao: _List[int]) -> _Dict[str, _Any]:
    """Wrapper: 调用 bagua 的 loader，获取完整卦对象；失败给最小兼容结构"""
    info = get_hexagram_info(yao) or {}
    # 若 loader 未命中（例如 yao 非标准 6 位），则至少填上 name/symbol
    if not info.get("name"):
        info = dict(info)
        info["name"] = get_hexagram_by_yao(yao)
    if not info.get("symbol"):
        # 从上下卦拼符号
        from zhouyi.foundation.bagua_engine import _yao_to_trigram
        try:
            lo = _yao_to_trigram(yao[:3])
            up = _yao_to_trigram(yao[3:6])
            info.setdefault("symbol", BAGUA_SYMBOL.get(up, "") + BAGUA_SYMBOL.get(lo, ""))
        except Exception:
            pass
    return info


class ZhouyiEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "zhouyi"

    @property
    def name(self) -> str:
        return "周易占卜"

    @property
    def priority(self) -> str:
        return "P0"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {
                    "name": "method",
                    "type": "enum",
                    "required": True,
                    "options": ["coins", "time", "number", "manual", "random"],
                    "label": "起卦方式",
                    "options_labels": {"coins": "金钱卦", "time": "时间起卦", "number": "数字起卦", "manual": "手动排卦", "random": "随机起卦"},
                    "description": "起卦方式",
                },
                {
                    "name": "coins_result",
                    "type": "list[int]",
                    "required": False,
                    "label": "金钱卦-抛掷结果(6次)",
                    "description": "金钱卦: 6次抛掷结果(每次2-3, 字背数)",
                },
                {
                    "name": "year", "type": "int", "required": False, "label": "年份", "description": "时间起卦: 年份",
                },
                {
                    "name": "month", "type": "int", "required": False, "label": "农历月份", "description": "时间起卦: 月份(农历)",
                },
                {
                    "name": "day", "type": "int", "required": False, "label": "农历日期", "description": "时间起卦: 日期(农历)",
                },
                {
                    "name": "hour", "type": "int", "required": False, "label": "时辰(1-12)", "description": "时间起卦: 时辰(1-12)",
                },
                {
                    "name": "num1", "type": "int", "required": False, "label": "第一个数字", "description": "数字起卦: 第一个数",
                },
                {
                    "name": "num2", "type": "int", "required": False, "label": "第二个数字", "description": "数字起卦: 第二个数",
                },
                {
                    "name": "manual_yao",
                    "type": "list[int]",
                    "required": False,
                    "label": "6爻阴阳(0阴1阳)",
                    "description": "手动排卦: 6爻阴阳(0阴1阳)",
                },
                {
                    "name": "dong_yao",
                    "type": "list[int]",
                    "required": False,
                    "label": "动爻索引(0-5)",
                    "description": "动爻索引(0-5)",
                },
            ]
        }

    def cast(self, input_data: EngineInput) -> EngineResult:
        """起卦"""
        data = input_data.data
        method = data.get("method", "coins")

        if method == "coins":
            yao, dong = self._cast_coins(data.get("coins_result", []))
        elif method == "time":
            yao, dong = self._cast_time(
                data.get("year", 2026), data.get("month", 1),
                data.get("day", 1), data.get("hour", 1),
            )
        elif method == "number":
            yao, dong = self._cast_number(
                data.get("num1", 1), data.get("num2", 2),
            )
        elif method == "manual":
            yao = data.get("manual_yao", [1, 1, 1, 1, 1, 1])
            dong = data.get("dong_yao", [])
        elif method == "random":
            import random
            yao = [random.randint(0, 1) for _ in range(6)]
            dong = [random.randint(0, 5)]
        else:
            yao = [1, 1, 1, 1, 1, 1]
            dong = []

        # 生成各卦
        ben_gua = get_hexagram_by_yao(yao)
        bian_yao = generate_bian_gua(yao, dong) if dong else yao
        bian_gua = get_hexagram_by_yao(bian_yao) if dong else ""
        hu_gua = get_hexagram_by_yao(generate_hu_gua(yao))
        cuo_gua = get_hexagram_by_yao(generate_cuo_gua(yao))
        zong_gua = get_hexagram_by_yao(generate_zong_gua(yao))

        return EngineResult(
            engine_id=self.id,
            raw_data={
                "method": method,
                "yao": yao,
                "dong_yao": dong,
                "ben_gua": ben_gua,
                "bian_gua": bian_gua,
                "hu_gua": hu_gua,
                "cuo_gua": cuo_gua,
                "zong_gua": zong_gua,
            },
            chart_data={
                "type": "hexagram",
                "yao": yao,
                "dong_yao": dong,
                "ben_gua": ben_gua,
                "bian_gua": bian_gua,
            },
        )

    def analyze(self, result: EngineResult) -> Analysis:
        """解卦分析：三层输出 (professional / popular / educational)"""
        data = result.raw_data
        yao = data.get("yao", [])
        dong = data.get("dong_yao", []) or []
        bian_yao = generate_bian_gua(yao, dong) if dong else yao

        ben_info = _yao6_info(yao)
        bian_info = _yao6_info(bian_yao) if dong else {}
        hu_info = _yao6_info(generate_hu_gua(yao)) if yao else {}

        # 取卦信息 helper
        def _i(info, key, default=""):
            v = info.get(key)
            return v if v not in (None, [], {}) else default

        ben_name = _i(ben_info, "name")
        ben_num = _i(ben_info, "number", 0)
        ben_symbol = _i(ben_info, "symbol")
        ben_upper = _i(ben_info, "upper")
        ben_lower = _i(ben_info, "lower")
        ben_gua_ci = _i(ben_info, "gua_ci")
        ben_da_xiang = _i(ben_info, "da_xiang")
        ben_yao_ci = _i(ben_info, "yao_ci", [])
        ben_xiao_xiang = _i(ben_info, "xiao_xiang", [])
        ben_summary = _i(ben_info, "summary")
        ben_popular = _i(ben_info, "popular")

        # ===== professional 层：卦辞+爻辞+小象+大象+卦序+符号+本/变/互/错/综 =====
        prof_lines: _List[str] = []
        if ben_num:
            prof_lines.append(f"【本卦】第{ben_num}卦 {ben_symbol} {ben_name}（{ben_upper}上{ben_lower}下）")
        else:
            prof_lines.append(f"【本卦】{ben_symbol} {ben_name}（{ben_upper}上{ben_lower}下）")
        if ben_gua_ci:
            prof_lines.append(f"卦辞：{ben_gua_ci}")
        if ben_da_xiang:
            prof_lines.append(f"大象：{ben_da_xiang}")
        # 6 爻爻辞
        yao_label = ["初", "二", "三", "四", "五", "上"]
        if isinstance(ben_yao_ci, list) and ben_yao_ci:
            prof_lines.append("爻辞：")
            for i in range(min(6, len(ben_yao_ci))):
                marker = " ⭐ 动爻" if i in dong else ""
                prof_lines.append(f"  {yao_label[i]}爻：{ben_yao_ci[i]}{marker}")
            # 乾/坤专用九六：若 yao_ci 有第 7 条（用九/用六）
            if len(ben_yao_ci) >= 7:
                prof_lines.append(f"  {ben_yao_ci[6]}")
        if isinstance(ben_xiao_xiang, list) and ben_xiao_xiang:
            prof_lines.append("小象：")
            for i in range(min(6, len(ben_xiao_xiang))):
                prof_lines.append(f"  {yao_label[i]}爻小象：{ben_xiao_xiang[i]}")
            if len(ben_xiao_xiang) >= 7:
                prof_lines.append(f"  {ben_xiao_xiang[6]}")

        # 变卦 / 互卦 / 错卦 / 综卦 标题行
        if dong and bian_info:
            bn = bian_info.get("number")
            bsym = bian_info.get("symbol", "")
            bna = bian_info.get("name", "")
            bu = bian_info.get("upper", "")
            bl = bian_info.get("lower", "")
            no = f"第{bn}卦 " if bn else ""
            prof_lines.append(f"【变卦】{no}{bsym} {bna}（{bu}上{bl}下）")
            if bian_info.get("gua_ci"):
                prof_lines.append(f"  卦辞：{bian_info['gua_ci']}")
            # 动爻对应的变爻爻辞
            if isinstance(bian_info.get("yao_ci"), list) and dong:
                for i in dong:
                    yc = bian_info["yao_ci"]
                    if 0 <= i < len(yc):
                        prof_lines.append(f"  → 变卦{yao_label[i]}爻：{yc[i]}")

        if hu_info:
            hn = hu_info.get("number")
            hsym = hu_info.get("symbol", "")
            hna = hu_info.get("name", "")
            hu = hu_info.get("upper", "")
            hl = hu_info.get("lower", "")
            no = f"第{hn}卦 " if hn else ""
            prof_lines.append(f"【互卦】{no}{hsym} {hna}（{hu}上{hl}下）")
            if hu_info.get("gua_ci"):
                prof_lines.append(f"  卦辞：{hu_info['gua_ci']}")

        # 错卦 / 综卦 一行式（精简）
        cuo_name = data.get("cuo_gua", "") or get_hexagram_by_yao(generate_cuo_gua(yao))
        zong_name = data.get("zong_gua", "") or get_hexagram_by_yao(generate_zong_gua(yao))
        if cuo_name or zong_name:
            prof_lines.append(f"【旁通】错卦（阴阳全反）：{cuo_name or '—'}    综卦（上下颠倒）：{zong_name or '—'}")

        # 动爻汇总
        if dong:
            labels = "、".join(f"{yao_label[i]}爻" for i in dong)
            prof_lines.append(f"【动爻】{labels}（共 {len(dong)} 爻动）")
        else:
            prof_lines.append("【动爻】无动爻（静卦，以本卦卦辞为主）")

        professional = "\n".join(prof_lines)

        # ===== popular 层：白话综合解读，按问事类区分，重点结合动爻 =====
        pop_lines: _List[str] = []
        if ben_summary:
            pop_lines.append(f"【本卦主旨】{ben_summary}")
        if ben_popular:
            pop_lines.append(f"【白话卦义】{ben_popular}")

        # 动爻白话精简版（基于爻辞的首段提示，不再堆砌全文）
        if dong and isinstance(ben_yao_ci, list) and ben_yao_ci:
            pop_lines.append("【动爻提示】（多爻动时，重点参考后动之爻与变卦）")
            for i in dong:
                if 0 <= i < len(ben_yao_ci):
                    yc_line = ben_yao_ci[i]
                    # 去掉 "初九：/ 六二：" 等前缀：找到第一个 "："
                    head, _, body = yc_line.partition("：")
                    body = body or yc_line
                    # 截断到首个句号或逗号（太长就截断）
                    short = body.split("。", 1)[0] + ("。" if "。" in body else "")
                    pop_lines.append(f"  · {yao_label[i]}爻({head.strip()})：{short}")
        elif not dong:
            pop_lines.append("【静卦提示】无动爻变机，事情整体趋势如本卦所述，宜持守观势，稳中求进。")

        # 变卦承接
        if dong and bian_info:
            bname = bian_info.get("name", "")
            bsummary = bian_info.get("summary", "")
            bpop = bian_info.get("popular", "")
            head = f"【趋势演变 · 变卦{bname}】"
            if bsummary:
                pop_lines.append(f"{head} {bsummary}")
            elif bpop:
                pop_lines.append(f"{head} {bpop[:80]}……")
            else:
                pop_lines.append(f"{head} 事情将从本卦之象，过渡到「{bname}」之境，宜通盘考虑前后两卦之性情。")

        # 互卦辅助
        if hu_info and hu_info.get("summary"):
            pop_lines.append(f"【过程细节 · 互卦{hu_info['name']}】{hu_info['summary']}")

        # 按问事类（question_type）的 1 句点题
        qt = (data.get("question_type") or "").strip()
        if qt:
            # 简易分类，基于 database 字段 summary 的语气给个建议前缀
            sug_map = {
                "事业": "关于事业与工作，建议：",
                "财运": "关于财运与投资，建议：",
                "婚恋": "关于婚恋情感，建议：",
                "学业": "关于学业考试，建议：",
                "健康": "关于健康养生，建议：",
                "出行": "关于出行与旅行，建议：",
                "官司": "关于官讼是非，建议：",
            }
            pre = sug_map.get(qt, f"关于「{qt}」，建议：")
            # 取本卦 popular 最后一句当模板
            tip = ben_popular.strip() if ben_popular else ben_summary or ""
            if tip:
                # 取末尾分句（句号分隔）的核心意思
                last = [s.strip() for s in tip.replace("！", "。").split("。") if s.strip()]
                tail = last[-1] if last else tip
                pop_lines.append(f"{pre}{tail}")
        popular = "\n".join(pop_lines)

        # ===== educational 层：卦序+由来+性情+上下卦象+爻位分析+易理+读书提示 =====
        edu_lines: _List[str] = []
        # 1) 周易卦序与经传定位
        if ben_num:
            edu_lines.append(
                f"【周易卦序】本卦为通行本周易第 {ben_num} 卦。"
                f" 上经 30 卦始于乾坤终于坎离，下经 34 卦始于咸恒终于既济未济；"
                f"此卦属{'上经' if ben_num <= 30 else '下经'}。"
            )
        # 2) 卦名、大象、取象由来
        name_note = {
            "乾":"纯阳为天，取天之刚健不息；卦德以「元亨利贞」四德为全。",
            "坤":"纯阴为地，取地之柔顺承载；以「牝马」「厚德载物」为喻。",
            "屯":"云雷交结未通，万物始生而难，故曰屯，难也。",
            "蒙":"山下出泉，泉流未达，如童蒙未发，宜养正启蒙。",
            "需":"云上于天，待时而雨，需者待也，利涉大川须慎待。",
            "讼":"天与水违行，其性相背，故生争讼，宜惕中道。",
        }
        if ben_name in name_note:
            edu_lines.append(f"【卦名义理】{name_note[ben_name]}")
        else:
            if ben_upper and ben_lower:
                edu_lines.append(
                    f"【卦名义理】{ben_name} 卦，{ben_upper}上{ben_lower}下。"
                    f" 大象所取为 {ben_da_xiang.split('，',1)[0] if ben_da_xiang else ''}。"
                )

        # 3) 上下卦性情分析（五行 / 阴阳 / 先天数 / 方位）
        from zhouyi.foundation.bagua_engine import (
            BAGUA_WUXING, BAGUA_YIN_YANG, XIANTIAN_NUM, HOUTIAN_FANGWEI,
        )
        if ben_lower and ben_upper:
            def _props(g):
                return f"五行{BAGUA_WUXING.get(g,'?')}、性{BAGUA_YIN_YANG.get(g,'?')}、先天{XIANTIAN_NUM.get(g,'?')}、方{HOUTIAN_FANGWEI.get(g,'?')}"
            edu_lines.append(
                f"【上下卦性情】内卦（{ben_lower}）：{_props(ben_lower)}；"
                f"外卦（{ben_upper}）：{_props(ben_upper)}。"
            )
            wu_lower = BAGUA_WUXING.get(ben_lower, "")
            wu_upper = BAGUA_WUXING.get(ben_upper, "")
            # 简单生克（木→火→土→金→水→木；克 木→土→水→火→金→木）
            SHENG = {"木":"火","火":"土","土":"金","金":"水","水":"木"}
            KE    = {"木":"土","土":"水","水":"火","火":"金","金":"木"}
            rel = ""
            if wu_lower and wu_upper:
                if wu_lower == wu_upper: rel = f"内外同属{wu_lower}，比和相助。"
                elif SHENG.get(wu_lower) == wu_upper: rel = f"内（{wu_lower}）生外（{wu_upper}），我去生他，多主付出、助力于外。"
                elif SHENG.get(wu_upper) == wu_lower: rel = f"外（{wu_upper}）生内（{wu_lower}），他来生我，多主外缘、贵人相助。"
                elif KE.get(wu_lower) == wu_upper:    rel = f"内（{wu_lower}）克外（{wu_upper}），我克他，主动进取但用力。"
                elif KE.get(wu_upper) == wu_lower:    rel = f"外（{wu_upper}）克内（{wu_lower}），他克我，易受压制或外部压力。"
            if rel:
                edu_lines.append(f"【内外生克】{rel}")

        # 4) 爻位分析（以刚柔当位 / 中正 / 应与 / 动爻位）
        POS_NAME = ["初（地）", "二（臣/下）", "三（人/君子）", "四（近君）", "五（君位）", "上（天/终）"]
        edu_lines.append("【爻位纲要】自下而上为 " + "、".join(POS_NAME) + "。")
        # 当位：1阳爻居奇(初、三、五) 2阴爻居偶(二、四、上) 为正
        if yao:
            dang = []
            for i, y in enumerate(yao):
                pos = ["初","二","三","四","五","上"][i]
                odd = (i % 2 == 0)  # 0,2,4 = 初、三、五 = 奇位（对应 1 阳当位）
                if odd and y == 1:
                    dang.append(f"{pos}爻")
                elif (not odd) and y == 0:
                    dang.append(f"{pos}爻")
            if dang:
                edu_lines.append("  · 当位（阴阳各得其所）之爻：" + "、".join(dang) + f"，共 {len(dang)}/6。")
            else:
                edu_lines.append("  · 六爻全「不当位」，往往意味现实与本分之间张力较大，宜谨慎调整。")
            # 二、五 中且正
            mid = []
            if yao[1] == 0: mid.append("二")   # 二阴居中（臣位得柔）
            if yao[4] == 1: mid.append("五")   # 五阳居中（君位得刚）
            if mid:
                edu_lines.append(f"  · 得中（二居下卦中、五居上卦中）且正：" + "、".join([f"{x}爻" for x in mid]) + "。")
            # 初上：始与终
            start_note = "初爻阳刚主动有为，宜打基础；" if yao[0] == 1 else "初爻阴柔宜守不宜进，重在起步。"
            end_note = "上爻阳刚谨防过亢、知进退；" if yao[5] == 1 else "上爻阴柔收敛，宜善其终。"
            edu_lines.append(f"  · 始与终：{start_note}{end_note}")

        # 5) 动爻教学解读（为什么这一爻动，它在卦中扮演什么）
        if dong and isinstance(ben_yao_ci, list) and len(ben_yao_ci) >= 6:
            edu_lines.append("【动爻义理】")
            for i in dong:
                yc = ben_yao_ci[i] if i < len(ben_yao_ci) else ""
                xx = ben_xiao_xiang[i] if isinstance(ben_xiao_xiang, list) and i < len(ben_xiao_xiang) else ""
                edu_lines.append(
                    f"  · {POS_NAME[i]} → 爻辞：{yc}" + (f"\n    小象：{xx}" if xx else "")
                )
        # 6) 读法建议
        edu_lines.append(
            "【读易参考】建议依次研读：①卦辞（占断总纲）→ ②彖传（释义）"
            "→ ③大象（君子如何用此卦）→ ④六爻爻辞（具体阶段）→ ⑤小象（每爻理据）"
            "；再参互卦看过程、变卦看结果、错卦看反面、综卦看对立面。"
        )
        educational = "\n".join(edu_lines)

        # details: 结构化信息（给 UI 消费）
        details = {
            "ben_gua": ben_name,
            "ben_num": ben_num,
            "ben_symbol": ben_symbol,
            "ben_upper": ben_upper,
            "ben_lower": ben_lower,
            "ben_gua_ci": ben_gua_ci,
            "ben_da_xiang": ben_da_xiang,
            "ben_summary": ben_summary,
            "bian_gua": data.get("bian_gua", "") or (bian_info.get("name") if bian_info else ""),
            "bian_num": bian_info.get("number") if bian_info else 0,
            "bian_symbol": bian_info.get("symbol") if bian_info else "",
            "hu_gua": data.get("hu_gua", "") or (hu_info.get("name") if hu_info else ""),
            "hu_symbol": hu_info.get("symbol") if hu_info else "",
            "cuo_gua": cuo_name,
            "zong_gua": zong_name,
            "dong_yao": dong,
            "dong_yao_labels": [f"{yao_label[i]}爻" for i in dong],
        }

        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

    def interpret(self, analysis: Analysis,
                  permission_level: str = "free",
                  question_type: str = "") -> Report:
        """生成解读报告：根据权限分层展示 professional/popular/educational + 富 sections"""
        d = analysis.details or {}

        # 主体 content：根据权限层追加
        parts = [analysis.professional or ""]

        if permission_level in ("paid", "master", "admin", "super_admin"):
            if analysis.popular:
                parts.append("\n\n【通俗解读】\n" + analysis.popular)

        if permission_level in ("master", "admin", "super_admin"):
            if analysis.educational:
                parts.append("\n\n【教学解析】\n" + analysis.educational)

        content = "\n".join(parts).strip()

        # Report.sections：UI 可用的结构化分节
        def _s(val):
            return val if isinstance(val, str) else (str(val) if val is not None else "")

        ben_num = d.get("ben_num") or ""
        ben_symbol = d.get("ben_symbol") or ""
        sections = []
        # 本卦
        ben_title = f"第{ben_num}卦 {ben_symbol} {d.get('ben_gua','')}" if ben_num else f"{ben_symbol} {d.get('ben_gua','')}"
        ben_content = "\n".join([x for x in [
            f"{d.get('ben_upper','')}上{d.get('ben_lower','')}下",
            f"卦辞：{d.get('ben_gua_ci','')}" if d.get('ben_gua_ci') else "",
            f"大象：{d.get('ben_da_xiang','')}" if d.get('ben_da_xiang') else "",
            f"主旨：{d.get('ben_summary','')}" if d.get('ben_summary') else "",
        ] if x])
        sections.append({"title": ben_title or "本卦", "content": ben_content})

        # 变卦
        if d.get("bian_gua"):
            bn = d.get("bian_num")
            bs = d.get("bian_symbol") or ""
            pre = f"第{bn}卦 " if bn else ""
            sections.append({
                "title": f"{pre}{bs} {d['bian_gua']}（变卦）",
                "content": "有动爻，则本卦「主当下与起因」，变卦「主趋势与结果」；二者结合通读方得全象。",
            })

        # 互卦
        if d.get("hu_gua"):
            hs = d.get("hu_symbol") or ""
            sections.append({
                "title": f"{hs} {d['hu_gua']}（互卦 · 过程/内情）",
                "content": "互卦由本卦二三四与三四五爻合出，代表事情内部演变、过程中间阶段。",
            })

        # 错 / 综
        if d.get("cuo_gua") or d.get("zong_gua"):
            sections.append({
                "title": "旁通 · 错卦 / 综卦",
                "content": f"错卦（阴阳全反，看待事情的反面视角）：{d.get('cuo_gua','—')}\n"
                           f"综卦（上下颠倒，对方立场或整体颠倒视角）：{d.get('zong_gua','—')}",
            })

        # 动爻
        if d.get("dong_yao_labels"):
            sections.append({
                "title": "动爻",
                "content": "、".join(d["dong_yao_labels"]),
            })

        # 免费权限提示
        note = ""
        if permission_level == "free":
            note = "（本报告为免费层：展示专业文本。升级到付费可获得「通俗解读」，升级到大师/管理员可获得「教学解析」。）"
        elif permission_level == "paid":
            note = "（本报告为付费层：已开启「通俗解读」。升级大师/管理员可获得完整「教学解析」，含卦序、内外生克、爻位等深度内容。）"
        if note:
            sections.append({"title": "权限说明", "content": note})

        # title 结构化：第N卦 符号 卦名（周易占卜）
        t_title = "周易占卜"
        if d.get("ben_gua"):
            if ben_num:
                t_title = f"周易占卜 · 第{ben_num}卦 {ben_symbol} {d['ben_gua']}"
            else:
                t_title = f"周易占卜 · {ben_symbol} {d['ben_gua']}"

        return Report(
            engine_id=self.id,
            title=t_title,
            content=content,
            sections=sections,
            permission_level=permission_level,
        )

    def render_chart(self, result: EngineResult) -> dict:
        """卦象渲染数据"""
        data = result.raw_data
        return {
            "type": "hexagram_svg",
            "yao": data.get("yao", []),
            "dong_yao": data.get("dong_yao", []),
            "ben_gua": data.get("ben_gua", ""),
            "bian_gua": data.get("bian_gua", ""),
        }

    # ===== 起卦方法 =====

    def _cast_coins(self, coins_result: list) -> tuple:
        """
        金钱卦
        每次抛掷3枚铜钱: 字(2)背(3)
        三字=6(老阴) 三背=9(老阳) 二字一背=7(少阳) 二背一字=8(少阴)
        6/8=阴, 7/9=阳, 6/9=动爻
        """
        yao = []
        dong = []
        for i, result in enumerate(coins_result[:6]):
            if result in (6, 8):
                yao.append(0)  # 阴
            else:
                yao.append(1)  # 阳
            if result in (6, 9):
                dong.append(i)
        if not yao:
            import random
            yao = [random.randint(0, 1) for _ in range(6)]
            dong = [random.randint(0, 5)]
        return yao, dong

    def _cast_time(self, year: int, month: int, day: int, hour: int) -> tuple:
        """
        时间起卦 (梅花易数方式)
        上卦 = (年数 + 月数 + 日数) % 8
        下卦 = (年数 + 月数 + 日数 + 时数) % 8
        动爻 = (年数 + 月数 + 日数 + 时数) % 6
        """
        year_num = year % 12 or 12  # 年数取生肖序
        upper = (year_num + month + day) % 8 or 8
        lower = (year_num + month + day + hour) % 8 or 8
        dong_idx = (year_num + month + day + hour) % 6 or 6

        from zhouyi.foundation.bagua_engine import BAGUA_YAO, XIANTIAN_NUM
        upper_gua = [k for k, v in XIANTIAN_NUM.items() if v == upper][0]
        lower_gua = [k for k, v in XIANTIAN_NUM.items() if v == lower][0]

        yao = BAGUA_YAO[lower_gua] + BAGUA_YAO[upper_gua]
        dong = [dong_idx - 1]  # 转为0-based

        return yao, dong

    def _cast_number(self, num1: int, num2: int) -> tuple:
        """
        数字起卦
        上卦 = num1 % 8
        下卦 = num2 % 8
        动爻 = (num1 + num2) % 6
        """
        upper = num1 % 8 or 8
        lower = num2 % 8 or 8
        dong_idx = (num1 + num2) % 6 or 6

        from zhouyi.foundation.bagua_engine import BAGUA_YAO, XIANTIAN_NUM
        upper_gua = [k for k, v in XIANTIAN_NUM.items() if v == upper][0]
        lower_gua = [k for k, v in XIANTIAN_NUM.items() if v == lower][0]

        yao = BAGUA_YAO[lower_gua] + BAGUA_YAO[upper_gua]
        dong = [dong_idx - 1]

        return yao, dong
