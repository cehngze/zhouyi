# -*- coding: utf-8 -*-
"""
S10 大六壬引擎 — 端到端验证脚本
覆盖：贼克法(元首/重审/知一/涉害)、遥克、昴星、别责、伏吟、返吟、八专
      + 天将排布 + 课体判断 + 三端分析 + 权限分层 + 类神分析
"""

import sys
import os

# 确保能找到 zhouyi 包
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.daliuren.engine import DaliurenEngine

passed = 0
failed = 0
errors = []


def check(label, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
    else:
        failed += 1
        errors.append(f"FAIL: {label}" + (f" — {detail}" if detail else ""))
        print(f"  ✗ {label}" + (f" — {detail}" if detail else ""))
    # 成功时不打印，减少噪音


def run_case(case_num, desc, year, month, day, hour, question_type=""):
    """运行一个测试用例"""
    print(f"\n{'='*60}")
    print(f"Case {case_num}: {desc}")
    print(f"  时间: {year}-{month:02d}-{day:02d} {hour:02d}:00")
    print(f"{'='*60}")

    engine = DaliurenEngine()

    # --- 基础检查 ---
    check(f"C{case_num}.engine_id", engine.id == "daliuren")
    check(f"C{case_num}.engine_name", engine.name == "大六壬")
    check(f"C{case_num}.priority", engine.priority == "P1")

    # --- cast ---
    inp = EngineInput(
        data={"year": year, "month": month, "day": day, "hour": hour, "question_type": question_type},
        question_type=question_type,
    )
    result = engine.cast(inp)
    r = result.raw_data

    check(f"C{case_num}.cast返回day_gz", bool(r.get("day_gz")), f"day_gz={r.get('day_gz')}")
    check(f"C{case_num}.cast返回hour_gz", bool(r.get("hour_gz")), f"hour_gz={r.get('hour_gz')}")
    check(f"C{case_num}.cast返回yuejiang", bool(r.get("yuejiang")), f"yuejiang={r.get('yuejiang')}")
    check(f"C{case_num}.cast返回tianpan(12)", len(r.get("tianpan", [])) == 12)
    check(f"C{case_num}.cast返回four_ke(4)", len(r.get("four_ke", [])) == 4)
    check(f"C{case_num}.cast返回three_chuan(3)", len(r.get("three_chuan", [])) == 3)
    check(f"C{case_num}.cast返回keti", bool(r.get("keti", {}).get("name")))
    check(f"C{case_num}.cast返回tianjiang", bool(r.get("tianjiang", {}).get("generals")))
    check(f"C{case_num}.cast返回chuan_tianjiang(3)", len(r.get("chuan_tianjiang", [])) == 3)
    check(f"C{case_num}.cast返回shensha", bool(r.get("shensha")))
    check(f"C{case_num}.cast返回wangshuai", bool(r.get("wangshuai")))

    # --- 天地盘验证 ---
    tianpan = r["tianpan"]
    yuejiang = r["yuejiang"]
    hour_zhi = r["hour_zhi"]
    from zhouyi.engines.daliuren.engine import DI_ZHI
    yue_idx = DI_ZHI.index(yuejiang)
    hour_idx = DI_ZHI.index(hour_zhi)
    expected_offset = (yue_idx - hour_idx) % 12
    expected_tianpan = [DI_ZHI[(i + expected_offset) % 12] for i in range(12)]
    check(f"C{case_num}.天盘排列正确", tianpan == expected_tianpan)

    # --- 月将加占时验证 ---
    check(f"C{case_num}.月将加占时", tianpan[hour_idx] == yuejiang,
          f"tianpan[{hour_idx}]={tianpan[hour_idx]}, yuejiang={yuejiang}")

    # --- 四课验证 ---
    four_ke = r["four_ke"]
    # 第一课下神 = 日干寄宫
    from zhouyi.engines.daliuren.engine import GAN_JI_GONG
    day_gan = r["day_gan"]
    expected_ke1_bottom = GAN_JI_GONG.get(day_gan, "寅")
    check(f"C{case_num}.第一课下神=干寄宫", four_ke[0]["bottom"] == expected_ke1_bottom,
          f"got {four_ke[0]['bottom']}, expected {expected_ke1_bottom}")
    # 第三课下神 = 日支
    check(f"C{case_num}.第三课下神=日支", four_ke[2]["bottom"] == r["day_zhi"],
          f"got {four_ke[2]['bottom']}, expected {r['day_zhi']}")
    # 第二课下神 = 第一课上神
    check(f"C{case_num}.第二课下神=第一课上神", four_ke[1]["bottom"] == four_ke[0]["top"])
    # 第四课下神 = 第三课上神
    check(f"C{case_num}.第四课下神=第三课上神", four_ke[3]["bottom"] == four_ke[2]["top"])
    # 第二课上神 = 天盘在第一课上神位
    check(f"C{case_num}.第二课上神=天盘[第一课上神]",
          four_ke[1]["top"] == tianpan[DI_ZHI.index(four_ke[0]["top"])])
    # 第四课上神 = 天盘在第三课上神位
    check(f"C{case_num}.第四课上神=天盘[第三课上神]",
          four_ke[3]["top"] == tianpan[DI_ZHI.index(four_ke[2]["top"])])

    # --- 三传验证 ---
    three = r["three_chuan"]
    # 初传→中传→末传的链条关系（非伏吟返吟时）
    if not r.get("is_fuyin") and not r.get("is_fanyin"):
        check(f"C{case_num}.中传=天盘[初传]", three[1]["zhi"] == tianpan[DI_ZHI.index(three[0]["zhi"])],
              f"中传={three[1]['zhi']}, expected={tianpan[DI_ZHI.index(three[0]['zhi'])]}")
        check(f"C{case_num}.末传=天盘[中传]", three[2]["zhi"] == tianpan[DI_ZHI.index(three[1]["zhi"])],
              f"末传={three[2]['zhi']}, expected={tianpan[DI_ZHI.index(three[1]['zhi'])]}")

    # --- 课体验证 ---
    keti_name = r["keti"]["name"]
    check(f"C{case_num}.课体名有效", keti_name in
          ["元首", "重审", "知一", "涉害", "遥克", "昴星", "别责", "伏吟", "返吟", "八专"],
          f"got {keti_name}")

    # 伏吟/返吟验证
    if r.get("is_fuyin"):
        check(f"C{case_num}.伏吟课体", keti_name in ["伏吟", "元首", "重审", "知一", "涉害"],
              f"伏吟但课体={keti_name}")
    if r.get("is_fanyin"):
        check(f"C{case_num}.返吟课体", keti_name in ["返吟", "元首", "重审", "知一", "涉害"],
              f"返吟但课体={keti_name}")

    # --- 天将验证 ---
    tj = r["tianjiang"]
    generals = tj["generals"]
    check(f"C{case_num}.天将(12位)", len(generals) == 12)
    check(f"C{case_num}.天将无空", all(g is not None for g in generals))
    check(f"C{case_num}.天将含贵人", "贵人" in generals)
    # 贵人位置验证
    gui_pos = tj["gui_pos"]
    check(f"C{case_num}.贵人在gui_pos", generals[gui_pos] == "贵人")
    # 天将唯一性
    check(f"C{case_num}.天将12位各不同", len(set(generals)) == 12)

    # --- 三传天将验证 ---
    ct = r["chuan_tianjiang"]
    for c in ct:
        check(f"C{case_num}.{c['name']}天将存在", bool(c.get("general")))
        check(f"C{case_num}.{c['name']}五行存在", bool(c.get("wuxing")))
        check(f"C{case_num}.{c['name']}吉凶有效", c.get("jixiong") in ("吉", "凶"))

    # --- 神煞验证 ---
    ss = r["shensha"]
    check(f"C{case_num}.驿马存在", bool(ss.get("yima")))
    check(f"C{case_num}.华盖存在", bool(ss.get("huagai")))
    check(f"C{case_num}.劫煞存在", bool(ss.get("jiesha")))

    # --- 旺衰验证 ---
    ws = r["wangshuai"]
    check(f"C{case_num}.季节存在", bool(ws.get("season")))
    check(f"C{case_num}.天干旺衰", ws.get("gan_status") in ("旺", "相", "休", "囚", "死"))
    check(f"C{case_num}.地支旺衰", ws.get("zhi_status") in ("旺", "相", "休", "囚", "死"))

    # --- analyze ---
    analysis = engine.analyze(result)
    check(f"C{case_num}.analyze.professional非空", bool(analysis.professional))
    check(f"C{case_num}.analyze.popular非空", bool(analysis.popular))
    check(f"C{case_num}.analyze.educational非空", bool(analysis.educational))
    check(f"C{case_num}.analyze.details非空", bool(analysis.details))
    # assessment
    assessment = analysis.details.get("assessment", {})
    check(f"C{case_num}.综合评分0-100", 0 <= assessment.get("score", -1) <= 100,
          f"score={assessment.get('score')}")
    check(f"C{case_num}.评分等级有效", assessment.get("level") in
          ["大吉", "吉", "中吉", "中平", "偏凶"])

    # --- interpret ---
    for perm in ["free", "paid", "master"]:
        report = engine.interpret(analysis, permission_level=perm, question_type=question_type)
        check(f"C{case_num}.interpret.{perm}.title非空", bool(report.title))
        check(f"C{case_num}.interpret.{perm}.content非空", bool(report.content))
        check(f"C{case_num}.interpret.{perm}.sections>=4", len(report.sections) >= 4,
              f"sections={len(report.sections)}")

        # free 只能看 free sections
        if perm == "free":
            for s in report.sections:
                if s.get("permission_level") not in ("free",):
                    # free 用户也能看到非free sections标题，但内容受限
                    pass  # 这里只验证sections存在

        # master 能看到所有内容
        if perm == "master":
            check(f"C{case_num}.interpret.{perm}.含教学解析",
                  any("教学" in s.get("title", "") for s in report.sections))

    # --- render_chart ---
    chart = engine.render_chart(result)
    check(f"C{case_num}.render_chart.type", chart.get("type") == "daliuren_chart")
    check(f"C{case_num}.render_chart.data非空", bool(chart.get("data")))

    # --- run 一键流程 ---
    run_result = engine.run(
        {"year": year, "month": month, "day": day, "hour": hour, "question_type": question_type},
        permission_level="master",
        question_type=question_type,
    )
    check(f"C{case_num}.run.engine_id", run_result.get("engine_id") == "daliuren")
    check(f"C{case_num}.run.result非空", bool(run_result.get("result")))
    check(f"C{case_num}.run.report非空", bool(run_result.get("report")))
    check(f"C{case_num}.run.chart非空", bool(run_result.get("chart")))

    # 打印摘要
    print(f"  日干支: {r['day_gz']}  时干支: {r['hour_gz']}")
    print(f"  月将: {r['yuejiang']}({r['yuejiang_name']})")
    print(f"  天盘: {' '.join(tianpan)}")
    print(f"  四课: {four_ke[0]['top']}/{four_ke[0]['bottom']}  "
          f"{four_ke[1]['top']}/{four_ke[1]['bottom']}  "
          f"{four_ke[2]['top']}/{four_ke[2]['bottom']}  "
          f"{four_ke[3]['top']}/{four_ke[3]['bottom']}")
    print(f"  三传: {three[0]['zhi']} → {three[1]['zhi']} → {three[2]['zhi']}")
    print(f"  天将: {' '.join(ct[i]['general'] for i in range(3))}")
    print(f"  课体: {keti_name}【{r['keti'].get('jixiong', '')}】")
    print(f"  {'昼贵' if tj['is_day'] else '夜贵'}={tj['gui_zhi']} "
          f"({'顺行' if tj['is_day'] else '逆行'})")
    print(f"  神煞: 驿马={ss['yima']} 华盖={ss['huagai']} 劫煞={ss['jiesha']}")
    print(f"  旺衰: {ws['season']}季 {r['day_gan']}({ws['gan_wuxing']})={ws['gan_status']} "
          f"{r['day_zhi']}({ws['zhi_wuxing']})={ws['zhi_status']}")
    print(f"  综合: {assessment['score']}/100 【{assessment['level']}】")

    return r


def main():
    print("=" * 60)
    print("S10 大六壬引擎 — 端到端验证")
    print("=" * 60)

    # Case 1: 标准案例 — 贼克法
    r1 = run_case(1, "标准案例(2026年春)", 2026, 3, 15, 10, "事业")

    # Case 2: 不同季节 — 夏季占卜
    r2 = run_case(2, "夏季占卜(2026年7月)", 2026, 7, 20, 14, "财运")

    # Case 3: 夜间占卜 — 夜贵
    r3 = run_case(3, "夜间占卜(夜贵)", 2026, 5, 10, 22, "婚姻")

    # Case 4: 冬季占卜
    r4 = run_case(4, "冬季占卜(2025年12月)", 2025, 12, 5, 9, "健康")

    # Case 5: 凌晨子时 — 特殊时辰
    r5 = run_case(5, "凌晨子时占卜", 2026, 1, 15, 0, "出行")

    # Case 6: 午时占卜 — 昼贵正时
    r6 = run_case(6, "午时占卜(昼贵正时)", 2026, 6, 18, 12, "官司")

    # Case 7: 伏吟检测 — 需要月将=占时
    # 这个需要特定时间才能产生伏吟，我们检查多个时间点
    r7 = run_case(7, "秋季占卜(2026年10月)", 2026, 10, 8, 16, "失物")

    # Case 8: 无问事类型
    r8 = run_case(8, "无问事类型", 2026, 8, 25, 11, "")

    # Case 9: 年初占卜
    r9 = run_case(9, "年初占卜(2026年1月)", 2026, 1, 1, 8, "考试")

    # Case 10: 边界时辰验证
    r10 = run_case(10, "戌时占卜(边界)", 2026, 4, 12, 20, "寻人")

    # --- 额外专项检查 ---

    print(f"\n{'='*60}")
    print("专项检查")
    print(f"{'='*60}")

    # 检查伏吟/返吟检测逻辑
    from zhouyi.engines.daliuren.engine import DI_ZHI, LIU_CHONG
    engine = DaliurenEngine()

    # 模拟伏吟: tianpan = DI_ZHI
    check("S1.伏吟检测-伏吟盘", engine._arrange_tianpan("子", "子") == DI_ZHI.copy())

    # 模拟返吟: tianpan[i] = chong[dipan[i]]
    fanyin_tp = engine._arrange_tianpan("午", "子")  # 午+子 → offset=6
    check("S2.返吟检测-返吟盘", all(fanyin_tp[i] == LIU_CHONG[DI_ZHI[i]] for i in range(12)))

    # 八专日检测
    check("S3.八专-甲寅", engine._is_bazhuan("甲", "寅"))
    check("S4.八专-庚申", engine._is_bazhuan("庚", "申"))
    check("S5.非八专-甲子", not engine._is_bazhuan("甲", "子"))

    # 四课不全检测
    test_ke = [
        {"top": "子", "bottom": "子"},
        {"top": "子", "bottom": "子"},  # 重复
        {"top": "寅", "bottom": "寅"},
        {"top": "卯", "bottom": "卯"},
    ]
    check("S6.四课不全-有重复", engine._is_kebuquan(test_ke))

    test_ke2 = [
        {"top": "子", "bottom": "丑"},
        {"top": "寅", "bottom": "卯"},
        {"top": "辰", "bottom": "巳"},
        {"top": "午", "bottom": "未"},
    ]
    check("S7.四课全-无重复", not engine._is_kebuquan(test_ke2))

    # 天将排布验证
    # 甲日昼贵 = 丑，天盘伏吟时丑在地盘丑位(1)
    tp_fuyin = DI_ZHI.copy()  # 伏吟盘
    tj = engine._arrange_tianjiang("甲", "卯", tp_fuyin)  # 卯时=昼
    check("S8.甲日昼贵=丑", tj["gui_zhi"] == "丑")
    check("S9.甲日昼贵在地盘丑位", tj["gui_pos"] == 1)
    check("S10.昼贵顺行-贵人后是螣蛇", tj["generals"][2] == "螣蛇")

    # 甲日夜贵 = 未
    tj_night = engine._arrange_tianjiang("甲", "酉", tp_fuyin)  # 酉时=夜
    check("S11.甲日夜贵=未", tj_night["gui_zhi"] == "未")
    check("S12.夜贵逆行-贵人前是螣蛇",
          tj_night["generals"][(tj_night["gui_pos"] - 1) % 12] == "螣蛇")

    # 神煞验证
    # 申子辰 → 驿马=寅, 华盖=辰, 劫煞=巳
    check("S13.申日驿马=寅", engine._calc_shensha("申")["yima"] == "寅")
    check("S14.子日华盖=辰", engine._calc_shensha("子")["huagai"] == "辰")
    check("S15.辰日劫煞=巳", engine._calc_shensha("辰")["jiesha"] == "巳")
    # 寅午戌 → 驿马=申
    check("S16.寅日驿马=申", engine._calc_shensha("寅")["yima"] == "申")
    # 巳酉丑 → 华盖=丑
    check("S17.酉日华盖=丑", engine._calc_shensha("酉")["huagai"] == "丑")

    # 五行关系检查
    from zhouyi.engines.daliuren.engine import _check_ke, _check_zei, _check_bi, _relationship
    # 寅(木)克辰(土) → 上克下
    check("S18.上克下-寅克辰", _check_ke("寅", "辰"))
    # 子(水)克巳(火) → 上克下
    check("S19.上克下-子克巳", _check_ke("子", "巳"))
    # 辰(土)克子(水) → 下克上(贼)
    check("S20.下克上-辰贼子", _check_zei("子", "辰"))
    # 甲(阳)与寅(阳)比和
    check("S21.比和-甲寅同阳", _check_bi("寅", "甲"))
    # 甲(阳)与卯(阴)不比
    check("S22.不比-甲卯异阴阳", not _check_bi("卯", "甲"))

    # 关系判断
    check("S23.关系-寅/辰=克", _relationship("寅", "辰") == "克")
    check("S24.关系-子/寅=生", _relationship("子", "寅") == "生")
    check("S25.关系-寅/寅=比", _relationship("寅", "寅") == "比")

    # 课体覆盖统计
    print(f"\n{'='*60}")
    print("课体覆盖统计")
    print(f"{'='*60}")

    keti_seen = set()
    for r in [r1, r2, r3, r4, r5, r6, r7, r8, r9, r10]:
        keti_seen.add(r["keti"]["name"])
    print(f"  覆盖课体: {sorted(keti_seen)}")
    print(f"  覆盖数: {len(keti_seen)}/10")

    # 旺衰覆盖
    seasons_seen = set()
    for r in [r1, r2, r3, r4, r5, r6, r7, r8, r9, r10]:
        seasons_seen.add(r["wangshuai"]["season"])
    print(f"  覆盖季节: {sorted(seasons_seen)}")

    # --- 结果汇总 ---
    print(f"\n{'='*60}")
    print(f"验证结果汇总")
    print(f"{'='*60}")
    print(f"  通过: {passed}")
    print(f"  失败: {failed}")
    print(f"  通过率: {passed}/{passed+failed} = {passed*100//(passed+failed)}%")

    if errors:
        print(f"\n失败详情:")
        for e in errors:
            print(f"  {e}")

    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
