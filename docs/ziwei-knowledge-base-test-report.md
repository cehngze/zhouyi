# KB-V2 最终验收记录

代码基线：dca6a806c7ce05c55c0bbff480095d0b2834c328。本轮工程验收结论为LOCAL PASS，等待GPT独立验收；不代表全部知识已人工核验或取得商业授权。最终Commit见PR #2及本轮交接记录。

## 自动化与浏览器结果

- 22项unittest方法全部通过，耗时24.171秒。其中V2知识层14项（含56组真实底本检索）、真实FastAPI路由2项、原38组查询及十二宫事实2项、既有知识关联4项。
- 完整核对2034旧ID及payload，新增稳定块ID、顺序定位、繁简与别名、十二宫/身宫区分、四化/格局/书籍/版本/卷章过滤、精确短语、分页、空结果、同章上下文、证据来源、候选与核验状态、版本独立存储、假来源拒绝、外来库拒绝、规则事实不变及重复查询不写索引。
- TypeScript与Vite生产构建通过。Python 3.11.15、Node v24.19.0沿用本机版本，无安装或升级依赖。构建只有既有__dirname未来配置加载器提示。
- 真实Edge、真实本地FastAPI/SQLAlchemy与SQLite FTS5通过完整知识中心流程。前端使用实际dist，不启动Vite；原生Node只在合成出生资料的命盘阶段启动。
- 浏览器覆盖真实登录、独立目录与版本许可、章节树、原文/Wikitext、原始SHA与旧ID映射、完整同章上下文、下一段/段落跳转、原文对照、多条件/别名/版本/精确短语、星曜及宫位术语、候选关系和并列观点、原文回溯、空结果、真实排盘保存与宫位知识关联。
- 测试业务库、旧知识索引和V2索引均为独立文件；没有使用用户真实出生信息。年度正文接口在测试服务中明确503禁用，并保护任何实际年度访问。年度缓存访问0、外部模型请求0、后端外部连接0。

最新浏览器证据目录：`E:\project\zhouyi\zy\ziwei-nonai-test-runs\ziwei-kb-v2-iMkmcJ`，含result.json、knowledge-center.png、服务日志、独立业务库与知识索引。截图已回读。单测原始日志：`E:\project\zhouyi\zy\ziwei-kb-v2-local\final-unittest-readonly.log`。

## 全部数据独立回读

独立只读校验器逐一核验3份固定文件SHA、712个原文切片、2034个旧ID及行摘要、2249条关系证据、1637条观点、33条原生规则定位与全部外键，结果PASS。这是来源/定位完整性验证，不是把全部关系升级为verified。

CLI构建索引与浏览器实际使用索引分别回读，两份数据库的文件SHA-256完全相同，支持本版本构建可重复及只读查询不改文件的结论。

索引签名：`4e3d10424fac139ea0508dae6cc0cf7fd5f1edce77ea42f18c64cb97beebab96`

两份SQLite文件SHA-256：`3ba81e814944b4d067179fef3f53170c1e902d1c0eaa147c520b836b33cf62d4`。

## 实际规模

| 项目 | 数量与状态 |
| --- | --- |
| 作品/版本 | 3个Book、3个Edition；只有三卷固定转录具备全文，另两项为七卷书目和全集待核 |
| 导入卷册/标题 | 3卷、93标题节点；其中89节点有原有正文，另4为空结构标题 |
| 原有兼容单元 | 2034，全部保留，按原章整行和出现顺序映射，无缺失 |
| 原始结构块 | 712：正文386、诗赋198、引导词/小标题候选122、原盘图/预格式6 |
| 默认正文检索 | 584块；其余结构仍在上下文保留，可勾选检索 |
| 术语 | 99：28星曜、12宫、身宫位置1、四化4、格局44、亮度7、几何3 |
| 名称/别名 | 221个实体与形式的对应项，含99个规范名、额外122个形式 |
| 关系 | 2249：2247自动候选、2条历史原句字面核对；人工核验0 |
| 观点 | 1637个历史原文观点候选，流派不自动推定 |
| 规则证据 | 33项historical_reference/candidate，不改变原生成立条件 |

正文计数变化来自整段诗赋与跨行段落归组，以及单独识别引导词/图块；不删除原始行、原始文件或旧ID。新ID包含Edition命名空间，不因为文字相同自动合并不同见证。

## 执行异常与解决

Windows受限沙箱曾阻塞asyncio创建本地socketpair；两次受控测试被终止，在允许本地回环的环境重跑后通过，没有升级依赖。浏览器首轮测试服务缺少导入路径，修复后再跑；另一轮需展开关系详情才能点击隐藏按钮，已补全相同真实操作。失败日志和原结果保留，没有删除验收断言或将失败步骤标成通过。

资源不足时暂缓浏览器；后续系统释放内存后才启动。最终测试按阶段记录实际内存额度。索引初始化标记改为只在首次创建设置，新增重复查询文件SHA不变的断言。

## 来源与权限边界

三卷固定版本及SHA完整保留，详见sources文档。七卷明刊本只核对官方索引书目，页面直接获取403，影像reuse_unknown，没有下载或分发。全集独立底本edition_review，29段精选不导入；骨髓赋复用既有篇章，不重复正文。

原文定位已核验不意味着每一段的时代性质、流派、现代整理贡献和所有关系均已人工审定。122个引导词/小标题为规则识别候选；两条verified仅限字面原句，不是现代预测效力或人工授权。

旧审计队列39份固定摘要均未变化，原始Wikitext、排盘算法、package/lock文件不修改；原zy_project仍保留20项并发修改，审计工作区保持5b20cf7及原状态，origin/main保持4136bca。没有访问年度缓存、修改检查点、启动版权扫描、开放未审核13维正文、配置/读取用户API Key或调用DeepSeek。

## 本轮文件清单

- `backend/scripts/build_ziwei_kb_v2.py`
- `backend/scripts/verify_ziwei_kb_v2.py`
- `backend/tests/features/test_ziwei_kb_v2.py`
- `backend/tests/features/test_ziwei_kb_v2_api.py`
- `backend/zhouyi/api/routes/__init__.py`
- `backend/zhouyi/api/routes/ziwei_knowledge_v2.py`
- `backend/zhouyi/features/ziwei_kb_v2/__init__.py`
- `backend/zhouyi/features/ziwei_kb_v2/ontology.py`
- `backend/zhouyi/features/ziwei_kb_v2/parser.py`
- `backend/zhouyi/features/ziwei_kb_v2/service.py`
- `backend/zhouyi/features/ziwei_kb_v2/sources.py`
- `backend/zhouyi/features/ziwei_kb_v2/store.py`
- `docs/ziwei-knowledge-base-architecture-v2.md`
- `docs/ziwei-knowledge-base-ontology.md`
- `docs/ziwei-knowledge-base-relations.md`
- `docs/ziwei-knowledge-base-retrieval.md`
- `docs/ziwei-knowledge-base-schema.md`
- `docs/ziwei-knowledge-base-sources.md`
- `docs/ziwei-knowledge-base-test-report.md`
- `frontend/scripts/test-ziwei-knowledge-v2-e2e.mjs`
- `frontend/scripts/ziwei_kb_v2_test_server.py`
- `frontend/src/api/knowledgeV2.ts`
- `frontend/src/components/ziwei/KnowledgeCenter.tsx`
- `frontend/src/components/ziwei/PalacePanel.tsx`
- `frontend/src/components/ziwei/ZiweiWorkspace.tsx`
- `frontend/src/components/ziwei/knowledge-v2.css`
- `frontend/src/components/ziwei/source/InsightPanel.tsx`
