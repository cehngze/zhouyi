# -*- coding: utf-8 -*-
"""
S7 面相手相引擎 — 端到端验证脚本
覆盖：面相(三停/五官/十二宫/气色/格局) + 手相(主线/命运线/辅助线/九大丘/手型/指纹/特殊纹)
      + 面相+手相综合分析 + 三端输出 + 权限分层 + 问事方向
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.face_palm.engine import (
    FacePalmEngine,
    SANTING_INFO, WUGUAN_INFO, SHIER_GONG_INFO, QISE_INFO, FACE_GEJU_INFO,
    WUYUE_INFO, SIDU_INFO,
    MAIN_LINES_INFO, FATE_LINE_INFO, AUX_LINES_INFO, JIU_QIU_INFO,
    HAND_TYPE_INFO, FINGERPRINT_INFO, SPECIAL_PATTERNS_INFO,
)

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


def main():
    global passed, failed

    print("=" * 60)
    print("S7 面相手相引擎 — 端到端验证")
    print("=" * 60)

    engine = FacePalmEngine()

    # --- 基础检查 ---
    check("engine_id", engine.id == "face_palm")
    check("engine_name", engine.name == "面相手相")
    check("priority", engine.priority == "P2")

    # --- 常量完整性检查 ---
    check("三停=3", len(SANTING_INFO) == 3)
    check("五官=5", len(WUGUAN_INFO) == 5)
    check("十二宫=12", len(SHIER_GONG_INFO) == 12)
    check("五岳=5", len(WUYUE_INFO) == 5)
    check("四渎=4", len(SIDU_INFO) == 4)
    check("气色>=6", len(QISE_INFO) >= 6)
    check("面相格局>=8", len(FACE_GEJU_INFO) >= 8)
    check("三大主线=3", len(MAIN_LINES_INFO) == 3)
    check("十四辅助线>=10", len(AUX_LINES_INFO) >= 10)
    check("九大丘=9", len(JIU_QIU_INFO) == 9)
    check("手型>=5", len(HAND_TYPE_INFO) >= 5)
    check("指纹>=3", len(FINGERPRINT_INFO) >= 3)
    check("特殊纹>=8", len(SPECIAL_PATTERNS_INFO) >= 8)

    # 五官每个都有types子表
    for organ in ["眉", "眼", "鼻", "口", "耳"]:
        check(f"五官.{organ}.types存在", "types" in WUGUAN_INFO[organ])
        check(f"五官.{organ}.types>=4", len(WUGUAN_INFO[organ]["types"]) >= 4)
        check(f"五官.{organ}.good存在", "good" in WUGUAN_INFO[organ])
        check(f"五官.{organ}.bad存在", "bad" in WUGUAN_INFO[organ])

    # 十二宫每个都有location/aspect/good/bad
    for gong, info in SHIER_GONG_INFO.items():
        check(f"十二宫.{gong}.location", "location" in info)
        check(f"十二宫.{gong}.aspect", "aspect" in info)
        check(f"十二宫.{gong}.good", "good" in info)
        check(f"十二宫.{gong}.bad", "bad" in info)

    # ============================================================
    # Case 1: 面相分析 — 全部特征指定
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 1: 面相分析(全特征指定)")
    print(f"{'='*60}")

    inp1 = EngineInput(data={
        "type": "face",
        "gender": "male",
        "age": 35,
        "question_type": "事业",
        "santing": {"上停": "good", "中停": "good", "下停": "balanced"},
        "wuguan": {"眉": "剑眉", "眼": "龙眼", "鼻": "悬胆鼻", "口": "四字口", "耳": "大耳"},
        "shier_gong": {"命宫": "good", "财帛宫": "good", "官禄宫": "good", "夫妻宫": "good"},
        "qise": "黄色",
        "face_geju": "方字面",
    })
    r1 = engine.cast(inp1).raw_data
    face1 = r1["face"]

    check("C1.type=face", r1["type"] == "face")
    check("C1.face存在", face1 is not None)
    check("C1.palm不存在", r1.get("palm") is None)
    check("C1.三停=3", len(face1["santing"]) == 3)
    check("C1.五官=5", len(face1["wuguan"]) == 5)
    check("C1.十二宫=12", len(face1["shier_gong"]) == 12)
    check("C1.气色=黄色", face1["qise"]["color"] == "黄色")
    check("C1.气色吉凶=吉", face1["qise"]["jixiong"] == "吉")
    check("C1.格局=方字面", face1["geju"]["name"] == "方字面")
    check("C1.格局吉凶=吉", face1["geju"]["jixiong"] == "吉")
    check("C1.眉=剑眉", face1["wuguan"]["眉"]["type"] == "剑眉")
    check("C1.眉吉凶=吉", face1["wuguan"]["眉"]["jixiong"] == "吉")
    check("C1.鼻=悬胆鼻", face1["wuguan"]["鼻"]["type"] == "悬胆鼻")
    check("C1.评分存在", "score" in face1)
    check("C1.评分0-100", 0 <= face1["score"]["score"] <= 100)
    check("C1.评分等级有效", face1["score"]["level"] in ["大吉", "吉", "中吉", "中平", "偏凶"])
    check("C1.评分breakdown=5项", len(face1["score"]["breakdown"]) == 5)
    # 全good应该评分较高
    check("C1.全good评分>=60", face1["score"]["score"] >= 60,
          f"score={face1['score']['score']}")
    check("C1.composite存在", "composite" in r1)
    print(f"  面相评分: {face1['score']['score']}/100 【{face1['score']['level']}】")

    # analyze + interpret
    analysis1 = engine.analyze(engine.cast(inp1))
    check("C1.analyze.professional非空", bool(analysis1.professional))
    check("C1.analyze.popular非空", bool(analysis1.popular))
    check("C1.analyze.educational非空", bool(analysis1.educational))

    for perm in ["free", "paid", "master"]:
        report1 = engine.interpret(analysis1, permission_level=perm, question_type="事业")
        check(f"C1.interpret.{perm}.title非空", bool(report1.title))
        check(f"C1.interpret.{perm}.content非空", bool(report1.content))
        check(f"C1.interpret.{perm}.sections>=4", len(report1.sections) >= 4,
              f"sections={len(report1.sections)}")

    # run 一键流程
    run1 = engine.run(inp1.data, permission_level="master", question_type="事业")
    check("C1.run.engine_id", run1["engine_id"] == "face_palm")
    check("C1.run.result非空", bool(run1.get("result")))
    check("C1.run.report非空", bool(run1.get("report")))

    # ============================================================
    # Case 2: 手相分析 — 全特征指定
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 2: 手相分析(全特征指定)")
    print(f"{'='*60}")

    inp2 = EngineInput(data={
        "type": "palm",
        "gender": "female",
        "age": 28,
        "question_type": "婚姻",
        "main_lines": {"生命线": "good", "智慧线": "good", "感情线": "good"},
        "fate_line": "good",
        "aux_lines": {"婚姻线": "good", "财运线": "good", "太阳线": "good"},
        "jiu_qiu": {"金星丘": "good", "太阳丘": "good", "木星丘": "good"},
        "hand_type": "圆锥手",
        "fingerprint": "斗纹（涡纹）",
        "special_patterns": ["M字纹", "星纹"],
    })
    r2 = engine.cast(inp2).raw_data
    palm2 = r2["palm"]

    check("C2.type=palm", r2["type"] == "palm")
    check("C2.face不存在", r2.get("face") is None)
    check("C2.palm存在", palm2 is not None)
    check("C2.主线=3", len(palm2["main_lines"]) == 3)
    check("C2.生命线=good", palm2["main_lines"]["生命线"]["status"] == "good")
    check("C2.生命线吉", palm2["main_lines"]["生命线"]["jixiong"] == "吉")
    check("C2.命运线=good", palm2["fate_line"]["status"] == "good")
    check("C2.命运线吉", palm2["fate_line"]["jixiong"] == "吉")
    check("C2.辅助线>=2", len(palm2["aux_lines"]) >= 2)
    check("C2.婚姻线存在", "婚姻线" in palm2["aux_lines"])
    check("C2.九大丘>=2", len(palm2["jiu_qiu"]) >= 2)
    check("C2.手型=圆锥手", palm2["hand_type"]["name"] == "圆锥手")
    check("C2.指纹=斗纹", palm2["fingerprint"]["name"] == "斗纹（涡纹）")
    check("C2.特殊纹=2", len(palm2["special_patterns"]) == 2)
    check("C2.M字纹吉", palm2["special_patterns"][0]["jixiong"] == "吉")
    check("C2.评分0-100", 0 <= palm2["score"]["score"] <= 100)
    check("C2.评分breakdown=6项", len(palm2["score"]["breakdown"]) == 6)
    # 全good应该评分较高
    check("C2.全good评分>=60", palm2["score"]["score"] >= 60,
          f"score={palm2['score']['score']}")
    print(f"  手相评分: {palm2['score']['score']}/100 【{palm2['score']['level']}】")

    # analyze + interpret
    analysis2 = engine.analyze(engine.cast(inp2))
    check("C2.analyze.professional非空", bool(analysis2.professional))
    check("C2.analyze.popular非空", bool(analysis2.popular))
    for perm in ["free", "paid", "master"]:
        report2 = engine.interpret(analysis2, permission_level=perm, question_type="婚姻")
        check(f"C2.interpret.{perm}.sections>=3", len(report2.sections) >= 3)

    # ============================================================
    # Case 3: 面相+手相综合分析
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 3: 面相+手相综合分析")
    print(f"{'='*60}")

    inp3 = EngineInput(data={
        "type": "both",
        "gender": "male",
        "age": 42,
        "question_type": "财运",
        # 面相
        "santing": {"上停": "balanced", "中停": "good", "下停": "balanced"},
        "wuguan": {"鼻": "伏犀鼻", "眼": "凤眼"},
        "shier_gong": {"财帛宫": "good", "官禄宫": "good", "命宫": "good"},
        "qise": "润明",
        "face_geju": "同字面",
        # 手相
        "main_lines": {"生命线": "good", "智慧线": "good", "感情线": "balanced"},
        "fate_line": "good",
        "aux_lines": {"财运线": "good", "太阳线": "good"},
        "jiu_qiu": {"太阳丘": "good", "木星丘": "good"},
        "hand_type": "哲学手",
        "fingerprint": "双斗纹",
        "special_patterns": ["金花纹"],
    })
    r3 = engine.cast(inp3).raw_data

    check("C3.type=both", r3["type"] == "both")
    check("C3.face存在", r3.get("face") is not None)
    check("C3.palm存在", r3.get("palm") is not None)
    check("C3.composite存在", "composite" in r3)
    comp3 = r3["composite"]
    check("C3.composite.score0-100", 0 <= comp3["score"] <= 100)
    check("C3.composite.face_score存在", "face_score" in comp3)
    check("C3.composite.palm_score存在", "palm_score" in comp3)
    # 综合分=面相50%+手相50%
    expected = int(comp3["face_score"] * 0.5 + comp3["palm_score"] * 0.5)
    check("C3.composite=avg", comp3["score"] == expected,
          f"score={comp3['score']}, expected={expected}")
    print(f"  面相: {comp3['face_score']}/100  手相: {comp3['palm_score']}/100  综合: {comp3['score']}/100 【{comp3['level']}】")

    # 三端输出
    analysis3 = engine.analyze(engine.cast(inp3))
    check("C3.analyze.professional含面相", "面相分析" in analysis3.professional)
    check("C3.analyze.professional含手相", "手相分析" in analysis3.professional)
    check("C3.analyze.popular含财运分析", "财运分析" in analysis3.popular)
    check("C3.analyze.educational非空", bool(analysis3.educational))

    report3 = engine.interpret(analysis3, permission_level="master", question_type="财运")
    check("C3.sections>=8", len(report3.sections) >= 8, f"sections={len(report3.sections)}")
    # 检查sections包含面相和手相
    titles = [s["title"] for s in report3.sections]
    check("C3.含面相三停", any("三停" in t for t in titles))
    check("C3.含面相五官", any("五官" in t for t in titles))
    check("C3.含手相主线", any("主线" in t for t in titles))
    check("C3.含问事分析", any("财运" in t for t in titles))
    check("C3.含教学解析", any("教学" in t for t in titles))

    # ============================================================
    # Case 4: 面相分析 — 凶相特征
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 4: 面相分析(凶相特征)")
    print(f"{'='*60}")

    inp4 = EngineInput(data={
        "type": "face",
        "question_type": "健康",
        "santing": {"上停": "bad", "中停": "bad", "下停": "bad"},
        "wuguan": {"眉": "散眉", "眼": "三白眼", "鼻": "鹰钩鼻", "口": "覆船口", "耳": "小耳"},
        "shier_gong": {"命宫": "bad", "财帛宫": "bad", "疾厄宫": "bad", "夫妻宫": "bad"},
        "qise": "黑色",
        "face_geju": "风字面",
    })
    r4 = engine.cast(inp4).raw_data
    face4 = r4["face"]

    check("C4.气色=黑色", face4["qise"]["color"] == "黑色")
    check("C4.气色凶", face4["qise"]["jixiong"] == "凶")
    check("C4.眉凶", face4["wuguan"]["眉"]["jixiong"] == "凶")
    check("C4.眼凶", face4["wuguan"]["眼"]["jixiong"] == "凶")
    check("C4.鼻凶", face4["wuguan"]["鼻"]["jixiong"] == "凶")
    check("C4.口凶", face4["wuguan"]["口"]["jixiong"] == "凶")
    check("C4.耳凶", face4["wuguan"]["耳"]["jixiong"] == "凶")
    # 全bad应该评分较低
    check("C4.全bad评分<50", face4["score"]["score"] < 50,
          f"score={face4['score']['score']}")
    print(f"  面相评分: {face4['score']['score']}/100 【{face4['score']['level']}】")

    # ============================================================
    # Case 5: 手相分析 — 主线断裂
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 5: 手相分析(主线断裂)")
    print(f"{'='*60}")

    inp5 = EngineInput(data={
        "type": "palm",
        "question_type": "健康",
        "main_lines": {"生命线": "good", "感情线": "bad"},
        "fate_line": "bad",
        "aux_lines": {"健康线": "bad"},
        "special_patterns": ["岛纹", "链纹"],
    })
    r5 = engine.cast(inp5).raw_data
    palm5 = r5["palm"]

    # 测试断裂
    inp5b = EngineInput(data={
        "type": "palm",
        "main_lines": {"生命线": "good", "生命线_break": True,
                       "智慧线": "good", "感情线": "good"},
    })
    r5b = engine.cast(inp5b).raw_data
    palm5b = r5b["palm"]
    check("C5.生命线断裂标记", palm5b["main_lines"]["生命线"]["has_break"] == True)
    check("C5.断裂扣分", palm5b["main_lines"]["生命线"]["score"] < 12,
          f"score={palm5b['main_lines']['生命线']['score']}")
    check("C5.断裂含break_meaning", "断裂" in palm5b["main_lines"]["生命线"]["desc"])

    # 凶纹检查
    check("C5.岛纹凶", palm5["special_patterns"][0]["jixiong"] == "凶")
    check("C5.链纹凶", palm5["special_patterns"][1]["jixiong"] == "凶")
    check("C5.感情线凶", palm5["main_lines"]["感情线"]["jixiong"] == "凶")
    check("C5.健康线凶", palm5["aux_lines"]["健康线"]["jixiong"] == "凶")
    print(f"  手相评分: {palm5['score']['score']}/100 【{palm5['score']['level']}】")

    # ============================================================
    # Case 6: 最小输入(仅type)
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 6: 最小输入(仅type)")
    print(f"{'='*60}")

    inp6 = EngineInput(data={"type": "face"})
    r6 = engine.cast(inp6).raw_data
    check("C6.face存在", r6.get("face") is not None)
    check("C6.三停=3(默认balanced)", len(r6["face"]["santing"]) == 3)
    check("C6.五官=5(默认未指定)", len(r6["face"]["wuguan"]) == 5)
    check("C6.十二宫=12(默认未指定)", len(r6["face"]["shier_gong"]) == 12)
    check("C6.气色=未指定", r6["face"]["qise"]["color"] == "未指定")
    check("C6.评分0-100", 0 <= r6["composite"]["score"] <= 100)
    print(f"  默认评分: {r6['composite']['score']}/100 【{r6['composite']['level']}】")

    # ============================================================
    # Case 7: 无问事类型
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 7: 无问事类型")
    print(f"{'='*60}")

    inp7 = EngineInput(data={
        "type": "both",
        "santing": {"中停": "good"},
        "wuguan": {"鼻": "悬胆鼻"},
        "main_lines": {"生命线": "good", "智慧线": "good", "感情线": "good"},
    })
    r7 = engine.cast(inp7).raw_data
    analysis7 = engine.analyze(engine.cast(inp7))
    check("C7.popular无问事分析", "分析" not in analysis7.popular or "总体判断" in analysis7.popular)
    report7 = engine.interpret(analysis7, permission_level="master")
    titles7 = [s["title"] for s in report7.sections]
    check("C7.无问事section", not any("问事" in t for t in titles7))

    # ============================================================
    # Case 8: render_chart
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 8: render_chart")
    print(f"{'='*60}")

    chart = engine.render_chart(engine.cast(inp3))
    check("C8.type", chart["type"] == "face_palm_chart")
    check("C8.analysis_type=both", chart["analysis_type"] == "both")
    check("C8.face存在", chart.get("face") is not None)
    check("C8.palm存在", chart.get("palm") is not None)
    check("C8.composite存在", chart.get("composite") is not None)

    # ============================================================
    # 专项检查
    # ============================================================
    print(f"\n{'='*60}")
    print("专项检查")
    print(f"{'='*60}")

    # 五官类型覆盖检查
    for organ, info in WUGUAN_INFO.items():
        for type_name, (jx, desc) in info["types"].items():
            check(f"五官.{organ}.{type_name}.desc非空", bool(desc))
            check(f"五官.{organ}.{type_name}.jixiong有效", jx in ("吉", "半吉", "凶"))

    # 气色吉凶
    for color, (jx, desc) in QISE_INFO.items():
        check(f"气色.{color}.jixiong有效", jx in ("吉", "半吉", "凶"))
        check(f"气色.{color}.desc非空", bool(desc))

    # 面相格局
    for name, (jx, desc) in FACE_GEJU_INFO.items():
        check(f"格局.{name}.jixiong有效", jx in ("吉", "半吉", "凶"))
        check(f"格局.{name}.desc非空", bool(desc))

    # 手相主线
    for name, info in MAIN_LINES_INFO.items():
        check(f"主线.{name}.good存在", "good" in info)
        check(f"主线.{name}.bad存在", "bad" in info)
        check(f"主线.{name}.break_meaning存在", "break_meaning" in info)

    # 辅助线
    for name, info in AUX_LINES_INFO.items():
        check(f"辅助线.{name}.good存在", "good" in info)
        check(f"辅助线.{name}.bad存在", "bad" in info)
        check(f"辅助线.{name}.aspect存在", "aspect" in info)

    # 九大丘
    for name, info in JIU_QIU_INFO.items():
        check(f"九大丘.{name}.location存在", "location" in info)
        check(f"九大丘.{name}.good存在", "good" in info)
        check(f"九大丘.{name}.bad存在", "bad" in info)

    # 特殊纹
    for name, (jx, desc) in SPECIAL_PATTERNS_INFO.items():
        check(f"特殊纹.{name}.jixiong有效", jx in ("吉", "半吉", "凶"))
        check(f"特殊纹.{name}.desc非空", bool(desc))

    # 手型
    for name, (jx, desc) in HAND_TYPE_INFO.items():
        check(f"手型.{name}.jixiong有效", jx in ("吉", "半吉", "凶"))
        check(f"手型.{name}.desc非空", bool(desc))

    # 指纹
    for name, (jx, desc) in FINGERPRINT_INFO.items():
        check(f"指纹.{name}.jixiong有效", jx in ("吉", "半吉", "凶"))
        check(f"指纹.{name}.desc非空", bool(desc))

    # --- 结果汇总 ---
    print(f"\n{'='*60}")
    print(f"验证结果汇总")
    print(f"{'='*60}")
    print(f"  通过: {passed}")
    print(f"  失败: {failed}")
    total = passed + failed
    if total > 0:
        print(f"  通过率: {passed}/{total} = {passed*100//total}%")

    if errors:
        print(f"\n失败详情:")
        for e in errors:
            print(f"  {e}")

    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
