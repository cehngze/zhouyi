"""
S11 小六壬引擎 · 端到端验证脚本
覆盖：公历/农历双输入 + 三步数算 + 六宫全覆盖 + 走势九型 + 分类断辞
      + professional/popular/educational 三端 + 4 种权限
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.xiaoliuren.engine import XiaoliurenEngine, LIU_GONG, _count_gong


def banner(t):
    print("\n" + "=" * 70)
    print(f"  {t}")
    print("=" * 70)


def run_case(case_id, kw, comment):
    banner(f"用例 {case_id}: {comment}")
    inp = EngineInput(data=kw, permission_level="free", question_type=kw.get("question_type", ""))
    eng = XiaoliurenEngine()
    r = eng.cast(inp)
    d = r.raw_data
    mg, dg, tg = d["month_gong"], d["day_gong"], d["time_gong"]
    trend = d["trend"]

    if d.get("solar_str"):
        print(f"  → 公历: {d['solar_str']}")
    print(f"  → 农历: {d['lunar_month']}月{d['lunar_day']}日  {d['shichen_str']}")
    print(f"  → 月宫(起因): {mg['name']}({mg['jixiong']})  日宫(过程): {dg['name']}({dg['jixiong']})  时宫(结果): {tg['name']}({tg['jixiong']})")
    print(f"  → 走势: {trend['overall']} ({trend['ji_count']}吉{trend['xiong_count']}凶) — {trend['trend_desc']}")
    print(f"  → 数算路径:")
    print(f"    {d['calc_path']['step1']}")
    print(f"    {d['calc_path']['step2']}")
    print(f"    {d['calc_path']['step3']}")

    if d.get("question_type") and d["question_type"] in tg["classify"]:
        print(f"  → {d['question_type']}断辞: {tg['classify'][d['question_type']]}")

    # 三端输出
    a = eng.analyze(r)
    print("\n  [professional 前 10 行]")
    for ln in a.professional.splitlines()[:10]:
        print("    " + ln)
    print("\n  [popular 前 6 行]")
    for ln in (a.popular or "").splitlines()[:6]:
        print("    " + ln)
    print("\n  [educational 前 6 行]")
    for ln in (a.educational or "").splitlines()[:6]:
        print("    " + ln)

    for perm in ("free", "paid", "master", "super_admin"):
        rep = eng.interpret(a, permission_level=perm)
        print(f"\n  [{perm}] 标题: {rep.title}   sections: {len(rep.sections)}节"
              f"   内容长度: {len(rep.content)}字符")

    print(f"\n  [details 键数量] {len(a.details)}")
    return True


if __name__ == "__main__":
    cases = [
        # 公历输入 + 问事
        ("C1", {"year":2026,"month":3,"day":15,"hour":10,"question_type":"事业"},
         "公历3月15日午时 · 问事业"),
        # 农历输入 + 问事
        ("C2", {"calendar_type":"lunar","lunar_month":2,"lunar_day":18,"shichen":7,"question_type":"婚姻"},
         "农历2月18日午时 · 问婚姻"),
        # 覆盖不同时辰
        ("C3", {"calendar_type":"lunar","lunar_month":6,"lunar_day":6,"shichen":1,"question_type":"财运"},
         "农历6月6日子时 · 问财运"),
        # 覆盖大安/速喜/小吉三吉
        ("C4", {"calendar_type":"lunar","lunar_month":1,"lunar_day":1,"shichen":1},
         "农历正月初一子时 · 无问事(查三吉)"),
        # 覆盖夜子时(23点)
        ("C5", {"year":2026,"month":8,"day":20,"hour":23,"question_type":"出行"},
         "公历8月20日23时(夜子时) · 问出行"),
    ]
    ok = 0
    for cid, kw, cm in cases:
        try:
            run_case(cid, kw, cm)
            ok += 1
        except Exception as e:
            import traceback
            banner(f"[{cid}] 失败")
            traceback.print_exc()
    banner(f"结果  {ok}/{len(cases)} 通过")

    # 附加验证: 六宫全覆盖测试
    banner("附加验证: 六宫全覆盖")
    covered = set()
    for m in range(1, 13):
        for d in range(1, 31):
            for s in range(1, 13):
                mg = _count_gong(1, m)
                dg = _count_gong(mg, d)
                tg = _count_gong(dg, s)
                covered.add(tg)
    print(f"  六宫覆盖: {sorted(covered)} (期望 [1,2,3,4,5,6])")
    print(f"  {'✓ 全覆盖' if covered == {1,2,3,4,5,6} else '✗ 未全覆盖'}")
