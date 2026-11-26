# KB-V2.1 自动知识扩充

工程基线f6a3d97，来源固定为ff9a1470；本轮不使用大模型，也不以人工逐条核验作为查询和候选展示的前置条件。所有新提取档案和文字关系都保持extraction_status=candidate、human_verification=unverified，页面显示“自动关联，尚未人工核验”。这不是将候选升级成专业定论或商业授权。

## 实际规模

复用99个原有术语，新增23个术语值节点（{"element": 8, "historical_star_system": 3, "placement_group": 2, "stem": 10}），共122个实体引用。14主星、12宫、4四化、44静态格局共74份结构化档案。不是新增14个主星，也没有新增古籍正文。

侧库静态关系7520条，其中旧2249条完整投影，增量5271条；不能将2249再加到侧库总数。类型为text_candidate=4829、source_reference=2470、alias_mapping=221；状态candidate=4829、source_linked=2691，人工verified=0。来源链接表示可定位，不表示关系含义经过人工验证。

text_candidate内部语义实际计数：{"star_configuration_candidate": 1419, "textual_statement_candidate": 159, "brightness_statement": 607, "transformation_palace_candidate": 9, "geometry_statement_candidate": 4, "pattern_condition_candidate": 47, "palace_association_candidate": 2, "historical_literal_configuration": 2, "same_passage_reference": 2483, "explicit_attribute_candidate": 83, "source_comment_placement_group": 14}。同段出处链接与原句词项关系分别标明，绝不从共现自动推出吉凶、因果或规则成立。

原KB-V2完全保留：三卷、93标题、712结构块（默认正文584），2034旧ID/payload/SHA、2249关系、1637原文观点和33原生规则历史参考。两条旧verified仅是此前字面核对，原表未改；侧库引用保留legacy_verification_status并明确human_verification=unverified。

## 主星与宫位覆盖

| 主星 | 五行候选唯一值 | 古籍星系唯一候选 | 原文出处项 | 排星分组 | 相关宫位候选数 |
| --- | --- | --- | ---: | --- | ---: |
| 紫微 | 土 | 空（缺失/非唯一） | 97 | 紫微系 | 12 |
| 天机 | 木 | 南斗 | 75 | 紫微系 | 12 |
| 太阳 | 火 | 空（缺失/非唯一） | 73 | 紫微系 | 12 |
| 武曲 | 金 | 北斗 | 86 | 紫微系 | 12 |
| 天同 | 空（缺失/非唯一） | 南斗 | 62 | 紫微系 | 12 |
| 廉贞 | 火 | 北斗 | 87 | 紫微系 | 12 |
| 天府 | 土 | 南斗 | 70 | 天府系 | 12 |
| 太阴 | 水 | 北斗 | 73 | 天府系 | 12 |
| 贪狼 | 空（缺失/非唯一） | 北斗 | 90 | 天府系 | 12 |
| 巨门 | 水 | 北斗 | 74 | 天府系 | 12 |
| 天相 | 水 | 南斗 | 69 | 天府系 | 12 |
| 天梁 | 土 | 南斗 | 65 | 天府系 | 12 |
| 七杀 | 空（缺失/非唯一） | 南斗 | 86 | 天府系 | 12 |
| 破军 | 水 | 北斗 | 83 | 天府系 | 12 |

五行提取只读取已核验固定古籍正文/诗赋中的近邻明确“属…”句；保留火金、水木等复合值，不截取首字。多个来源值冲突时字段为null，所有见证并列保留。古籍星系为原文候选，与紫微系/天府系的代码排星分组分开存储，后者标明源码路径、行号和SHA，不能混作同一分类。

宫位出处覆盖：命宫 251项；兄弟宫 16项；夫妻宫 19项；子女宫 13项；财帛宫 31项；疾厄宫 26项；迁移宫 33项；交友宫 18项；官禄宫 47项；田宅宫 24项；福德宫 21项；父母宫 24项

每份档案包含标准名、别名、基础术语、可溯源属性候选、相关实体、古籍段落ID、原始SHA和许可；无可靠定义时保留null。古籍星曜—宫位—四化—格局链接为同句/同段出处候选，可回到具体段落。本宫、对宫、三合宫、实际落星和四化只由当前命盘结构计算，写入隔离的私有chart_relation表。

## 原生规则和关系隔离

| 类型 | 状态 | 含义及保存位置 |
| --- | --- | --- |
| chart_fact | computed | 已有排盘快照投影，按用户/记录/快照SHA隔离保存 |
| rule_result | computed | 已有规则引擎执行结果，不改成立、加分或破格条件，私有保存 |
| text_candidate | candidate | 原句词项、同段出处、属性及排星注释候选，非确定吉凶 |
| source_reference | source_linked | 2430条实体—出处定位和40条原生四化查表关联，不冒充出生盘事实 |
| alias_mapping | source_linked | 221个名称/别名与规范实体对应，只用于术语检索 |

computed仅表示程序计算结果。source_linked仅表示已关联来源。候选内容的人工状态为unverified；当前不安排人工核验，不提供审核操作入口，不自动产生human verified。

直接调用既有sihua.ts得到40个天干×四化映射；通过已安装TypeScript编译器AST提取46个格局声明（44静态名和2动态名模板），共100个可能条件模板。它们是源码分支模板，不表示本盘已成立。命盘实际规则结论仍调用既有analyze_rules及原生detectedPatterns，保持原口径。静态索引、模板和解释出处不会反向参与排盘。

## 检索与页面

复用KB-V2 SQLite FTS5及繁简、别名、固定文件SHA校验、章节阅读和原文对照，不创建向量库。

新增前缀/api/v1/ziwei/knowledge-v21：catalogue、profiles/{名称或ID}、relations、search，以及records/{id}/palaces/{branch}。全部沿用登录鉴权，记录接口先验证归属。公共relations接口不读取私有chart_relation；传chart_fact或rule_result返回空。

search新增stars参数，以逗号/顿号分隔单星、多星，最多14项。先按FTS缩小候选，再按全部星曜实体取交集，再分页；保留q、phrase、star、palace、sihua、pattern、book、edition、volume、chapter等已有过滤。未知星曜、组合或资料缺失返回空，不替换成其他资料。对应原文/上下文/版本文字对照复用knowledge-v2接口。没有第二个已核实全文底本时，不制造跨版异文结论。

知识中心新增“自动知识档案”页，支持14主星、12宫、四化、格局及多星/宫位/四化组合；星曜、宫位原有入口也能打开结构化档案。显示原文、书名、固定版本、卷章、段落ID、SHA、关联实体、类型、状态、许可和来源。三方四正与规则条件仍在本盘事实区展示，古籍候选与计算结果分开。

## 运行与恢复

使用已有Python3.11.15、Node24.19.0和现有依赖，不安装或升级。全部SQLite和证据保存在仓库外E:/project/zhouyi/zy/ziwei-kb-v21-local。

```powershell
E:/project/zhouyi/zy/myenv/python.exe -X utf8 -B backend/scripts/build_ziwei_kb_v21.py --db E:/project/zhouyi/zy/ziwei-kb-v21-local/release-v21-final-20261126.sqlite --base-db E:/project/zhouyi/zy/ziwei-kb-v2-local/release-v2-20261126.sqlite --report E:/project/zhouyi/zy/ziwei-kb-v21-local/release-v21-final-20261126.json
E:/project/zhouyi/zy/myenv/python.exe -X utf8 -B backend/scripts/verify_ziwei_kb_v21.py --db E:/project/zhouyi/zy/ziwei-kb-v21-local/release-v21-final-20261126.sqlite --base-db E:/project/zhouyi/zy/ziwei-kb-v2-local/release-v2-20261126.sqlite --report E:/project/zhouyi/zy/ziwei-kb-v21-local/readback-final.json
```

应用可用非敏感变量ZIWEI_KB_V2_DB和ZIWEI_KB_V21_DB指定各自独立索引。默认侧库在仓库外按代码签名选择新文件；旧文件不清理、不覆盖。拒绝外来库、业务库、年度缓存库和签名不匹配侧库。构建使用事务；读取会核对原文来源、切片和SHA。原生元数据可用backend/scripts/export_ziwei_native_knowledge.mjs显式再导出，源文件或快照SHA变更时拒绝继续使用旧导出。

## 来源限制

仍只使用原三卷固定底本，不导入75段选编、未知全集全文、七卷影像、heming现代解释或CC BY-NC-SA课程。全部2034旧ID及原文SHA不变。公版古籍与受保护的Wikisource整理贡献分别标明，后者保留CC BY-SA 4.0来源许可。没有凭借MIT替文字授权，没有商业批准，也未打开任何新年度13维正文。

近邻文本识别、标题提及、同段词项和别名是程序候选，可能有歧义；来源定位可复现不代表其现代效力已获确认。没有逐条人工核验阻塞查询的流程，未确认知识保持候选或空值，系统不会补写断语。
