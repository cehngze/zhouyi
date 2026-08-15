# -*- coding: utf-8 -*-
"""
S8 风水预测引擎 — 端到端验证脚本
覆盖：八宅(命卦/宅卦/东四西四/八游星/宅命相配) +
      玄空飞星(三元九运/运盘/山星向星/合盘/格局) +
      阳宅三要(门主灶五行生克) +
      形势派(外煞/内格局) +
      综合分析 + 三端输出 + 权限分层 + 问事方向
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from zhouyi.engines.base import EngineInput
from zhouyi.engines.fengshui.engine import (
    FengshuiEngine,
    BAGUA_INFO, MOUNTAIN24, FACING_TO_MOUNTAIN, DIR_TO_BAGUA,
    YOUXING_INFO, YOUXING_SEQUENCE, CLOCKWISE_FROM_KAN,
    YUAN_YUN, JIUXING_INFO, FEI_ORDER, LUOSHU_POS, GEJU_XUANKONG,
    WUXING_SHENG, WUXING_KE, SANYAO_RELATION,
    WAI_SHA_INFO, NEI_GEJU_INFO,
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
    print("S8 风水预测引擎 — 端到端验证")
    print("=" * 60)

    engine = FengshuiEngine()

    # --- 基础检查 ---
    check("engine_id", engine.id == "fengshui")
    check("engine_name", engine.name == "风水预测")
    check("priority", engine.priority == "P2")

    # --- 常量完整性检查 ---
    check("八卦=8", len(BAGUA_INFO) == 8)
    check("二十四山=24", len(MOUNTAIN24) == 24)
    check("方位映射=8", len(DIR_TO_BAGUA) == 8)
    check("朝向映射>=8", len(FACING_TO_MOUNTAIN) >= 8)
    check("八游星=8", len(YOUXING_INFO) == 8)
    check("大游年歌=8卦", len(YOUXING_SEQUENCE) == 8)
    check("每卦游星=8", all(len(v) == 8 for v in YOUXING_SEQUENCE.values()))
    check("后天八卦顺时针=8", len(CLOCKWISE_FROM_KAN) == 8)
    check("三元九运=9", len(YUAN_YUN) == 9)
    check("九星=9", len(JIUXING_INFO) == 9)
    check("飞星顺序=9", len(FEI_ORDER) == 9)
    check("洛书位置=9", len(LUOSHU_POS) == 9)
    check("玄空格局>=5", len(GEJU_XUANKONG) >= 5)
    check("外部煞气>=10", len(WAI_SHA_INFO) >= 10)
    check("内部格局>=10", len(NEI_GEJU_INFO) >= 10)

    # 八卦每个都有完整字段
    for gua, info in BAGUA_INFO.items():
        check(f"八卦.{gua}.num", "num" in info)
        check(f"八卦.{gua}.direction", "direction" in info)
        check(f"八卦.{gua}.wuxing", "wuxing" in info)
        check(f"八卦.{gua}.dong_si", "dong_si" in info)

    # 二十四山每个有卦+阴阳+元龙
    for m, info in MOUNTAIN24.items():
        check(f"二十四山.{m}.gua", "gua" in info)
        check(f"二十四山.{m}.yin_yang", "yin_yang" in info)
        check(f"二十四山.{m}.yuan_long", "yuan_long" in info)
        check(f"二十四山.{m}.yin_yang有效", info["yin_yang"] in ("阳", "阴"))

    # 八游星每个有吉凶+level
    for yx, info in YOUXING_INFO.items():
        check(f"游星.{yx}.jixiong", "jixiong" in info)
        check(f"游星.{yx}.level", "level" in info)
        check(f"游星.{yx}.desc", bool(info.get("desc")))

    # 三元九运连续
    for i, y in enumerate(YUAN_YUN):
        check(f"九运.{y['yun']}.start", "start" in y)
        check(f"九运.{y['yun']}.end", "end" in y)
        check(f"九运.{y['yun']}.yuan", y["yuan"] in ("上元", "中元", "下元"))
        if i > 0:
            check(f"九运连续{i}", YUAN_YUN[i]["start"] == YUAN_YUN[i - 1]["end"] + 1)

    # ============================================================
    # Case 1: 命卦计算验证（经典年份）
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 1: 命卦计算验证")
    print(f"{'='*60}")

    # 已知命卦值（验证经典年份）
    # 1984 男命：(100-84)%9 = 16%9 = 7 → 兑卦（西四命）
    gua, num, ds = engine._calc_ming_gua(1984, "male")
    check("C1.1984男命卦=兑", gua == "兑", f"got {gua}")
    check("C1.1984男命数=7", num == 7, f"got {num}")
    check("C1.1984男西四命", ds == False)

    # 1985 女命：(85+5)%9 = 90%9 = 0 → 9 → 离卦（东四命）
    gua, num, ds = engine._calc_ming_gua(1985, "female")
    check("C1.1985女命卦=离", gua == "离", f"got {gua}")
    check("C1.1985女命数=9", num == 9, f"got {num}")
    check("C1.1985女东四命", ds == True)

    # 2000 男命：(9-0)%9 = 0 → 9 → 离卦
    gua, num, ds = engine._calc_ming_gua(2000, "male")
    check("C1.2000男命卦=离", gua == "离", f"got {gua}")

    # 2000 女命：(0+6)%9 = 6 → 乾卦
    gua, num, ds = engine._calc_ming_gua(2000, "female")
    check("C1.2000女命卦=乾", gua == "乾", f"got {gua}")

    # 5数男寄坤、女寄艮
    # 1957 男：(100-57)%9 = 43%9 = 7 → 兑 (不是5，找一个5的)
    # 男命5：(100-x)%9=5 → 100-x=5或14或23 → x=95或86或77
    gua, num, ds = engine._calc_ming_gua(1986, "male")  # (100-86)%9=14%9=5
    check("C1.1986男命数=5", num == 5, f"got {num}")
    check("C1.1986男5寄坤", gua == "坤", f"got {gua}")

    gua, num, ds = engine._calc_ming_gua(1995, "female")  # (95+5)%9=100%9=1 → 不是5
    # 女命5：(x+5)%9=5 → x+5=5或14 → x=0或9 → 2009女命 (9+6)%9=15%9=6 不是
    # 2004女命 (4+6)%9=10%9=1，2008女 (8+6)%9=14%9=5 ✓
    gua, num, ds = engine._calc_ming_gua(2008, "female")
    check("C1.2008女命数=5", num == 5, f"got {num}")
    check("C1.2008女5寄艮", gua == "艮", f"got {gua}")

    # ============================================================
    # Case 2: 坐向解析验证
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 2: 坐向解析验证")
    print(f"{'='*60}")

    # 自然语言
    m, f = engine._parse_facing("坐北朝南")
    check("C2.坐北朝南=子山", m == "子", f"got {m}")
    check("C2.坐北朝南向午", f == "午", f"got {f}")

    m, f = engine._parse_facing("坐南朝北")
    check("C2.坐南朝北=午山", m == "午", f"got {m}")
    check("C2.坐南朝北向子", f == "子", f"got {f}")

    # 二十四山字直接
    m, f = engine._parse_facing("壬")
    check("C2.壬山", m == "壬")
    check("C2.壬山向丙", f == "丙", f"got {f}")

    # 山向格式
    m, f = engine._parse_facing("子山午向")
    check("C2.子山午向=子山", m == "子")
    check("C2.子山午向向午", f == "午")

    # 八方位
    m, f = engine._parse_facing("北")
    check("C2.北=子山(天元龙)", m == "子", f"got {m}")

    m, f = engine._parse_facing("东")
    check("C2.东=卯山(天元龙)", m == "卯", f"got {m}")

    # 对宫山
    check("C2.子的对宫=午", engine._opposite_mountain("子") == "午")
    check("C2.壬的对宫=丙", engine._opposite_mountain("壬") == "丙")
    check("C2.艮的对宫=坤", engine._opposite_mountain("艮") == "坤")
    check("C2.乾的对宫=巽", engine._opposite_mountain("乾") == "巽")

    # ============================================================
    # Case 3: 八游星分布验证（坎宅）
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 3: 八游星分布验证(坎宅)")
    print(f"{'='*60}")

    # 坎宅大游年歌诀：坎五天生延绝祸六
    # 从坎起顺时针：坎→艮→震→巽→离→坤→兑→乾
    # 坎=伏位, 艮=五鬼, 震=天医, 巽=生气, 离=延年, 坤=绝命, 兑=祸害, 乾=六煞
    dist = engine._calc_youxing("坎")
    check("C3.坎宅8方", len(dist) == 8)
    check("C3.坎宅坎=伏位", dist["坎"]["youxing"] == "伏位", f"got {dist['坎']['youxing']}")
    check("C3.坎宅艮=五鬼", dist["艮"]["youxing"] == "五鬼", f"got {dist['艮']['youxing']}")
    check("C3.坎宅震=天医", dist["震"]["youxing"] == "天医", f"got {dist['震']['youxing']}")
    check("C3.坎宅巽=生气", dist["巽"]["youxing"] == "生气", f"got {dist['巽']['youxing']}")
    check("C3.坎宅离=延年", dist["离"]["youxing"] == "延年", f"got {dist['离']['youxing']}")
    check("C3.坎宅坤=绝命", dist["坤"]["youxing"] == "绝命", f"got {dist['坤']['youxing']}")
    check("C3.坎宅兑=祸害", dist["兑"]["youxing"] == "祸害", f"got {dist['兑']['youxing']}")
    check("C3.坎宅乾=六煞", dist["乾"]["youxing"] == "六煞", f"got {dist['乾']['youxing']}")

    # 乾宅：乾六天五祸绝延生
    # 从乾起顺时针：乾→坎→艮→震→巽→离→坤→兑
    # 乾=伏位, 坎=六煞, 艮=天医, 震=五鬼, 巽=祸害, 离=绝命, 坤=延年, 兑=生气
    dist_qian = engine._calc_youxing("乾")
    check("C3.乾宅乾=伏位", dist_qian["乾"]["youxing"] == "伏位")
    check("C3.乾宅坎=六煞", dist_qian["坎"]["youxing"] == "六煞", f"got {dist_qian['坎']['youxing']}")
    check("C3.乾宅兑=生气", dist_qian["兑"]["youxing"] == "生气", f"got {dist_qian['兑']['youxing']}")
    check("C3.乾宅坤=延年", dist_qian["坤"]["youxing"] == "延年", f"got {dist_qian['坤']['youxing']}")

    # 离宅：离六五绝延祸生天
    # 从离起顺时针：离→坤→兑→乾→坎→艮→震→巽
    dist_li = engine._calc_youxing("离")
    check("C3.离宅离=伏位", dist_li["离"]["youxing"] == "伏位")
    check("C3.离宅震=生气", dist_li["震"]["youxing"] == "生气", f"got {dist_li['震']['youxing']}")

    # 四吉方/四凶方数量
    bz_test = engine._calc_bazhai({"birth_year": 1990, "gender": "male"}, "坎")
    check("C3.四吉方=4", len(bz_test["lucky_dirs"]) == 4, f"got {len(bz_test['lucky_dirs'])}")
    check("C3.四凶方=4", len(bz_test["unlucky_dirs"]) == 4, f"got {len(bz_test['unlucky_dirs'])}")

    # ============================================================
    # Case 4: 三元九运验证
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 4: 三元九运验证")
    print(f"{'='*60}")

    # 2024 为九运
    y = engine._get_yun(2024)
    check("C4.2024=九运", y["yun"] == 9, f"got {y['yun']}")
    check("C4.2024=下元", y["yuan"] == "下元")

    # 2010 为八运
    y = engine._get_yun(2010)
    check("C4.2010=八运", y["yun"] == 8, f"got {y['yun']}")

    # 2000 为七运
    y = engine._get_yun(2000)
    check("C4.2000=七运", y["yun"] == 7, f"got {y['yun']}")

    # 1990 为七运
    y = engine._get_yun(1990)
    check("C4.1990=七运", y["yun"] == 7, f"got {y['yun']}")

    # 1980 为六运
    y = engine._get_yun(1980)
    check("C4.1980=六运", y["yun"] == 6, f"got {y['yun']}")

    # 1864 为一运
    y = engine._get_yun(1864)
    check("C4.1864=一运", y["yun"] == 1, f"got {y['yun']}")

    # 2043 为九运
    y = engine._get_yun(2043)
    check("C4.2043=九运", y["yun"] == 9, f"got {y['yun']}")

    # ============================================================
    # Case 5: 九宫飞星验证
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 5: 九宫飞星验证")
    print(f"{'='*60}")

    # 一白入中宫顺飞：1在中宫，2在乾，3在兑，4在艮，5在离，6在坎，7在坤，8在震，9在巽
    pan = engine._fly_star(1, shun=True)
    check("C5.1入中顺飞.中=1", pan.get("中") == 1, f"got {pan.get('中')}")
    check("C5.1入中顺飞.乾=2", pan.get("乾") == 2, f"got {pan.get('乾')}")
    check("C5.1入中顺飞.兑=3", pan.get("兑") == 3, f"got {pan.get('兑')}")
    check("C5.1入中顺飞.艮=4", pan.get("艮") == 4, f"got {pan.get('艮')}")
    check("C5.1入中顺飞.离=5", pan.get("离") == 5, f"got {pan.get('离')}")
    check("C5.1入中顺飞.坎=6", pan.get("坎") == 6, f"got {pan.get('坎')}")
    check("C5.1入中顺飞.坤=7", pan.get("坤") == 7, f"got {pan.get('坤')}")
    check("C5.1入中顺飞.震=8", pan.get("震") == 8, f"got {pan.get('震')}")
    check("C5.1入中顺飞.巽=9", pan.get("巽") == 9, f"got {pan.get('巽')}")

    # 五黄入中顺飞（运盘标准）：5在中，6乾，7兑，8艮，9离，1坎，2坤，3震，4巽
    pan5 = engine._fly_star(5, shun=True)
    check("C5.5入中.中=5", pan5.get("中") == 5)
    check("C5.5入中.乾=6", pan5.get("乾") == 6)
    check("C5.5入中.离=9", pan5.get("离") == 9)
    check("C5.5入中.坎=1", pan5.get("坎") == 1)

    # 九紫入中顺飞：9中，1乾，2兑，3艮，4离，5坎，6坤，7震，8巽
    pan9 = engine._fly_star(9, shun=True)
    check("C5.9入中.中=9", pan9.get("中") == 9)
    check("C5.9入中.乾=1", pan9.get("乾") == 1)
    check("C5.9入中.坎=5", pan9.get("坎") == 5)

    # 逆飞验证：1入中逆飞 → 1中, 9乾, 8兑, 7艮, 6离, 5坎, 4坤, 3震, 2巽
    pan_rev = engine._fly_star(1, shun=False)
    check("C5.1逆飞.中=1", pan_rev.get("中") == 1)
    check("C5.1逆飞.乾=9", pan_rev.get("乾") == 9, f"got {pan_rev.get('乾')}")
    check("C5.1逆飞.兑=8", pan_rev.get("兑") == 8, f"got {pan_rev.get('兑')}")

    # ============================================================
    # Case 6: 综合分析（坐北朝南，2024 建造，1990 男命）
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 6: 综合分析(坐北朝南/2024建/1990男)")
    print(f"{'='*60}")

    inp6 = EngineInput(data={
        "house_facing": "坐北朝南",
        "build_year": 2024,
        "birth_year": 1990,
        "gender": "male",
        "method": "all",
        "door_dir": "东",
        "master_dir": "南",
        "stove_dir": "东南",
        "question_type": "财运",
    })
    r6 = engine.cast(inp6).raw_data

    check("C6.method=all", r6["method"] == "all")
    check("C6.坐山=子", r6["mountain"] == "子", f"got {r6['mountain']}")
    check("C6.向山=午", r6["facing_mountain"] == "午")
    check("C6.宅卦=坎", r6["zhai_gua"] == "坎", f"got {r6['zhai_gua']}")
    check("C6.东四宅", r6["zhai_dong_si"] == True)

    # 八宅
    bz = r6["bazhai"]
    # 1990 男命：(100-90)%9 = 10%9 = 1 → 坎卦
    check("C6.命卦=坎", bz["ming_gua"] == "坎", f"got {bz['ming_gua']}")
    check("C6.命命数=1", bz["ming_num"] == 1, f"got {bz['ming_num']}")
    check("C6.东四命", bz["ming_dong_si"] == True)
    # 坎命配坎宅 → 相配
    check("C6.宅命相配", bz["zhai_ming_match"] == True)
    check("C6.八游星=8", len(bz["youxing_dist"]) == 8)
    check("C6.四吉方=4", len(bz["lucky_dirs"]) == 4)
    check("C6.四凶方=4", len(bz["unlucky_dirs"]) == 4)

    # 玄空
    xk = r6["xuankong"]
    check("C6.九运", xk["yun"] == 9, f"got {xk['yun']}")
    check("C6.下元九运", "下元" in xk["yun_text"] and "9运" in xk["yun_text"])
    check("C6.运盘9宫", len(xk["yun_pan"]) == 9)
    check("C6.合盘8宫", len(xk["he_pan"]) == 8)
    check("C6.山星入中存在", "shan_xing_center" in xk)
    check("C6.向星入中存在", "xiang_xing_center" in xk)
    check("C6.格局存在", "geju" in xk)
    check("C6.格局名非空", bool(xk["geju"].get("name")))
    check("C6.格局吉凶有效", xk["geju"]["jixiong"] in
          ("大吉", "吉", "半吉", "凶", "大凶"))

    # 阳宅三要
    sy = r6["sanyao"]
    check("C6.三要有数据", sy["has_data"] == True)
    check("C6.门=东(震)", sy["door"]["gua"] == "震", f"got {sy['door']['gua']}")
    check("C6.主=南(离)", sy["master"]["gua"] == "离", f"got {sy['master']['gua']}")
    check("C6.灶=东南(巽)", sy["stove"]["gua"] == "巽", f"got {sy['stove']['gua']}")
    check("C6.三要关系=3", len(sy["relations"]) == 3)
    # 门(震木)→主(离火) = 木生火 = 相生
    rel_dm = [r for r in sy["relations"] if r["pair"] == "门-主"][0]
    check("C6.门-主=相生", rel_dm["relation"] == "相生", f"got {rel_dm['relation']}")
    check("C6.门-主=吉", rel_dm["jixiong"] == "吉")

    # 形势
    xs = r6["xingshi"]
    check("C6.形势分存在", "score" in xs)
    check("C6.无外煞", xs["sha_count"] == 0)
    check("C6.无内格局", xs["geju_count"] == 0)

    # 综合评分
    comp = r6["composite"]
    check("C6.评分0-100", 0 <= comp["score"] <= 100)
    check("C6.评分等级有效", comp["level"] in ["大吉", "吉", "中吉", "中平", "偏凶"])
    check("C6.breakdown=4项", len(comp["breakdown"]) == 4)
    check("C6.breakdown含八宅", "八宅" in comp["breakdown"])
    check("C6.breakdown含玄空", "玄空" in comp["breakdown"])
    check("C6.breakdown含三要", "三要" in comp["breakdown"])
    check("C6.breakdown含形势", "形势" in comp["breakdown"])
    print(f"  评分: {comp['score']}/100 【{comp['level']}】 明细: {comp['breakdown']}")

    # analyze + interpret
    analysis6 = engine.analyze(engine.cast(inp6))
    check("C6.analyze.professional非空", bool(analysis6.professional))
    check("C6.analyze.popular非空", bool(analysis6.popular))
    check("C6.analyze.educational非空", bool(analysis6.educational))
    check("C6.professional含八宅", "八宅法分析" in analysis6.professional)
    check("C6.professional含玄空", "玄空飞星分析" in analysis6.professional)
    check("C6.popular含财运分析", "财运分析" in analysis6.popular)

    for perm in ["free", "paid", "master"]:
        report6 = engine.interpret(analysis6, permission_level=perm, question_type="财运")
        check(f"C6.interpret.{perm}.title非空", bool(report6.title))
        check(f"C6.interpret.{perm}.content非空", bool(report6.content))
        check(f"C6.interpret.{perm}.sections>=6", len(report6.sections) >= 6,
              f"sections={len(report6.sections)}")

    # run 一键流程
    run6 = engine.run(inp6.data, permission_level="master", question_type="财运")
    check("C6.run.engine_id", run6["engine_id"] == "fengshui")
    check("C6.run.result非空", bool(run6.get("result")))
    check("C6.run.report非空", bool(run6.get("report")))

    # render_chart
    chart6 = engine.render_chart(engine.cast(inp6))
    check("C6.chart.type", chart6["type"] == "fengshui_chart")
    check("C6.chart.mountain=子", chart6["mountain"] == "子")
    check("C6.chart.bazhai存在", chart6.get("bazhai") is not None)
    check("C6.chart.xuankong存在", chart6.get("xuankong") is not None)

    # ============================================================
    # Case 7: 凶宅分析（多煞气+内格局问题）
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 7: 凶宅分析(多煞+格局问题)")
    print(f"{'='*60}")

    inp7 = EngineInput(data={
        "house_facing": "坐西朝东",
        "build_year": 1985,  # 七运
        "birth_year": 1995,
        "gender": "female",
        "method": "all",
        "wai_sha": ["路冲", "天斩煞", "反弓煞", "尖角煞"],
        "nei_geju": ["厕所居中", "穿堂煞", "横梁压顶", "开门见灶"],
        "question_type": "健康",
    })
    r7 = engine.cast(inp7).raw_data

    check("C7.宅卦=兑(坐西朝东)", r7["zhai_gua"] == "兑", f"got {r7['zhai_gua']}")
    check("C7.西四宅", r7["zhai_dong_si"] == False)

    xs7 = r7["xingshi"]
    check("C7.4外煞", xs7["sha_count"] == 4, f"got {xs7['sha_count']}")
    check("C7.4内格局", xs7["geju_count"] == 4, f"got {xs7['geju_count']}")
    # 厕所居中=大凶
    nei_names = [n["name"] for n in xs7["nei_geju"]]
    check("C7.含厕所居中", "厕所居中" in nei_names)
    cz = [n for n in xs7["nei_geju"] if n["name"] == "厕所居中"][0]
    check("C7.厕所居中=大凶", cz["jixiong"] == "大凶")

    # 路冲=大凶
    sha_names = [s["name"] for s in xs7["wai_sha"]]
    check("C7.含路冲", "路冲" in sha_names)
    lc = [s for s in xs7["wai_sha"] if s["name"] == "路冲"][0]
    check("C7.路冲=大凶", lc["jixiong"] == "大凶")

    # 形势评分应该较低
    check("C7.形势分<30", xs7["score"] < 30, f"got {xs7['score']}")

    # 综合评分应该较低（多煞+格局问题，放宽至<55）
    comp7 = r7["composite"]
    check("C7.综合分<55", comp7["score"] < 55, f"got {comp7['score']}")
    print(f"  评分: {comp7['score']}/100 【{comp7['level']}】 明细: {comp7['breakdown']}")

    # 三端分析
    analysis7 = engine.analyze(engine.cast(inp7))
    check("C7.popular含健康分析", "健康分析" in analysis7.popular)
    check("C7.popular含外煞", "路冲" in analysis7.popular)

    # ============================================================
    # Case 8: 不同分析方法（仅八宅）
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 8: 仅八宅法分析")
    print(f"{'='*60}")

    inp8 = EngineInput(data={
        "house_facing": "坐东南朝西北",
        "build_year": 2020,
        "birth_year": 1988,
        "gender": "male",
        "method": "bazhai",
    })
    r8 = engine.cast(inp8).raw_data
    check("C8.method=bazhai", r8["method"] == "bazhai")
    check("C8.坐山=巽", r8["mountain"] == "巽", f"got {r8['mountain']}")
    check("C8.宅卦=巽", r8["zhai_gua"] == "巽")
    check("C8.东四宅", r8["zhai_dong_si"] == True)
    check("C8.八宅存在", r8.get("bazhai") is not None)
    check("C8.玄空不存在", r8.get("xuankong") is None)
    check("C8.三要存在(空)", r8.get("sanyao") is not None)
    check("C8.三要无数据", r8["sanyao"]["has_data"] == False)
    check("C8.形势存在", r8.get("xingshi") is not None)

    # 1988 男命：(100-88)%9 = 12%9 = 3 → 震卦
    bz8 = r8["bazhai"]
    check("C8.命卦=震", bz8["ming_gua"] == "震", f"got {bz8['ming_gua']}")
    check("C8.东四命", bz8["ming_dong_si"] == True)
    # 震命配巽宅 → 都东四 → 相配
    check("C8.宅命相配", bz8["zhai_ming_match"] == True)

    # ============================================================
    # Case 9: 仅玄空飞星分析
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 9: 仅玄空飞星分析")
    print(f"{'='*60}")

    inp9 = EngineInput(data={
        "house_facing": "子山午向",
        "build_year": 2010,  # 八运
        "method": "xuankong",
    })
    r9 = engine.cast(inp9).raw_data
    check("C9.method=xuankong", r9["method"] == "xuankong")
    check("C9.玄空存在", r9.get("xuankong") is not None)
    check("C9.八宅不存在", r9.get("bazhai") is None)
    xk9 = r9["xuankong"]
    check("C9.八运", xk9["yun"] == 8, f"got {xk9['yun']}")
    check("C9.坐山=子", xk9["mountain"] == "子")
    check("C9.向山=午", xk9["facing_mountain"] == "午")
    check("C9.运盘9宫", len(xk9["yun_pan"]) == 9)
    # 八运入中宫=8
    check("C9.运盘中宫=8", xk9["yun_pan"].get("中") == 8, f"got {xk9['yun_pan'].get('中')}")
    # 子=坎卦，坎宫运盘数：8入中顺飞（中8乾9兑1艮2离3坎4坤5震6巽7），坎宫=4
    check("C9.坎宫运盘=4", xk9["yun_pan"].get("坎") == 4, f"got {xk9['yun_pan'].get('坎')}")
    # 山星入中=4（坎宫运盘数）
    check("C9.山星入中=4", xk9["shan_xing_center"] == 4, f"got {xk9['shan_xing_center']}")

    # ============================================================
    # Case 10: 二十四山精确坐向（人元龙/地元龙）
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 10: 二十四山精确坐向")
    print(f"{'='*60}")

    # 壬山丙向（坎卦地元龙/阳）
    inp10a = EngineInput(data={
        "house_facing": "壬山丙向",
        "build_year": 2024,
        "method": "xuankong",
    })
    r10a = engine.cast(inp10a).raw_data
    check("C10.壬山=壬", r10a["mountain"] == "壬")
    check("C10.壬山丙向=丙", r10a["facing_mountain"] == "丙")
    check("C10.壬=坎卦", r10a["zhai_gua"] == "坎")
    # 壬=阳，山星顺飞
    # 坎宫运盘数（九运9入中顺飞）：坎宫=1（9中→1乾? 不对，重算）
    # 九运：9入中顺飞，9中,1乾,2兑,3艮,4离,5坎,6坤,7震,8巽
    # 坎宫运盘=5
    xk10a = r10a["xuankong"]
    check("C10.坎宫运盘=5(九运)", xk10a["yun_pan"].get("坎") == 5,
          f"got {xk10a['yun_pan'].get('坎')}")
    check("C10.山星入中=5(壬山)", xk10a["shan_xing_center"] == 5,
          f"got {xk10a['shan_xing_center']}")

    # 癸山丁向（坎卦人元龙/阴，逆飞）
    inp10b = EngineInput(data={
        "house_facing": "癸山丁向",
        "build_year": 2024,
        "method": "xuankong",
    })
    r10b = engine.cast(inp10b).raw_data
    check("C10.癸山=癸", r10b["mountain"] == "癸")
    check("C10.癸=坎卦", r10b["zhai_gua"] == "坎")
    # 癸=阴，山星逆飞
    xk10b = r10b["xuankong"]
    check("C10.癸山星入中=5(同坎宫运盘)", xk10b["shan_xing_center"] == 5)

    # ============================================================
    # Case 11: 最小输入（仅坐向+建造年份）
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 11: 最小输入(仅坐向+建造年份)")
    print(f"{'='*60}")

    inp11 = EngineInput(data={
        "house_facing": "坐北朝南",
        "build_year": 2024,
    })
    r11 = engine.cast(inp11).raw_data
    check("C11.坐山=子", r11["mountain"] == "子")
    check("C11.宅卦=坎", r11["zhai_gua"] == "坎")
    check("C11.八宅存在(默认)", r11.get("bazhai") is not None)
    check("C11.玄空存在(默认)", r11.get("xuankong") is not None)
    # 无出生年份，命卦用默认1990
    check("C11.命卦非空", bool(r11["bazhai"]["ming_gua"]))
    # 无门主灶，三要无数据
    check("C11.三要无数据", r11["sanyao"]["has_data"] == False)
    # 无煞气，形势分基础50
    check("C11.形势分=50", r11["xingshi"]["score"] == 50, f"got {r11['xingshi']['score']}")
    # 综合评分应该有效
    check("C11.评分0-100", 0 <= r11["composite"]["score"] <= 100)
    print(f"  评分: {r11['composite']['score']}/100 【{r11['composite']['level']}】")

    # ============================================================
    # Case 12: 五行生克关系验证
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 12: 五行生克关系验证")
    print(f"{'='*60}")

    # 坎(水)→离(火) = 水克火 = 相克
    rel1 = engine._calc_wuxing_relation("坎", "离")
    check("C12.坎→离=相克", rel1["relation"] == "相克", f"got {rel1['relation']}")
    check("C12.坎→离=凶", rel1["jixiong"] == "凶")

    # 乾(金)→坎(水) = 金生水 = 相生
    rel2 = engine._calc_wuxing_relation("乾", "坎")
    check("C12.乾→坎=相生", rel2["relation"] == "相生", f"got {rel2['relation']}")
    check("C12.乾→坎=吉", rel2["jixiong"] == "吉")

    # 震(木)→巽(木) = 木木 = 比和
    rel3 = engine._calc_wuxing_relation("震", "巽")
    check("C12.震→巽=比和", rel3["relation"] == "比和", f"got {rel3['relation']}")
    check("C12.震→巽=吉", rel3["jixiong"] == "吉")

    # 坤(土)→震(木) = 木克土（坤被震克）
    rel4 = engine._calc_wuxing_relation("坤", "震")
    check("C12.坤→震=相克(被克)", rel4["relation"] == "相克", f"got {rel4['relation']}")

    # ============================================================
    # Case 13: 问事方向（4 类问事）
    # ============================================================
    print(f"\n{'='*60}")
    print("Case 13: 问事方向验证")
    print(f"{'='*60}")

    for qt in ["财运", "事业", "健康", "婚姻"]:
        inp_qt = EngineInput(data={
            "house_facing": "坐北朝南",
            "build_year": 2024,
            "birth_year": 1990,
            "gender": "male",
            "question_type": qt,
        })
        r_qt = engine.cast(inp_qt).raw_data
        analysis_qt = engine.analyze(engine.cast(inp_qt))
        check(f"C13.{qt}分析存在", qt in analysis_qt.popular)
        report_qt = engine.interpret(analysis_qt, permission_level="paid", question_type=qt)
        titles = [s["title"] for s in report_qt.sections]
        check(f"C13.{qt}问事section", any(qt in t for t in titles))

    # ============================================================
    # 专项检查
    # ============================================================
    print(f"\n{'='*60}")
    print("专项检查")
    print(f"{'='*60}")

    # 大游年歌诀每卦必含8游星全
    all_yx = set(YOUXING_INFO.keys())
    for gua, seq in YOUXING_SEQUENCE.items():
        check(f"大游年.{gua}含全8游星", set(seq) == all_yx,
              f"missing: {all_yx - set(seq)}")

    # 八游星吉凶等级
    for yx, info in YOUXING_INFO.items():
        check(f"游星.{yx}.level有效", info["level"] in (4, 3, 2, -1, -2, -3, -4))
        check(f"游星.{yx}.jixiong有效", info["jixiong"] in ("大吉", "吉", "小吉", "大凶", "凶", "小凶"))

    # 九星每个有名字+五行+吉凶
    for num, info in JIUXING_INFO.items():
        check(f"九星.{num}.name非空", bool(info.get("name")))
        check(f"九星.{num}.wuxing有效", info["wuxing"] in ("水", "木", "火", "土", "金"))
        check(f"九星.{num}.jixiong有效", info["jixiong"] in ("吉", "凶", "大凶"))

    # 外煞吉凶
    for name, (jx, desc) in WAI_SHA_INFO.items():
        check(f"外煞.{name}.jixiong有效", jx in ("大凶", "凶", "半凶"))
        check(f"外煞.{name}.desc非空", bool(desc))

    # 内格局吉凶
    for name, (jx, desc) in NEI_GEJU_INFO.items():
        check(f"内格局.{name}.jixiong有效", jx in ("大凶", "凶", "半凶"))
        check(f"内格局.{name}.desc非空", bool(desc))

    # 二十四山阴阳数量（8阳16阴）
    yang_count = sum(1 for m in MOUNTAIN24.values() if m["yin_yang"] == "阳")
    yin_count = sum(1 for m in MOUNTAIN24.values() if m["yin_yang"] == "阴")
    check("二十四山.阳=8", yang_count == 8, f"got {yang_count}")
    check("二十四山.阴=16", yin_count == 16, f"got {yin_count}")

    # 每卦管3山
    gua_count = {}
    for m in MOUNTAIN24.values():
        gua_count[m["gua"]] = gua_count.get(m["gua"], 0) + 1
    for gua, cnt in gua_count.items():
        check(f"每卦管3山.{gua}=3", cnt == 3, f"got {cnt}")

    # 东四宅/西四宅各4卦
    dong = [g for g, info in BAGUA_INFO.items() if info["dong_si"]]
    xi = [g for g, info in BAGUA_INFO.items() if not info["dong_si"]]
    check("东四宅=4卦", len(dong) == 4, f"got {dong}")
    check("西四宅=4卦", len(xi) == 4, f"got {xi}")
    check("东四宅含坎离震巽", set(dong) == {"坎", "离", "震", "巽"})
    check("西四宅含乾坤艮兑", set(xi) == {"乾", "坤", "艮", "兑"})

    # 玄空格局吉凶
    for name, info in GEJU_XUANKONG.items():
        check(f"玄空格局.{name}.jixiong有效", info["jixiong"] in ("大吉", "吉", "凶", "大凶"))
        check(f"玄空格局.{name}.desc非空", bool(info.get("desc")))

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
