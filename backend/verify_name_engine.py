# -*- coding: utf-8 -*-
"""
S6 姓名解析引擎 · 端到端验证脚本
覆盖：
  1) 基础：王伟 (单姓+单名) 基础康熙笔画+五格
  2) 张子涵 (双字名，最常见)
  3) 欧阳娜娜 (复姓，娱乐圈)
  4) 李梓萱 (2020年属鼠，生肖宜忌命中)
  5) 起改名场景：问事类型 + 缺五行提示 + 权限分层

运行方式：
  cd E:\project\zhouyi\zy\zy_project\backend
  python verify_name_engine.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.registry import engine_registry

engine_registry.register_all()
engine = engine_registry.get("name")
assert engine is not None, "姓名解析引擎未注册！"
print("=" * 80)
print(f"[OK] 引擎加载成功: id={engine.id}, name={engine.name}, priority={engine.priority}")
print("=" * 80)

passed = 0
total = 0

def check(name, cond, detail=""):
    global passed, total
    total += 1
    if cond:
        passed += 1
        print(f"  ✓ PASS {total:>2}. {name}  {detail}")
    else:
        print(f"  ✗ FAIL {total:>2}. {name}  {detail}")


# ============================================================
# Case 1: 王伟 — 单姓+单名，最基础2字
# ============================================================
print("\n" + "=" * 80)
print("【Case 1】王伟 — 单姓单字名 (康熙笔画：王4 + 伟11)")
print("=" * 80)
result = engine.cast(EngineInput(data={"name": "王伟"}))
r = result.raw_data
print(f"  chars={r['chars']}  surname='{r['surname']}'  given='{r['given']}'")
print(f"  strokes={r['strokes']}  is_compound={r['is_compound']}")
print(f"  五格={r['wuge']}")
print(f"  三才五行={r['sancai_wx']}")
print(f"  三才判定={r['sancai_judge'][0]}")
print(f"  音律平仄 pattern={r['yinlv']['pattern']}  score={r['yinlv']['score']}")

# 王伟：王(4) + 伟(11) → 天格=4+1=5，人格=4+11=15，地格=11+1=12，外格=2，总格=15
check("天格=5(福寿)", r['wuge']['tian'] == 5, f"got {r['wuge']['tian']}")
check("人格=15(福寿大吉)", r['wuge']['ren'] == 15, f"got {r['wuge']['ren']}")
check("地格=12(薄弱)", r['wuge']['di'] == 12, f"got {r['wuge']['di']}")
check("外格=2(固定)", r['wuge']['wai'] == 2, f"got {r['wuge']['wai']}")
check("总格=15", r['wuge']['zong'] == 15, f"got {r['wuge']['zong']}")

# 三才：天5→土，人15→土，地12→木  天人相比，人克地
check("三才天格=土", r['sancai_wx']['tian'] == "土", f"got {r['sancai_wx']['tian']}")
check("三才人格=土", r['sancai_wx']['ren'] == "土", f"got {r['sancai_wx']['ren']}")
check("三才地格=木", r['sancai_wx']['di'] == "木", f"got {r['sancai_wx']['di']}")

# 五格81数理：天5大吉，人15大吉，地12凶，外2凶，总15大吉
ws = r['wuge_shuli']
check("天格数理5=大吉", ws['tian'][1] == "大吉", f"#{ws['tian'][0]}={ws['tian'][1]}")
check("人格数理15=大吉", ws['ren'][1] == "大吉", f"#{ws['ren'][0]}={ws['ren'][1]}")
check("地格数理12=凶", ws['di'][1] == "凶", f"#{ws['di'][0]}={ws['di'][1]}")
check("总格数理15=大吉", ws['zong'][1] == "大吉", f"#{ws['zong'][0]}={ws['zong'][1]}")

# 逐字字义：王、伟
check("字义字数=2", len(r['ziyi']) == 2, f"got {len(r['ziyi'])}")
check("伟字义五行属土？", r['ziyi'][1]['wuxing'] in ("土", "木"), f"got {r['ziyi'][1]['wuxing']}")

# analyze 三层输出
analysis = engine.analyze(result)
check("professional 非空", bool(analysis.professional))
check("popular 非空", bool(analysis.popular))
check("educational 非空", bool(analysis.educational))
check("details 包含综合评分", analysis.details.get("score") is not None)
score = analysis.details["score"]
print(f"  综合评分: {score['score']}/100 [{score['level']}] 细分={score['breakdown']}")
check("综合评分在 0-100 之间", 0 <= score['score'] <= 100, f"got {score['score']}")
check("score.level 非空", bool(score.get("level")))
check("score.breakdown 五维", len(score.get("breakdown", {})) == 5)

# interpret 权限分层
for perm in ["free", "paid", "master"]:
    report = engine.interpret(analysis, permission_level=perm)
    print(f"  [{perm}] Report: title={report.title}, sections={len(report.sections)}, "
          f"permission_level={report.permission_level}")
    check(f"{perm} report title 含姓名", "王伟" in report.title)
    check(f"{perm} report 有 sections", len(report.sections) >= 3)
    # 免费看 sections 中 permission_level=free 部分
    free_sections = [s for s in report.sections if s.get("permission_level", "free") == "free"]
    paid_sections = [s for s in report.sections if s.get("permission_level") == "paid"]
    master_sections = [s for s in report.sections if s.get("permission_level") == "master"]
    check(f"{perm} 至少3个免费sections", len(free_sections) >= 3)
    if perm in ("paid", "master", "admin", "super_admin"):
        check(f"{perm} 有付费sections(字义/五行/生肖/音律)", len(paid_sections) >= 3)
    if perm in ("master", "admin", "super_admin"):
        check(f"{perm} 有大师sections(教学)", len(master_sections) >= 1)


# ============================================================
# Case 2: 张子涵 — 单姓双字名 (最常见格式)
# 张=11 子=3 涵=12  → 天=12 人=14 地=15 外=13 总=26
# ============================================================
print("\n" + "=" * 80)
print("【Case 2】张子涵 — 单姓双字名 (康熙笔画：张11+子3+涵12)")
print("=" * 80)
result2 = engine.cast(EngineInput(data={"name": "张子涵", "gender": "female", "birth_year": 2018}))
r2 = result2.raw_data
print(f"  五格={r2['wuge']}")
print(f"  三才五行={r2['sancai_wx']} → {r2['sancai_judge'][0]}")
print(f"  生肖={r2.get('shengxiao', {}).get('shengxiao')} "
      f"hit_xi={len(r2.get('shengxiao', {}).get('hit_xi', []))} "
      f"hit_ji={len(r2.get('shengxiao', {}).get('hit_ji', []))}")

# 天格=11+1=12，人格=11+3=14，地格=3+12=15，外格=26-14+1=13，总格=11+3+12=26
check("张子涵天格=12", r2['wuge']['tian'] == 12, f"got {r2['wuge']['tian']}")
check("张子涵人格=14", r2['wuge']['ren'] == 14, f"got {r2['wuge']['ren']}")
check("张子涵地格=15", r2['wuge']['di'] == 15, f"got {r2['wuge']['di']}")
check("张子涵外格=13", r2['wuge']['wai'] == 13, f"got {r2['wuge']['wai']}")
check("张子涵总格=26", r2['wuge']['zong'] == 26, f"got {r2['wuge']['zong']}")

# 三才：12→2木，14→4火，15→5土 → 木生火+25, 火生土+10, 木克土-10 → 25 = 半吉
check("三才天=木(12→2)", r2['sancai_wx']['tian'] == "木", f"got {r2['sancai_wx']['tian']}")
check("三才人=火(14→4)", r2['sancai_wx']['ren'] == "火", f"got {r2['sancai_wx']['ren']}")
check("三才地=土(15→5)", r2['sancai_wx']['di'] == "土", f"got {r2['sancai_wx']['di']}")
# 木生火+25 火生土+10 木克土-10 = 25 → 半吉区间（得分0-29=半吉）。符合预期。
s_lv2 = r2['sancai_judge'][0]
check("张子涵三才至少半吉顺生(天克地扣10分)", s_lv2 in ("半吉", "吉", "大吉"), f"got {s_lv2}")

# 2018年：(2018-4)%12 = 2014%12 = 2014/12=167*12=2004, 2014-2004=10 → 第10位=戌? 
# (year-4)%12 → 2014%12: 12*167=2004, 2014-2004=10 → DIZHI_CYCLE[10]="戌" 狗年
# 2018 实际是狗年(戊戌) 正确！
sx2 = r2.get("shengxiao")
check("2018=属狗", sx2 and sx2["zhi"] == "戌", f"zhi={sx2['zhi'] if sx2 else None}")
check("2018=生肖狗", sx2 and sx2["shengxiao"] == "狗", f"got {sx2['shengxiao'] if sx2 else None}")

# 五行分布
wd2 = r2['wuxing_dist']
check("强五行不为空", len(wd2.get("strong_wuxing", [])) > 0)

# 三层输出
a2 = engine.analyze(result2)
s2 = a2.details.get("score", {})
print(f"  综合评分: {s2.get('score')}/100 [{s2.get('level')}]")
check("三层professional含五行分布", "姓名五行分布" in a2.professional)
check("三层popular含五行补缺建议", "五行提示" in a2.popular)
check("三层educational含五格公式", "五格计算公式" in a2.educational)


# ============================================================
# Case 3: 欧阳娜娜 — 复姓 (欧阳 32画 复姓)
# 欧=15 阳=17 → 欧阳=32；娜=10 娜=10
# 天格=15+17=32；人格=17+10=27；地格=10+10=20；外格=52-27+1=26；总格=15+17+10+10=52
# ============================================================
print("\n" + "=" * 80)
print("【Case 3】欧阳娜娜 — 复姓双字名")
print("=" * 80)
result3 = engine.cast(EngineInput(data={"name": "欧阳娜娜", "gender": "female", "birth_year": 2000}))
r3 = result3.raw_data
print(f"  is_compound={r3['is_compound']}  surname_len={r3['surname_len']}")
print(f"  strokes={r3['strokes']}  surname_strokes={r3['surname_strokes']}")
print(f"  五格={r3['wuge']}")

check("复姓识别=True", r3["is_compound"] == True)
check("姓氏=欧阳", r3["surname"] == "欧阳")
check("名=娜娜", r3["given"] == "娜娜")
check("复姓天格=两姓和=欧15+阳17=32", r3['wuge']['tian'] == 32, f"got {r3['wuge']['tian']}")
check("人格=阳17+娜10=27", r3['wuge']['ren'] == 27, f"got {r3['wuge']['ren']}")
check("地格=娜10+娜10=20", r3['wuge']['di'] == 20, f"got {r3['wuge']['di']}")
check("总格=52", r3['wuge']['zong'] == 52, f"got {r3['wuge']['zong']}")
# 外格 = 52 - 27 + 1 = 26
check("外格=26", r3['wuge']['wai'] == 26, f"got {r3['wuge']['wai']}")

# 2000年：(2000-4)%12=1996%12 → 1996/12=166*12=1992，余4 → DIZHI[4]="辰" 龙年
# 2000 庚辰龙年 正确！
sx3 = r3.get("shengxiao")
check("2000=属龙", sx3 and sx3["zhi"] == "辰")
check("属龙生肖=龙", sx3 and sx3["shengxiao"] == "龙")

a3 = engine.analyze(result3)
check("欧阳娜娜professional含复姓", "欧阳" in a3.professional)


# ============================================================
# Case 4: 李梓萱 — 属鼠(2020年) 生肖宜忌 重点验证
# 李=7 梓=11 萱=15 → 天=8 人=18 地=26 外=26-18+1=9 总=33
# 2020 = 庚子鼠年 → (2020-4)%12=2016%12=0 → DIZHI[0]="子" 鼠 正确！
# 鼠喜用：宀、米、豆、鱼、艹、金、玉、亻、木、月、田
# 梓 → 木字旁 → 喜；萱 → 艹字头 → 喜；命中至少2喜！
# ============================================================
print("\n" + "=" * 80)
print("【Case 4】李梓萱(2020属鼠) — 生肖宜忌重点验证：梓=木，萱=艹 → 鼠喜用木艹")
print("=" * 80)
result4 = engine.cast(EngineInput(data={"name": "李梓萱", "gender": "female",
                                        "birth_year": 2020, "question_type": "起改名"}))
r4 = result4.raw_data
sx4 = r4.get("shengxiao", {})
print(f"  生肖: zhi={sx4.get('zhi')} name={sx4.get('shengxiao')}")
print(f"  喜用部首: {sx4.get('prefer', {}).get('喜')}")
print(f"  命中喜: {sx4.get('hit_xi')}")
print(f"  命中忌: {sx4.get('hit_ji')}")
print(f"  生肖合名度: {sx4.get('score')}分 [{sx4.get('level')}]")

check("2020=属鼠(子)", sx4.get("zhi") == "子", f"got zhi={sx4.get('zhi')}")
check("生肖=鼠", sx4.get("shengxiao") == "鼠", f"got {sx4.get('shengxiao')}")
# 李：梓=木(鼠喜木)；萱=艹(鼠喜艹)，至少喜用命中 >= 1 (梓字肯定有木)
hit_xi_chars = [x["char"] for x in sx4.get("hit_xi", [])]
print(f"  命中喜用字 = {hit_xi_chars}")
check("命中喜用字 >= 1", len(sx4.get("hit_xi", [])) >= 1)
check("鼠生肖合名度 >= 50(至少不低)", sx4.get("score", 0) >= 50, f"got {sx4.get('score')}")

# 问事类型 = 起改名 → popular 含起改名针对性提示
a4 = engine.analyze(result4)
print(f"  popular 针对性提示: {'起改名' in a4.popular}")
check("起改名针对性提示存在", "起改名" in a4.popular or "起改" in a4.popular)
s4 = a4.details.get("score", {})
print(f"  综合评分: {s4.get('score')}/100 [{s4.get('level')}]")

# interpret sections 起改名付费section可见
report4 = engine.interpret(a4, permission_level="paid")
paid_titles = [s["title"] for s in report4.sections]
print(f"  paid sections: {paid_titles}")
check("paid含字义section", any("字义" in t for t in paid_titles))
check("paid含五行分布section", any("五行分布" in t for t in paid_titles))
check("paid含生肖section", any("生肖宜忌" in t for t in paid_titles))
check("paid含音律section", any("音律平仄" in t for t in paid_titles))


# ============================================================
# Case 5: 复姓 诸葛亮 — 极端4字名，三端输出完整度
# 诸16 葛15 亮9 → 天=16+15=31, 人=15+9=24, 地=9+1=10, 外=40-24+1=17, 总=16+15+9=40
# 注：诸葛亮 = 姓诸葛 + 名亮
# ============================================================
print("\n" + "=" * 80)
print("【Case 5】诸葛亮 — 极端3字名(复姓+单名) 三端完整")
print("=" * 80)
result5 = engine.cast(EngineInput(data={"name": "诸葛亮", "birth_year": 181, "question_type": "事业"}))
r5 = result5.raw_data
print(f"  五格={r5['wuge']}  三才={r5['sancai_wx']} → {r5['sancai_judge'][0]}")
print(f"  is_compound={r5['is_compound']}  surname='{r5['surname']}'  given='{r5['given']}'")

check("诸葛复姓识别", r5["surname"] == "诸葛")
check("名=亮", r5["given"] == "亮")
# 复姓天格 = 诸16 + 葛15 = 31
check("复姓天格=诸16+葛15=31", r5['wuge']['tian'] == 31, f"got {r5['wuge']['tian']}")
# 人格 = 葛15 + 亮9 = 24
check("人格=葛15+亮9=24(掘藏得金大吉)", r5['wuge']['ren'] == 24, f"got {r5['wuge']['ren']}")
# 地格 = 单名：亮9 + 1 = 10
check("地格=亮9+1=10(凶)", r5['wuge']['di'] == 10, f"got {r5['wuge']['di']}")
# 总格 = 16+15+9 = 40
check("总格=40", r5['wuge']['zong'] == 40, f"got {r5['wuge']['zong']}")

# 三端完整
a5 = engine.analyze(result5)
check("professional含康熙笔画", "康熙笔画" in a5.professional)
check("professional含五格数理", "五格数理" in a5.professional)
check("professional含三才配置", "三才配置" in a5.professional)
check("professional含综合评分", "综合评分" in a5.professional)
check("popular含核心运势", "核心运势" in a5.popular)
check("popular含三才简评", "三才配置" in a5.popular)
check("popular含事业针对性提示", ("针对性提示" in a5.popular and "事业" in a5.popular)
      or ("事业运" in a5.popular))
check("educational含姓名学基础", "姓名学基础" in a5.educational)
check("educational含康熙笔画规则", "康熙笔画计算规则" in a5.educational)
check("educational含五格计算公式", "五格计算公式" in a5.educational)
check("educational含三才五行尾数诀", "三才五行尾数诀" in a5.educational)
check("educational含五行生克", "五行生克" in a5.educational)
check("educational含81数理大吉数", "81数理核心大吉数" in a5.educational)

s5 = a5.details.get("score", {})
print(f"  综合评分: {s5.get('score')}/100 [{s5.get('level')}] 细分={s5.get('breakdown')}")
bd = s5.get("breakdown", {})
# 五维总和 = score
check("score breakdown五维加总=总分",
      bd.get("shuli", 0) + bd.get("sancai", 0) + bd.get("ziyi", 0) + bd.get("shengxiao", 0) + bd.get("yinlv", 0) == s5.get("score"),
      f"{bd} → sum={sum(bd.values())} score={s5.get('score')}")

# interpret 三个权限内容长度
for perm in ["free", "paid", "master"]:
    rep5 = engine.interpret(a5, permission_level=perm)
    content_len = len(rep5.content)
    print(f"  [{perm}] content_len={content_len}, sections={len(rep5.sections)}")

# free < paid < master 长度
len_free = len(engine.interpret(a5, "free").content)
len_paid = len(engine.interpret(a5, "paid").content)
len_master = len(engine.interpret(a5, "master").content)
check("free <= paid content长度", len_free <= len_paid, f"{len_free} vs {len_paid}")
check("paid <= master content长度", len_paid <= len_master, f"{len_paid} vs {len_master}")


# ============================================================
# Case 6: 边界 — 单字名+复姓：上官婉儿
# 上官=8复姓(上3+官8？不对：上康熙3画，官康熙8画 → 上官天格=3+8=11？但字典中"上官"未在康熙笔画中)
# 此 Case 仅用于验证引擎不会崩溃
# ============================================================
print("\n" + "=" * 80)
print("【Case 6】上官婉儿 + 空姓名 鲁棒性验证")
print("=" * 80)
# 上官婉儿
try:
    r6a = engine.cast(EngineInput(data={"name": "上官婉儿", "birth_year": 664}))
    a6a = engine.analyze(r6a)
    check("上官婉儿无异常", True)
    print(f"  上官婉儿: 五格={r6a.raw_data['wuge']} 三才={r6a.raw_data['sancai_judge'][0]} "
          f"score={a6a.details['score']['score']}")
except Exception as e:
    check("上官婉儿无异常", False, str(e))

# 仅一个字
try:
    r6b = engine.cast(EngineInput(data={"name": "赵"}))
    a6b = engine.analyze(r6b)
    check("单字'赵'无异常", True)
    print(f"  单字赵: 五格={r6b.raw_data['wuge']}")
except Exception as e:
    check("单字无异常", False, str(e))


# ============================================================
# 总结
# ============================================================
print("\n" + "=" * 80)
print(f"【验证结果】通过 {passed}/{total}  通过率 = {passed/total*100:.1f}%")
print("=" * 80)

if passed == total:
    print("\n🎉 全部通过！S6 姓名解析引擎端到端验证成功。")
else:
    print(f"\n⚠ 有 {total - passed} 项未通过，请检查。")
    sys.exit(1)
