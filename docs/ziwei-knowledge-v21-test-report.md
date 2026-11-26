# KB-V2.1 工程验收记录

基于KB-V2提交f6a3d97f77fd4524976f1e5cc7159f451123ea29，来源固定ff9a1470ebe652e57b9d690f5d01db9a04f47aae。本轮结论LOCAL PASS，等待GPT独立验收。知识关系仍为自动候选，不等于人工专业结论或商业授权。最终提交见PR #2及仓库外交接清单。

## 测试结果

- 最终41项unittest方法全部通过，耗时94.841秒。新增13项方法覆盖109组冻结检索用例、全部74份档案、来源SHA/版本/原句校验、复合五行、未知字段、旧2249关系投影、原生四化及模板、分页、私有事实隔离、原盘及规则不变、越权与认证、拒绝外来/旧版本库、重复查询不写文件。
- 109组冻结检索用例中106组命中、3组正确为空（含无古籍命中的天机+化科组合）；固定预期总数、前三项ID与原文SHA，而非每次运行重新生成期望。保留旧56组V2、38组本地查询和全部已有知识测试；另验证非AI冻结入口不能触达供应商。
- TypeScript检查与Vite生产构建通过。Python3.11.15、Node24.19.0沿用本机环境，不安装/升级依赖。唯一构建提示仍为既有__dirname未来配置加载器兼容提示。
- 真实Edge、真实本地FastAPI/SQLAlchemy/FTS5、真实dist与原生Node完整通过。流程包含登录、目录/版本/许可、原文阅读/上下文/对照、旧ID定位、筛选、原关系回溯、空结果、逐一点击14主星和12宫、四化映射、格局条件模板、多星组合、属性原句和SHA回读，以及真实合成出生资料排盘保存、宫位/星曜跳转。
- 浏览器测试数据库和知识索引全部隔离，年度正文路由明确503，任何年度文件/缓存读取或非本机网络访问均失败保护。年度缓存访问0、外部连接0、模型请求0。未加载用户.env，子进程环境按变量名称过滤供应商密钥，无密钥值读取或输出。

## 独立回读

对新增签名代码和原生元数据固定LF换行，避免Windows autocrlf改变校验字节；用Git实际checkout过滤输出验证快照SHA保持一致。原排盘及Wikitext规则未改。

只读校验覆盖三份原文件SHA、712切片、2034旧ID和原payload、2249旧关系、1637观点、33原生规则参考以及侧库7520条静态关系，9053次来源见证检查全部通过。原KB-V2文件SHA保持3ba81e814944b4d067179fef3f53170c1e902d1c0eaa147c520b836b33cf62d4，代码签名保持4e3d10424fac139ea0508dae6cc0cf7fd5f1edce77ea42f18c64cb97beebab96。

最终侧库签名：758bcc9c443a38748adbce5965ba2248ffeec86e0b2156a555ca912794f59c86。
CLI静态侧库文件SHA：fecff59e54cb9d238425e50bca6bd324e0ee72b4cc61b1a0746109e1891b9976。

独立CLI与浏览器实际使用的entity_ref（122）、profile（74）、knowledge_relation（7520）和meta表逐行完全相同。浏览器侧库另存122条chart_fact、6条rule_result，均computed、owner_id=1；公共静态表没有这两类私有关系。因此两份侧库文件不应宣称字节相同，比较证明明确只限静态表。原V2基础索引两份仍字节相同。

## 实际规模及权限

新增23个术语值节点（8种原文五行字面值、3种古籍星系、2排星分组、10天干），总122引用。原14主星名称已存在，不虚报新增14星。74档案覆盖14主星、12宫、4四化、44静态格局。

7520静态关联含旧2249投影，净增5271；其中4829为candidate、2691为source_linked，人工verified=0。后者仅是来源定位。类型为text_candidate4829、source_reference2470、alias_mapping221。原生四化查表40项、格局源码46个声明（44静态名+2动态模板）、100个条件模板。条件模板不当成本盘成立结果；程序计算事实与古籍候选隔离。

公版古籍与Wikisource整理许可分别保留。未导入现代主星论断、heming课程、CC BY-NC-SA天纪内容、未知全集全文或七卷影像；STAR_DB为空的事实在复用清单中说明。未增加人工审核工作流，也未将任何候选自动升级成人工verified。未开放年度13维正文，commercial_approved=false边界保持。

## 证据与执行异常

本地证据目录：E:/project/zhouyi/zy/ziwei-nonai-test-runs/ziwei-kb-v21-3OWBxV，包含result.json、readback.json、knowledge-v21.png、真实服务日志及独立数据库。截图已回读。

仓库外汇总：E:/project/zhouyi/zy/ziwei-kb-v21-local，含open-source-reuse.json、coverage-final.json、release-v21-final-20261126.json、readback-final.json、static-readback-comparison.json和final2-unittest.log。

首轮浏览器期间侧库代码版本被更新，触发旧签名拒绝，结果FAIL现场保留在ziwei-kb-v21-WLdUhN；随后固定版本重跑通过，复合五行及同段出处补齐后再次完整重跑通过。没有降低断言或把失败步骤计为通过。所有原始和中间结果保留。

39份审计队列固定输入哈希完全匹配；services核心、固定三卷、原KB-V2包、package/lock均无改动。原zy_project保留20项并发修改；审计工作区HEAD仍5b20cf7，main仍4136bca。没有控制后台进程、修改检查点或缓存、重复启动审计、配置或调用DeepSeek。

## 本轮文件清单

- .gitattributes
- backend/data/ziwei/native-knowledge-ff9a1470.json
- backend/data/ziwei/upstream-ff9a1470-tree.json
- backend/scripts/audit_ziwei_open_source_reuse.py
- backend/scripts/build_ziwei_kb_v21.py
- backend/scripts/export_ziwei_native_knowledge.mjs
- backend/scripts/verify_ziwei_kb_v21.py
- backend/tests/features/test_ziwei_kb_v21.py
- backend/tests/features/test_ziwei_kb_v21_api.py
- backend/tests/fixtures/ziwei-kb-v21-search.json
- backend/zhouyi/api/routes/__init__.py
- backend/zhouyi/api/routes/ziwei_knowledge_v21.py
- backend/zhouyi/features/ziwei_kb_v21/__init__.py
- backend/zhouyi/features/ziwei_kb_v21/engine.py
- backend/zhouyi/features/ziwei_kb_v21/native.py
- backend/zhouyi/features/ziwei_kb_v21/service.py
- docs/ziwei-knowledge-auto-expansion-v21.md
- docs/ziwei-knowledge-v21-test-report.md
- docs/ziwei-open-source-reuse-audit.md
- frontend/scripts/test-ziwei-knowledge-v2-e2e.mjs
- frontend/scripts/test-ziwei-knowledge-v21-e2e.mjs
- frontend/src/api/knowledgeV21.ts
- frontend/src/components/ziwei/AutomaticKnowledge.tsx
- frontend/src/components/ziwei/KnowledgeCenter.tsx
- frontend/src/components/ziwei/PalacePanel.tsx

运行方法与API、逐星/逐宫覆盖、状态语义见[自动扩充报告](ziwei-knowledge-auto-expansion-v21.md)；逐项来源与复用状态见[开源复用清单](ziwei-open-source-reuse-audit.md)。
