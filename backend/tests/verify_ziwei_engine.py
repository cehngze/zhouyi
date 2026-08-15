# -*- coding: utf-8 -*-
"""
S3 紫微斗数引擎 · 端到端验证
"""
import sys, os, json, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.ziwei.engine import (
    ZiweiEngine, calc_ming_gong, calc_shen_gong,
    hour_to_shichen, GONG_NAMES, ZHI_ORDER,
)
from zhouyi.engines.registry import EngineRegistry

registry = EngineRegistry()
engine = registry.get("ziwei")
if engine is None:
    engine = ZiweiEngine()  # fallback（registry 若有导入延迟则 fallback）
assert engine is not None, "紫微引擎未加载"

PASS = 0


def check(cond, msg):
    global PASS
    if cond:
        PASS += 1
        print(f"  ✓ {msg}")
    else:
        print(f"  ✗ {msg}")


def run_case(cid, name, data, question_type=""):
    print(f"\n{'=' * 70}")
    print(f"  用例 {cid}: {name}")
    print(f"{'=' * 70}")
    inp = EngineInput(data=data, question_type=question_type)
    try:
        result = engine.cast(inp)
        d = result.raw_data
        print(f"  农历: {d['lunar_date']}  时辰: {d['shichen_zhi']}时(第{d['shichen_idx']}时)")
        print(f"  命宫: {ZHI_ORDER[d['ming_gong_zhi']]}({d['ming_gong_zhi']})"
              f"  身宫: {ZHI_ORDER[d['shen_gong_zhi']]}({d['shen_gong_zhi']})")
        print(f"  五行局: {d['wuxing_ju_name']}  ({d['wuxing_ju_num']}局起运)")
        print(f"  紫微在: {ZHI_ORDER[d['ziwei_zhi']]}  天府在: {ZHI_ORDER[d['tianfu_zhi']]}")

        # 验证十四主星全部入盘
        all_stars = []
        for zhi_idx, stars in d["zhuxing"].items():
            all_stars.extend(stars)
        check(len(set(all_stars)) == 14, f"十四主星全覆盖 (实际 {len(set(all_stars))}: {sorted(set(all_stars))})")
        # 紫微天府不同宫
        check(d['ziwei_zhi'] != d['tianfu_zhi'], "紫微与天府不同宫")

        # 大限 10 步
        check(len(d['da_xian']) == 10, f"大限共 10 步 (实际 {len(d['da_xian'])})")
        # 大限起运年龄 = 局数
        check(d['da_xian'][0]['start_age'] == d['wuxing_ju_num'],
              f"起运年龄匹配: 首限 {d['da_xian'][0]['start_age']} = 局数 {d['wuxing_ju_num']}")
        # 男女顺逆
        if data.get("gender") == "male":
            check(d['da_xian'][0]['zhi_idx'] == d['ming_gong_zhi'], "男命首限在命宫(顺行)")
        else:
            check(d['da_xian'][0]['zhi_idx'] == d['ming_gong_zhi'], "女命首限在命宫(逆行起)")

        # 分析
        analysis = engine.analyze(result)
        check(bool(analysis.professional), "professional 非空")
        check(bool(analysis.popular), "popular 非空")
        check(bool(analysis.educational), "educational 非空")
        check(len(analysis.details or {}) >= 15, f"details 键数 >=15 (实际 {len(analysis.details or {})})")

        # 各权限 interpret
        for pl in ("free", "paid", "master", "super_admin"):
            report = engine.interpret(analysis, permission_level=pl, question_type=question_type)
            check(len(report.sections) >= 7,
                  f"[{pl}] sections 数 >=7 (实际 {len(report.sections)})")
            check(len(report.content) >= 200,
                  f"[{pl}] content 长度 >=200 (实际 {len(report.content)})")

        print(f"\n  [professional 前 10 行]")
        for l in (analysis.professional or "").split("\n")[:10]:
            print("    " + l)
        print(f"\n  [popular 前 6 行]")
        for l in (analysis.popular or "").split("\n")[:6]:
            print("    " + l)
        print(f"\n  [educational 前 5 行]")
        for l in (analysis.educational or "").split("\n")[:5]:
            print("    " + l)

        rpt_free = engine.interpret(analysis, "free")
        rpt_paid = engine.interpret(analysis, "paid")
        rpt_mast = engine.interpret(analysis, "master")
        print(f"\n  [free] 标题: {rpt_free.title}   sections: {len(rpt_free.sections)}节   "
              f"内容长度: {len(rpt_free.content)}字符")
        print(f"  [paid] 标题: {rpt_paid.title}   sections: {len(rpt_paid.sections)}节   "
              f"内容长度: {len(rpt_paid.content)}字符")
        print(f"  [master] 标题: {rpt_mast.title}   sections: {len(rpt_mast.sections)}节   "
              f"内容长度: {len(rpt_mast.content)}字符")
        print(f"  [details 键数量] {len(analysis.details or {})}")

    except Exception as e:
        print(f"  ✗ 异常: {e}")
        traceback.print_exc()


# 基准：时辰边界测试
print(f"\n{'=' * 70}")
print(f"  时辰边界验证")
print(f"{'=' * 70}")
check(hour_to_shichen(23, 30) == 1, "23:30 = 子时=1")
check(hour_to_shichen(0, 10) == 1, "00:10 = 子时=1")
check(hour_to_shichen(1, 30) == 2, "01:30 = 丑时=2")
check(hour_to_shichen(12, 0) == 7, "12:00 = 午时=7")
check(hour_to_shichen(22, 0) == 12, "22:00 = 亥时=12")

# 用例 C1: 青年男命 2000-08-08 12:00 问事业
run_case("C1", "2000年庚辰 · 青年男命 · 问事业",
         {"year": 2000, "month": 8, "day": 8, "hour": 12, "minute": 0, "gender": "male"},
         question_type="事业")

# 用例 C2: 中年女命 1975-03-15 08:30 问婚姻
run_case("C2", "1975年乙卯 · 中年女命 · 问婚姻",
         {"year": 1975, "month": 3, "day": 15, "hour": 8, "minute": 30, "gender": "female"},
         question_type="婚姻")

# 用例 C3: 子时 23:45 命身同宫概率高
run_case("C3", "1990年庚午 · 子时(23:45) · 男命 · 问财运",
         {"year": 1990, "month": 10, "day": 1, "hour": 23, "minute": 45, "gender": "male"},
         question_type="财运")

# 用例 C4: 2008-08-08 20:00 奥运当日男命
run_case("C4", "2008年戊子 · 奥运日 · 女命 · 问健康",
         {"year": 2008, "month": 8, "day": 8, "hour": 20, "minute": 0, "gender": "female"},
         question_type="健康")

# 用例 C5: 大跨度历史日期 1949-10-01 15:00
run_case("C5", "1949年己丑 · 开国日 · 男命",
         {"year": 1949, "month": 10, "day": 1, "hour": 15, "minute": 0, "gender": "male"})

print(f"\n{'=' * 70}")
print(f"  结果  {PASS}/?? 通过")
print(f"{'=' * 70}")
