# 紫微古籍检索与格局证据

## 第二阶段检索与元数据

固定三卷底本仍为2,034个单元、89个篇章或子篇。新增 edition、verification_status 和 sihua_tags，原始文字保留。检索新增 sihua、edition 参数，与 star、palace、pattern、空格组合关键词共同使用；edition 接受修订号或document_id。结果可回溯固定版本链接与同篇全部段落。

本轮38个星曜、宫位、四化和格局检索全部有结果，每条返回原文均直接核对仓库内固定底本文字。另验证组合筛选、异名、版本过滤和未命中。宫位分析可按实际宫星、四化和规则名称请求古籍关联；词项命中本身不构成传统断语成立证明。

三份上游选编的75段原文保持独立隔离。骨髓赋通过已有三卷本的原篇提供，避免重复入库。公开资料研究未取得可直接放行的《全集》独立转录底本，本轮没有新增未经核清来源的内容。


工作台按命盘事实查询本机 SQLite。检索返回古籍的实际文字、篇名、段落编号、转录修订和来源链接。规则面板读取原生 TypeScript 识别器的输出。规则中的书名与古籍检索中的逐段引文分别标识。

## 底本与选编审计

公开索引采用维基文库《紫微斗數全書》现有三卷的固定修订。卷一 7913704 有 56 个含正文的篇或子篇、580 个正文单元，卷二 1963110 有 13 篇、1,007 个单元，卷三 2268626 有 20 篇、447 个单元。合计 89 篇或子篇、2,034 个正文单元。签入的 wikitext 保留原字形、标点、章节和盘图，包括卷一的《斗数骨髓赋》《女命骨髓赋》。解析器按页面标题层级、原文行和诗行编址，保留问答长段，展示同一节的全部单元。引导词和“见前批注”留在上下文中。古籍文本为公版，转录本中受保护的贡献按 CC BY-SA 4.0 署名并以相同许可共享。项目增加索引、主题标签和检索用字形规范，原始底本单独保存。[卷一及贡献者](https://zh.wikisource.org/w/index.php?oldid=7913704) · [卷二及贡献者](https://zh.wikisource.org/w/index.php?oldid=1963110) · [卷三及贡献者](https://zh.wikisource.org/w/index.php?oldid=2268626) · [许可](https://creativecommons.org/licenses/by-sa/4.0/) · [维基媒体条款第 7 节](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content)

上游公开选编固定在提交 ff9a1470ebe652e57b9d690f5d01db9a04f47aae。该选编和上游 v4.0 数据生成引擎分开记录。审计读取三份 TS 的全部章节和段落，记录源文件和每段 SHA-256、上游 ID、篇名及可定位的底本段落。三个源文件均通过校验。[上游古籍源码](https://github.com/cehngze/ziwei-doushu/tree/ff9a1470ebe652e57b9d690f5d01db9a04f47aae/lib/classics)

| 上游选编 | 全部段落 | 整段对齐三卷 | 含可定位的连续短语 | 课程信号 |
|---|---:|---:|---:|---:|
| 骨髓赋 | 29 | 0 | 2 | 0 |
| 紫微斗数全集 | 29 | 0 | 0 | 0 |
| 紫微斗数全书 | 17 | 0 | 1 | 1 |

75 段中包含现代职业描述、编者转述和课程观点。课程来源 1 段单列，其余 74 段保留版本核对状态。公开索引返回固定转录本的原文。每个命中的上游连续短语至少七字，经过有限字形规范和标点处理；短语交叉引用只定位可核对的底本行，不能推定相邻论断或上游全段获授权。原选编保留在固定源码，索引审计目录仅保存指纹和链接。目录介绍、章节副题、translation、niNote 和《天纪》课程未进入公开全文。当前可公开检索的《骨髓赋》采用《全书》所收文本；《全集》选编 29 段仍需独立底本或权利复核。搜索未命中时返回空数组，调用方据此显示资料不足。

## 构建与查询

初次请求以单个 SQLite 写事务生成元数据、三份选编审计目录、段落表和 FTS5。后续只读已建成的版本，升级索引时仅替换专用表。默认 SQLite 文件在忽略版本控制的 backend/data/ziwei/classics-index.sqlite。通过 ZIWEI_KNOWLEDGE_DB 可指定独立可写目录的绝对路径。无需在线下载、向量数据库或模型调用。

在仓库根目录的 PowerShell 中运行以下命令。实际解释器可换为已安装本项目后端依赖的 Python。

~~~powershell
$env:PYTHONPATH = 'backend'
..\myenv\python.exe -X utf8 -m zhouyi.features.ziwei_knowledge
..\myenv\python.exe -X utf8 backend/scripts/audit_ziwei_classics.py ..\ziwei-source-inspection\ziwei-doushu-ff9a1470ebe652e57b9d690f5d01db9a04f47aae --check
..\myenv\python.exe -m unittest discover -s backend/tests/features -p test_ziwei_knowledge_rules.py -v
~~~

后端鉴权接口沿用工作台公共前缀 /api/v1/ziwei/interpretation。GET /knowledge?q=紫微%20天府 以空格组合检索词，支持 star、palace、pattern 精确过滤以及 limit。每段须匹配全部检索词。单字分词搭配 FTS5 短语匹配，支持两字星名，按是否命中专章、正文及 BM25 排序。宫名异称和星名尾字“星”按固定词表处理。杀破狼也能查到《问破军所主若何》同时论破军、贪狼、七杀的真实段落；“杀破狼”在该处是现代检索标签。关闭 FTS5 的 SQLite 返回 engine=sqlite-substring，并使用子串匹配与频次排序。索引不可访问时报服务不可用，区别于 no_results。

GET /knowledge/{source_id} 返回该条目在当前底本中的章节上下文。条目携带 document_id、chapter_id、paragraph_id、original_text、normalized_text、星曜/宫位/格局/主题标签、source、license、version 及可选选编交叉定位。书目版本决定编号的解释，保存报告时应一并保留版本。

## 规则证据

原生 patterns.ts 识别格局，府相朝垣的命宫见禄以及阳梁昌禄、杀破狼、机月同梁的三方吉化加分均从星对象读取 siHua。基础排盘保持原有逻辑。[上游修复 7264e08](https://github.com/Renhuai123/ziwei-doushu/commit/7264e08b0b41a3e27ac786e232f0819c188eeabe)

Python 将本次生成的十二宫、主辅煞曜、亮度、农历资料、生年四化、命身宫、原生格局的成立/加分/破格条件，以及命宫三方四正连到同一份快照。三方四正取命宫地支 m 以及 m+4、m+8、m+6，对 12 取模。每条规则含稳定名称指纹、程序版本、所涉宫位的宫干支与星表。matched_facts 包含原生判定所需的会照背景，未给未命中的星曜编造断语。当前大限沿用原生索引；当前流年按快照虚岁及农历出生年还原，并列出干支与太岁所临本命宫。confidence_type 表示传统程序规则命中。

## 验收

测试使用真实索引和临时独立 SQLite。检查紫微星、天机星、夫妻宫、官禄宫、财帛宫、化禄、化权、杀破狼、机月同梁、府相朝垣十题全部命中，逐项与底本原文及对应完整章节比对。组合词、标签、未命中、非法来源、索引打开失败、无 FTS5 环境、并发首次建库以及规则事实与虚岁流年另有覆盖。
