# KB-V2.1 开源能力复用审计

来源为 cehngze/ziwei-doushu，固定提交 ff9a1470ebe652e57b9d690f5d01db9a04f47aae。目标以 KB-V2 f6a3d97f77fd4524976f1e5cc7159f451123ea29 为基线。本轮不改原生排盘、四化或已验收格局条件。

通过 GitHub 指定提交的递归 Git tree（非最新 main）核对本地源归档全部122个blob，Git对象SHA-1全部相符，另记录文件SHA-256。可复核元数据为 backend/data/ziwei/upstream-ff9a1470-tree.json；校验工具为 backend/scripts/audit_ziwei_open_source_reuse.py。该工具只读取来源，不导入课程或现代断语正文。

| 来源模块 | 状态 | 目标与依据 |
| --- | --- | --- |
| lib/ziwei/algorithm.ts | 已完整迁移 | services/ziwei/lib/ziwei/algorithm.ts；规范化换行后源码相同 |
| lib/ziwei/patterns.ts | 已部分迁移 | services/ziwei/lib/ziwei/patterns.ts；保留目标已验收的四化字段检测修复与server-only适配；本轮不回滚或改条件 |
| lib/ziwei/sihua.ts | 已完整迁移 | services/ziwei/lib/ziwei/sihua.ts；规范化换行后源码相同 |
| lib/ziwei/constants.ts | 已完整迁移 | services/ziwei/lib/ziwei/constants.ts；规范化换行后源码相同 |
| lib/ziwei/types.ts | 已完整迁移 | services/ziwei/lib/ziwei/types.ts；规范化换行后源码相同 |
| lib/ziwei/yunxian-context.ts | 已完整迁移 | services/ziwei/lib/ziwei/yunxian-context.ts；规范化换行后源码相同 |
| components/StarDetailPanel.tsx | 已部分迁移 | frontend/src/components/ziwei/KnowledgeCenter.tsx；星曜点击和档案框架已由KB-V2具备；STAR_DETAIL现代解释未移入，改用带原文证据的自动候选 |
| components/PatternsCard.tsx | 已部分迁移 | frontend/src/components/ziwei/ReadingPanels.tsx；格局卡片、required/bonus/breaking已有；复用原生计算与AST条件模板，不复制解释散文 |
| components/ChartSummary.tsx | 已部分迁移 | frontend/src/components/ziwei/SourceResult.tsx；命宫、十二宫、四化和运限事实已呈现；现代性格摘要不作为新知识来源 |
| components/InsightPanel.tsx | 已部分迁移 | frontend/src/components/ziwei/source/InsightPanel.tsx；原界面交互已有本地工作台对应；模型对话冻结，不复制话术与课程断语 |
| lib/classics/ | 已部分迁移 | backend/zhouyi/features/ziwei_kb_v2/；目录、章节、段落定位、检索和阅读均已有等效实现；75段选编不冒充完整古籍，不重复导入 |
| lib/seo/knowledge.ts | 已部分迁移 | backend/zhouyi/features/ziwei_kb_v21/；复用14主星/主题框架和静态名称；STAR_DB为空，不能迁入182篇实际不存在的详情 |
| app/library/ | 已部分迁移 | frontend/src/components/ziwei/KnowledgeCenter.tsx；目录树、阅读、搜索、上下文已由V2完整提供；不为Next.js路由重复安装框架 |
| app/knowledge/ | 尚未迁移 | frontend/src/components/ziwei/KnowledgeCenter.tsx；Next.js静态SEO路由未迁移；本轮在已有React中心提供14主星/12宫档案，不制造空库断语 |
| lib/ziwei/db-analysis.ts | 原项目未开放 | ；STAR_DB确为空对象；缺少完整十四主星×13主题论断，不抓取或伪造 |
| lib/ziwei/heming-knowledge.ts | 尚未迁移 | ；含课程原话、现代整理和全网资料自述；文字权利未确认，全部排除，不以代码MIT代替文字授权 |
| docs/tianji-ziwei/ | 尚未迁移 | ；独立CC BY-NC-SA 4.0及第三方课程权利，禁止进入商业产品知识库 |
| approved_fixed_wikitext + current KB-V2 | 需要自行补充 | KB-V2.1 profiles/typed relations；专业字段的可追溯自动提取、关系类型/状态和组合检索；复用既有索引与原生规则，不新增算法 |

五个原生模块在规范化换行后与来源相同。patterns.ts包含此前已经验收的server-only适配与实际siHua字段检测修复（63行diff输出），本轮全部保留；不能把它称为逐字相同，也不能把未启用运限口径称为新功能已实现。

STAR_DB确为空对象。14×13仅是页面/类型的主题框架，不能声称182篇完整主星论断已经开放。新知识档案使用现有FTS5和固定古籍，而不是为这些空字段编写解释。

StarDetailPanel的现代星曜解释、STAR_DESCRIPTIONS、heming-knowledge课程/现代整理、tianji-ziwei课程资料均未导入。根MIT用于代码复用；docs/tianji-ziwei/LICENSE.md另行标明CC BY-NC-SA 4.0及第三方课程权利，不能据根许可证推定这些文字可商用。

Next.js SEO路由保留为尚未迁移；React知识中心提供等效知识查询交互，未重新安装Next.js或重复创建排盘、规则和阅读器。全集全文未引入，七卷明刊本仍只有书目记录。

机器复用证据：E:/project/zhouyi/zy/ziwei-kb-v21-local/open-source-reuse.json。知识与测试交付见[自动扩充](ziwei-knowledge-auto-expansion-v21.md)、[验收](ziwei-knowledge-v21-test-report.md)。
