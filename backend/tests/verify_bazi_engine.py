"""
S3 四柱八字引擎 · 端到端验证脚本
覆盖：四柱排盘 + 藏干 + 十神 + 旺衰 + 格局 + 起运精算 + 大运8步 + 合冲 + 空亡
      + professional/popular/educational 三端 + 4 种 permission
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.bazi.engine import BaziEngine


def banner(t):
    print("\n" + "=" * 70)
    print(f"  {t}")
    print("=" * 70)


def run_case(case_id, kw, comment):
    banner(f"用例 {case_id}: {comment}")
    inp = EngineInput(data=kw, permission_level="free", question_type=kw.get("question_type", ""))
    eng = BaziEngine()
    r = eng.cast(inp)
    print(f"  → 四柱: {r.raw_data['pillars']}")
    print(f"  → 生肖: {r.raw_data['animal']}   日主: {r.raw_data['day_gan']}{r.raw_data['day_zhi']}")
    print(f"  → 空亡: {r.raw_data['kong_wang']}")
    print(f"  → 起运: {r.raw_data['dayun']['start_age']} 岁  顺排?={r.raw_data['dayun']['forward']}"
          f"  节气差 {r.raw_data['dayun']['delta_days']} 日")
    print(f"  → 第一步大运: {r.raw_data['dayun']['dayun'][0]}")
    print(f"  → 旺衰: 令{r.raw_data['wangshuai']['ling']} 地{r.raw_data['wangshuai']['di']} "
          f"势{r.raw_data['wangshuai']['shi']} = {r.raw_data['wangshuai']['total']} "
          f"→ {r.raw_data['wangshuai']['level']}")
    print(f"  → 格局: {r.raw_data['pattern']['pattern_name']}（{r.raw_data['pattern']['pattern_type']}）")
    print(f"  → 喜用: {r.raw_data['wangshuai'].get('yong_shen')}   忌仇: {r.raw_data['wangshuai'].get('ji_shen')}")
    hc = r.raw_data['he_chong']
    print(f"  → 合冲: 天合{len(hc['gan_he'])} 支合{len(hc['zhi_liu_he'])} "
          f"三合{len(hc['zhi_san_he'])} 三会{len(hc['zhi_hui_ju'])} "
          f"六冲{len(hc['zhi_liu_chong'])} 相害{len(hc['zhi_hai'])}")

    # 分析 + 4 种权限解读
    a = eng.analyze(r)
    print("\n  [professional 前 12 行]")
    for ln in a.professional.splitlines()[:12]:
        print("    " + ln)
    print("\n  [popular 前 8 行]")
    for ln in (a.popular or "").splitlines()[:8]:
        print("    " + ln)
    print("\n  [educational 前 8 行]")
    for ln in (a.educational or "").splitlines()[:8]:
        print("    " + ln)

    for perm in ("free", "paid", "master", "super_admin"):
        rep = eng.interpret(a, permission_level=perm)
        print(f"\n  [{perm}] 标题: {rep.title}   sections: {len(rep.sections)}节"
              f"   内容长度: {len(rep.content)}字符")

    print(f"\n  [details 键数量] {len(a.details)}")
    return True


if __name__ == "__main__":
    cases = [
        ("C1", {"year":1990,"month":1,"day":15,"hour":8,"minute":30,"gender":"male","question_type":"事业"},
         "阳年男 小寒刚过 · 问事业"),
        ("C2", {"year":2000,"month":10,"day":1,"hour":14,"minute":15,"gender":"female","question_type":"婚恋"},
         "龙年秋分后 · 女命问婚恋"),
        ("C3", {"year":1984,"month":6,"day":18,"hour":23,"minute":45,"gender":"male","question_type":"财运"},
         "鼠年夏至附近 · 夜子时 · 问财运"),
        ("C4", {"year":2012,"month":4,"day":4,"hour":4,"minute":4,"gender":"female","question_type":"学业"},
         "龙年清明后 · 儿童命 · 问学业"),
        ("C5", {"year":1949,"month":10,"day":1,"hour":15,"minute":0,"gender":"male"},
         "1949-10-01 开国日 · 男命 · 无问事"),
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
