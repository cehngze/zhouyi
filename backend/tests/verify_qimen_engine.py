"""
S4 奇门遁甲引擎 · 端到端验证脚本
覆盖：定局(阳遁/阴遁) + 地盘 + 天盘 + 九星 + 八门 + 八神 + 直符直使
      + 吉格凶格 + 用神宫 + 问事方位 + professional/popular/educational 三端
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.qimen.engine import QimenEngine


def banner(t):
    print("\n" + "=" * 70)
    print(f"  {t}")
    print("=" * 70)


def run_case(case_id, kw, comment):
    banner(f"用例 {case_id}: {comment}")
    inp = EngineInput(data=kw, permission_level="free", question_type=kw.get("question_type", ""))
    eng = QimenEngine()
    r = eng.cast(inp)
    d = r.raw_data
    print(f"  → 时间: {d['datetime']}  干支: 日{d['day_gz']} 时{d['hour_gz']}")
    print(f"  → 节气: {d['solar_term']} {d['yuan']}  遁局: {d['dun_type']} {d['ju']}局")
    print(f"  → 旬首: {d['xunshou']}  直符干: {d['zhifu_gan']}")
    print(f"  → 直符: {d['zhifu_star']}星 落{d['zhifu_gong']}宫  直使: {d['zhishi']} 落{d['zhishi_gong']}宫")
    print(f"  → 空亡: {d['kongwang'][0]}、{d['kongwang'][1]}")
    if d.get("direction"):
        print(f"  → 方位: {d['direction']} → {d['direction_gong']}宫")
    if d.get("yongshen_gong"):
        ys = d["gong_data"][d["yongshen_gong"]]
        print(f"  → 用神宫({d['yongshen_gong']}宫): 星={ys['jiuxing']} 门={ys['bamen']} 神={ys['bashen']}")

    # 九宫盘面简览
    print("\n  九宫盘面:")
    gong_order = [4, 9, 2, 3, 5, 7, 8, 1, 6]
    gd = d["gong_data"]
    for gong in gong_order:
        info = gd[gong]
        print(f"    {gong}宫({info['fangwei']}): 星={info['jiuxing']:<4} 门={info['bamen']:<4} "
              f"神={info['bashen']:<4} 天/地={info['tianpan']}/{info['dipan']}")

    # 格局
    patterns = d["patterns"]
    if patterns:
        print(f"\n  格局({len(patterns)}个):")
        for p in patterns:
            print(f"    [{p['type']}] {p['name']} — {p['desc']}")
    else:
        print("\n  格局: 无明显特殊格局")

    # 分析 + 4 种权限解读
    a = eng.analyze(r)
    print("\n  [professional 前 12 行]")
    for ln in a.professional.splitlines()[:12]:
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
        ("C1", {"year":2026,"month":3,"day":15,"hour":10,"direction":"正南","question_type":"事业"},
         "阳遁 春分前后 · 问事业 · 方位正南"),
        ("C2", {"year":2026,"month":8,"day":20,"hour":14,"direction":"正东","question_type":"财运"},
         "阴遁 处暑前后 · 问财运 · 方位正东"),
        ("C3", {"year":2026,"month":12,"day":22,"hour":0,"question_type":"出行"},
         "冬至日 · 子时 · 阳遁初始 · 问出行"),
        ("C4", {"year":2026,"month":6,"day":21,"hour":12,"direction":"东北","question_type":"健康"},
         "夏至日 · 午时 · 阴遁初始 · 问健康 · 方位东北"),
        ("C5", {"year":2026,"month":1,"day":1,"hour":6},
         "元旦 · 小寒 · 无方位无问事"),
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
