# 非AI代码阶段验收与数据状态

本文件区分代码测试、真实本地浏览器流程和实际年度审核。不得把其中一项替代其他项。当前不是77年全量数据最终PASS。

## 已执行的代码验证

- 年度准入单元测试10项，覆盖D+candidate放行、A/B/C/unknown、版权各风险状态、摘要篡改、版本/完成状态、四项定位、未审核年度、错误出生键、路径越界与商业标志。
- 编译器到实际准入读者的完整往返测试2项，使用单盘合成审核元数据，验证紧凑分片及定位错配拒绝。
- 新知识关联测试4项，含13种真实检索题、来源回溯、辅星/四化/三方四正和假来源拒绝。
- 版权信号测试5项，保持原16字指纹、繁简归一和课程章节边界，并验证重跑保留失败现场。
- DeepSeek冻结测试2项，断言不读取提供商配置或凭据环境、不进入传输。
- 保留原38组古籍检索、十二宫原生事实回归，以及既有小型数据管理测试。前端TypeScript与Vite构建通过。

另有完整合成365日年度测试1项，通过8,760个测试出生键、113,880篇和227,760个测试段落核对真实Zstd/LRU、原子回读、复用与篡改拒绝。它不属于真实年度审计。

以上合计30个unittest测试方法全部通过（其中原古籍方法包含38组查询）。Python 3.11.15，Node v24.19.0；未安装或升级依赖。Vite仅有既有__dirname未来配置加载器提示，不影响构建。

## 真实浏览器

已用现有Playwright与真实Edge执行本地三服务流程，结果LOCAL PASS。实际FastAPI、SQLAlchemy、原生Node排盘、SQLite FTS5与浏览器UI均运行，没有模型传输。

测试资料为合成出生资料；审核元数据为明确标记的合成测试夹具，不代表真实1990年或77年的授权。测试数据库、知识索引与微型年度缓存全部独立，未访问正在使用的P0-07缓存。

覆盖登录、排盘、保存、13维界面、规则、十二宫逐宫点击、主辅星/四化/三方四正、古籍搜索与原文回溯、保存报告、实际Markdown下载和历史恢复。真实业务HTTP额外验证D且版权无信号可预览、A/B/C隔离、课程风险隔离、错哈希隔离和审核清单缺失全隔离。

测试证据保存在仓库外 `E:\project\zhouyi\zy\ziwei-nonai-test-runs`，成功运行标识ziwei-reading-CkYKtL（前次lcM25e亦通过），含result.json、report.md、页面截图及服务日志。未发生后端外部连接或浏览器模型/messages请求；AI入口显示待配置且发送禁用。

## 仍在进行或等待

P0-07继续后台全量审计，不能标77年通过。P0-08新口径尚未启动，等待P0-07最终证明；1950旧扫描的复用仍须逐段验收，1990同口径清单需补齐。真实双审计准入清单尚未发行，因此本轮没有新增真实年度正文预览，实际可启用候选数量尚未建立，不能把夹具13维通过数量计入。

全集独立底本未确认，仍不导入。商业授权均未完成、commercial_approved=false。代码开发在隔离工作树完成测试，实际审计工作区尚未回填这些修改；Git提交/PR及回填状态以本轮最终交付为准。

DeepSeek完全冻结。旧模型集成类增加显式冻结跳过标记，保留全部断言；5项均跳过，未执行setUp、配置读取或合成供应商传输。模型列表及真实模型测试未运行，它们不计为失败或真实模型验收通过。

## 数据进度快照

截至2026-11-26T15:44:28+08:00，P0-07完成15/77年（1950—1963、1990），正在1964年verify阶段。完成覆盖131,472盘、1,709,136篇、57,741,415个段落位置；A=0、B=765,210、C=17,333,215、D=39,642,990。D不代表商用批准或已证明隐藏生成条件无影响。

P0-08新口径完成0/77；旧1950与1990报告单列，尚未作为新准入资料放行。所有实际年度新增启用候选为0，真实交集候选总量尚未建立。逐年分类及62个未完成年度详见[状态快照](ziwei-non-ai-audit-snapshot.json)。快照只反映上述时点，实时进度以reference中的原子检查点为准。

本次614个非用户.env受保护文件哈希一致，原工作区20文件状态及审计工作区状态均未改变，main仍为4136bca。P0-07失败现场与历史检查点保留；1956完整8,784盘新旧参数对照已通过，未把两端240盘试验视为年度证明。

## 交付文件清单

- `.gitignore`
- `backend/scripts/audit_ziwei_copyright77.py`
- `backend/scripts/build_ziwei_admission_registry.py`
- `backend/scripts/continue_ziwei_non_ai_audits.py`
- `backend/tests/features/test_ziwei_admission_builder.py`
- `backend/tests/features/test_ziwei_annual_access.py`
- `backend/tests/features/test_ziwei_copyright_runner.py`
- `backend/tests/features/test_ziwei_copyright_signals.py`
- `backend/tests/features/test_ziwei_knowledge_links.py`
- `backend/tests/features/test_ziwei_non_ai_freeze.py`
- `backend/tests/features/test_ziwei_reading.py`
- `backend/zhouyi/api/routes/ziwei_interpretation.py`
- `backend/zhouyi/features/ziwei_ai/report.py`
- `backend/zhouyi/features/ziwei_annual_access.py`
- `backend/zhouyi/features/ziwei_copyright_audit.py`
- `backend/zhouyi/features/ziwei_dataset.py`
- `backend/zhouyi/features/ziwei_knowledge_links.py`
- `docs/ziwei-annual-brightness-audit.md`
- `docs/ziwei-annual-copyright-audit.md`
- `docs/ziwei-content-access-policy.md`
- `docs/ziwei-interpretation-operations.md`
- `docs/ziwei-knowledge-base-sources.md`
- `docs/ziwei-non-ai-audit-snapshot.json`
- `docs/ziwei-non-ai-final-acceptance.md`
- `frontend/scripts/test-ziwei-non-ai-final-e2e.mjs`
- `frontend/scripts/ziwei_non_ai_fixture.py`
- `frontend/src/components/ziwei/PalacePanel.tsx`
- `frontend/src/components/ziwei/ReadingPanels.tsx`
- `frontend/tsconfig.app.json`
- `frontend/tsconfig.node.json`
- `frontend/vite.config.ts`

非AI代码阶段结论LOCAL PASS；全年份数据审核结论PARTIAL PASS（仍在运行）。实际年度正文新增开放为0。
