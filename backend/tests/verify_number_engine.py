# -*- coding: utf-8 -*-
"""
S5 数字能量引擎 · 端到端验证
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.number.engine import (
    NumberEngine, calc_life_numbers, calc_magnetic_fields,
    calc_name_strokes, calc_shuli, SHULI81, NUM_WUXING, LIFE_MEANING,
)

engine = NumberEngine()
PASS = 0

def check(cond, msg):
    global PASS
    if cond:
        PASS += 1
        print(f"  ✓ {msg}")
    else:
        print(f"  ✗ {msg}")

# 基础自检
print(f"\n{'='*70}\n  基础算法自检\n{'='*70}")
check(len(SHULI81) == 81, f"81数理完整 (1-81 = {len(SHULI81)} 个)")
check(NUM_WUXING[1] == ("水", "坎"), "1=坎水 ✓")
check(NUM_WUXING[9] == ("火", "离"), "9=离火 ✓")
check(NUM_WUXING[6] == ("金", "乾"), "6=乾金 ✓")

# 生命灵数自测
ln = calc_life_numbers(1949, 10, 1)
# 1+9+4+9 + 1+0 + 0+1 = 23+1+1 = 25 → 2+5 = 7
check(ln["life_path"] == 7, f"1949-10-1 主命数 = 7 (实际 {ln['life_path']})")
check(LIFE_MEANING[ln["life_path"]][0] == "分析·神秘", f"主命数7 含义 =『分析·神秘』")
check(ln["birthday"] == 1, f"生日数 = 1 (实际 {ln['birthday']})")

# 数字磁场自测 (13 是天医财富星)
fields = calc_magnetic_fields([1, 3, 4, 9, 2, 6])
check(fields[0]["type"] == "天医" and fields[0]["is_auspicious"], f"13 组合 = 天医(吉)")
# 26 = 延年
check(any(f["pair"] == "26" and f["type"] == "延年" for f in fields), "26 组合 = 延年")

# 81数理 24 = 掘藏得金·大吉
sl = calc_shuli([6, 8, 2, 4])  # last2=24
check(sl["last2_shuli"]["num"] == 24 and "吉" in sl["last2_shuli"]["jixiong"],
      f"末2位24 = 大吉 (数理{sl['last2_shuli']['num']}·{sl['last2_shuli']['jixiong']})")

# 姓名五格（王伟 = 王4 伟6）
ns = calc_name_strokes("王伟")
check(ns["surname"] == "王" and ns["given"] == "伟", "姓名解析『王伟』")
check(ns["tian_ge"]["num"] == 4 + 1, f"天格 = 王(4)+1 = 5 (实际 {ns['tian_ge']['num']})")
check(ns["ren_ge"]["num"] == 4 + 6, f"人格 = 4+6 = 10 (实际 {ns['ren_ge']['num']})")
check(ns["di_ge"]["num"] == 6 + 1, f"地格 = 名(6)+1 = 7 (实际 {ns['di_ge']['num']})")


def run_case(cid, name, data, expect=None):
    print(f"\n{'='*70}\n  用例 {cid}: {name}\n{'='*70}")
    inp = EngineInput(data=data, question_type=data.get("question_type", ""))
    result = engine.cast(inp)
    d = result.raw_data
    analysis = engine.analyze(result)

    # 基本断言
    check(bool(analysis.professional), "professional 非空")
    if data.get("number_string") or data.get("year") or data.get("name"):
        check(len(analysis.details or {}) >= 10, f"details 键数 >=10 (实际 {len(analysis.details or {})})")
    # 三端内容
    check(bool(analysis.popular), "popular 非空")
    check(bool(analysis.educational), "educational 非空")

    # 各权限
    for pl in ("free", "paid", "master", "super_admin"):
        report = engine.interpret(analysis, permission_level=pl)
        check(len(report.sections) >= 4, f"[{pl}] sections >=4 (实际 {len(report.sections)})")
        check(len(report.content) >= 200, f"[{pl}] content >=200 (实际 {len(report.content)})")

    if expect:
        for key, expected in expect.items():
            check(d.get(key) == expected, f"{key} = {expected} (实际 {d.get(key)})")

    # 打印抽样
    print(f"\n  [professional 前 8 行]")
    for l in (analysis.professional or "").split("\n")[:8]:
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
    score = (analysis.details or {}).get("score", {})
    print(f"\n  [free] 标题: {rpt_free.title}   sections: {len(rpt_free.sections)}节  "
          f"内容长度: {len(rpt_free.content)}字符  评分 {score.get('score','-')}/100({score.get('level','')})")
    print(f"  [paid] 标题: {rpt_paid.title}   sections: {len(rpt_paid.sections)}节  "
          f"内容长度: {len(rpt_paid.content)}字符")
    print(f"  [master] 标题: {rpt_mast.title}   sections: {len(rpt_mast.sections)}节  "
          f"内容长度: {len(rpt_mast.content)}字符")


# C1: 手机号分析 13812345678
run_case("C1", "手机号 13812345678 · 问财运",
         {"number_string": "13812345678", "number_type": "phone", "question_type": "财运"})

# C2: 手机号 + 生命灵数 2000-08-08
run_case("C2", "手机号 13912345678 + 2000-08-08 男命 · 问事业",
         {"number_string": "13912345678", "number_type": "phone",
          "year": 2000, "month": 8, "day": 8, "question_type": "事业"})

# C3: 卓越数 生命灵数 1994-04-04 卓越数 11 / 22 / 33
run_case("C3", "生命灵数+姓名『李小明』 1994-04-04",
         {"year": 1994, "month": 4, "day": 4, "name": "李小明",
          "number_string": "", "question_type": "感情"})

# C4: 身份证号 带 0 测试
run_case("C4", "身份证尾号 110101199008130078 · 带 0 分析",
         {"number_string": "110101199008130078", "number_type": "id_card"})

# C5: 车牌号 京A 88888 (数字部分 88888)
run_case("C5", "车牌数字 88888",
         {"number_string": "88888", "number_type": "license_plate"})

# C6: 门牌号 1-4-602 (数字 14602)
run_case("C6", "门牌号 14602 + 姓名 王伟",
         {"number_string": "14602", "number_type": "house_number",
          "name": "王伟"})

print(f"\n{'='*70}\n  结果 {PASS}/?? 通过\n{'='*70}")
