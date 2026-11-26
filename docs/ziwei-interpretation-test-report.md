# 紫微智能解读 MVP 验收记录

## 第二阶段非 AI 验收

本地功能结论为 LOCAL PASS，包含登录、真实排盘、十三维查询、十二宫逐宫选择、星曜与四化、三方四正、格局条件、古籍原文和上下文、知识关联、报告生成下载及历史恢复。整体年度审计任务为PARTIAL PASS，完整算法和剩余年度版权扫描仍待继续。

| 检查 | 实测 |
|---|---|
| 全年结构 | 77/77年，674,976盘、8,774,688篇，缺失组合/重复/无效记录/JSON错误均为0，77份zstd测试退出码均为0 |
| 恢复 | 相同版本复跑77年，逐个核对压缩摘要后全部复用完成结果；小型全年度fixture另测删除一条组合应FAIL |
| 公开源码对照 | 1950—1961各600盘，共7,200盘。两端命宫首主星不符0，122,304个亮度字段差异，其余A/C/D/E差异0，亮度差异均属于既定九星 |
| 版权扩展 | 1950全量3,855,553段，定位清单与分类合计逐条核对相等，压缩派生清单133,419,042字节；正文仍隔离 |
| 古籍 | 38组检索与原文字面核对通过，版本/四化/星曜组合过滤及无结果通过 |
| 后端本地专项 | 11项通过，涵盖结构恢复、宫位事实、知识、缓存及授权边界 |
| 既有会话与报告 | 5项兼容性单元测试通过，其既有本地测试传输与本轮非AI浏览器验收分别记录 |
| Node | 类型检查和全部现有回归通过，含四化专项及768个完整性样本 |
| 前端 | tsc与Vite生产构建通过，524模块；现有组件、SSE分块与断线回归保留并通过 |
| Edge | 最终验收证据 ziwei-reading-elwa6C，LOCAL PASS。十二宫逐一比较实际星数，古籍关联返回底本，下载Markdown与保存内容完全相同 |
| 模型冻结 | 本轮无真实供应商调用。Edge后端外部socket连接被测试守卫阻断，零尝试，浏览器无DeepSeek或/messages请求；未配置提问按钮禁用 |

首次Edge测试发现星曜点击被空的可选回调吞掉，修复后完整重跑通过。用户已有的独立环境准备报告保留在本地，原工作区和.env受哈希保护。

全部年度逐年统计、依赖差异及未完成项见[全年份审计报告](ziwei-annual-audit-report.md)与[机器统计](ziwei-annual-audit-summary.json)。本次数据原件和课程正文均在仓库外。



### 第二阶段文件清单

```text
backend/scripts/audit_ziwei_years.py
backend/scripts/render_ziwei_audit_report.py
backend/tests/features/test_ziwei_annual_audit.py
backend/tests/features/test_ziwei_local_analysis.py
backend/zhouyi/api/routes/ziwei_interpretation.py
backend/zhouyi/features/ziwei_ai/report.py
backend/zhouyi/features/ziwei_knowledge.py
backend/zhouyi/features/ziwei_rules.py
docs/ziwei-annual-audit-report.md
docs/ziwei-annual-audit-summary.json
docs/ziwei-interpretation-architecture.md
docs/ziwei-interpretation-data-contract.md
docs/ziwei-interpretation-knowledge-base.md
docs/ziwei-interpretation-license-notes.md
docs/ziwei-interpretation-operations.md
docs/ziwei-interpretation-test-report.md
frontend/scripts/test-ziwei-local-e2e.mjs
frontend/scripts/ziwei_local_network_guard.py
frontend/src/api/interpretation.ts
frontend/src/components/ziwei/PalacePanel.tsx
frontend/src/components/ziwei/ReadingPanels.tsx
frontend/src/components/ziwei/source/ChartBoard.tsx
frontend/src/components/ziwei/source/InsightPanel.tsx
frontend/src/components/ziwei/source/PalaceCell.tsx
services/ziwei/audit-year-compatibility.cjs
```

## 第一阶段历史验收记录

以下保留第一阶段当时的环境与验收证据。

**PARTIAL PASS。** 后端进程、Windows 用户和系统环境均未发现 DeepSeek 密钥，项目也没有本地 .env。官方模型列表探测在配置检查处返回“后端尚未配置 DEEPSEEK_API_KEY”。本轮没有取得供应商侧的成功回答、真实 token 用量或计费证据。

## 数据与原生服务

| 验收对象 | 实测 |
|---|---|
| 基线 | 本地和 GitHub main 均为 4136bca080209c41b6705dbfa93a94240f3c4c31。开发与集成提交在独立 feature 分支 |
| 下载 | 下载前 E 盘可用 77,619,056,640 字节。1950–2026 年共 77 份压缩文件，161,407,000 字节，逐文件 SHA-256 同时符合官方 Release 附件摘要、MANIFEST 和 SHA256SUMS |
| 清单覆盖 | 发布方列出 674,976 盘、8,774,688 篇解读、56,577,041,818 个未压缩字节。本轮按年处理 |
| 1990 实测 | 8,760 个唯一出生键等于 365×12×2 的期望集合。逐行 JSON、日期、时辰、性别和 13 维非空字符串全部通过，计 113,880 篇 |
| 年度索引 | 逐一回读全部 8,760 个偏移和长度，行摘要和出生键均匹配。最后一段覆盖至文件末尾 742,012,341 字节 |
| 原件 | JSONL SHA-256 为 1c8d25a6894e49be21d48c91290c64023fe663837880692a088a9283d4759bfd。压缩件 SHA-256 为 d89f446543a2f542c03b8df2e81cfc48cf422b7968bf833d6ceeebfd3f94f4da。zstd -t --long=27 退出码 0 |
| 默认流派查询 | 1990-01-01-0-male 的 13 维均有内部预览段，事业 19 段、健康 14 段。响应提示本盘 QS/split 与来源 XD2/split 的差别及未完成商业授权审核 |
| 服务回归 | Node 类型检查、原有十个回归脚本通过。含 768 张采样盘和 24,106 天夏令时对照。迁移来源 ff9a147 与本地适配器 600 组完整盘比较通过 |
| 跨层回归 | Python / Node / FastAPI 的 49 项断言通过；原命盘记录和档案归属 21 项断言通过。其他 11 个引擎的 44 项输出契约断言通过，既有后端 pytest 测试 20 项通过 |

1990 年亮度分级采用已完成的 P0-03。公开对照排盘版本为 0e39b5c9a17e707291f20ef3cc125b3e885351d4，发布清单中的生产引擎为 c25dd495。上述 600 组针对现有迁移来源的回归，仅验证本次改动对原生排盘的影响。

## 工作台与规则

| 验收对象 | 实测结果 |
|---|---|
| 规则加分 | 府相朝垣、阳梁昌禄、杀破狼、机月同梁按星曜 siHua 检查。10 张真实盘的 30 项正反例断言通过，包含单禄、单权及禄存，原生算法文件没有改动 |
| 古籍 | SQLite FTS5 实际建立三卷《紫微斗数全书》的 2,034 个正文单元索引，共 89 个篇章或子篇。十组指定问题均返回可逐字回查的原文及出处。未命中、条件组合、并发建库、缺 FTS5 的显式降级也通过 |
| 上游选编 | 75 段全部对照。整段吻合 0 段，3 段含可定位的连续短语，1 段命中课程信号。选编原文维持隔离。《骨髓赋》可以检索三卷本所收篇章，《紫微斗数全集》独立底本待核 |
| 缓存 | 真实命中 2000-02-29-11-female，按需解压并返回 13 维隔离摘要。1990 以外 76 个年度尚无逐键审计，不开放正文。LRU、保留用户文件、并发、文件损坏和缺失专项通过 |
| 干净检出 | 14 项后端数据、古籍、规则、SSE 和权限专项全部通过。前端 tsc、523 模块 Vite 生产构建、组件及 UTF-8 分块断线测试通过 |
| 实际环境的 Edge | 登录 → 原生排盘 → 保存 → 13 维及事业主题 → 格局 → 古籍原文及上下文 → 发送问题收到缺密钥 503 → 重新打开已保存会话 → 生成并下载 Markdown。结果 PARTIAL PASS |
| 合成模型传输的 Edge | 同一真实界面和本地服务完成首问、两轮连续追问、会话重开和导出。观察到 delta/done，逐轮验证传入历史和用量。另从临时数据库只读核对 3 个完整回答均进入报告、3 条用量、模型版本及十二宫快照。结果 TRANSPORT PASS |

首次合成浏览器试跑发现 Edge 调试协议无法回读已经关闭的 SSE 响应。验收工具改为在测试页复制响应并校验流，复跑通过。真实供应商的额度、真实 token、响应质量和三轮链路仍待后端配置有效密钥后验收。构建提示 Vite 的未来配置加载兼容性，FastAPI TestClient 提示测试传输库的未来兼容性；本轮断言均照常执行。

## 复现

在项目根目录以项目 Python 运行 `backend/scripts/prepare_ziwei_dataset.py --verify-only` 可独立核查 77 份文件。进入 backend 运行 `python -m unittest tests.features.test_ziwei_dataset tests.features.test_ziwei_dataset_local tests.features.test_ziwei_knowledge_rules tests.features.test_ziwei_reading -v`。在 frontend 运行 `npm run test:ziwei-ui` 和 `npm run build`，在 services/ziwei 运行 `npm run typecheck` 和 `npm test`。

浏览器脚本 `node frontend/scripts/test-ziwei-reading-e2e.mjs` 使用后端真实配置；另加 `--synthetic` 才启用合成传输。跨目录验收时显式设置 ZIWEI_AUDIT_QUOTES_PATH 指向校验过的本地逐字条目，并用 PYTHON_EXE、BROWSER_EXECUTABLE 和 PLAYWRIGHT_MODULE 指定运行时。两次最终浏览器验收记录标识分别为 ziwei-reading-E0B1KA 和 ziwei-reading-xMppgv。临时账号和测试数据库均位于仓库外，未随 Draft PR 提交。

## 相对指定 main 的文件清单

共 49 项。A 为新增，M 为修改。

```text
M	.env.example
M	.gitattributes
A	backend/data/ziwei/classics-upstream-audit.json
A	backend/data/ziwei/quanshu-1963110.wiki
A	backend/data/ziwei/quanshu-2268626.wiki
A	backend/data/ziwei/quanshu-7913704.wiki
A	backend/scripts/audit_ziwei_classics.py
A	backend/scripts/check_ziwei_deepseek.py
A	backend/scripts/prepare_ziwei_dataset.py
M	backend/start_local.py
A	backend/tests/features/test_ziwei_dataset_local.py
A	backend/tests/features/test_ziwei_dataset.py
A	backend/tests/features/test_ziwei_knowledge_rules.py
A	backend/tests/features/test_ziwei_reading.py
M	backend/zhouyi/api/routes/__init__.py
A	backend/zhouyi/api/routes/ziwei_interpretation.py
M	backend/zhouyi/engines/ziwei/engine.py
A	backend/zhouyi/features/ziwei_ai/__init__.py
A	backend/zhouyi/features/ziwei_ai/context.py
A	backend/zhouyi/features/ziwei_ai/models.py
A	backend/zhouyi/features/ziwei_ai/provider.py
A	backend/zhouyi/features/ziwei_ai/readings.py
A	backend/zhouyi/features/ziwei_ai/report.py
A	backend/zhouyi/features/ziwei_dataset_policy.py
A	backend/zhouyi/features/ziwei_dataset.py
A	backend/zhouyi/features/ziwei_knowledge.py
A	backend/zhouyi/features/ziwei_rules.py
M	backend/zhouyi/foundation/database.py
A	docs/ziwei-interpretation-architecture.md
A	docs/ziwei-interpretation-data-contract.md
A	docs/ziwei-interpretation-deepseek.md
A	docs/ziwei-interpretation-knowledge-base.md
A	docs/ziwei-interpretation-license-notes.md
A	docs/ziwei-interpretation-operations.md
A	docs/ziwei-interpretation-test-report.md
A	frontend/scripts/test-ziwei-reading-e2e.mjs
M	frontend/scripts/test-ziwei-ui.mjs
A	frontend/scripts/ziwei_e2e_transport.py
A	frontend/src/api/interpretation.ts
A	frontend/src/components/ziwei/ReadingPanels.tsx
M	frontend/src/components/ziwei/source.css
M	frontend/src/components/ziwei/source/ChartBoard.tsx
M	frontend/src/components/ziwei/source/InsightPanel.tsx
M	frontend/src/components/ziwei/SourceResult.tsx
A	frontend/src/components/ziwei/useReading.ts
M	frontend/src/components/ziwei/ZiweiWorkspace.tsx
M	README.md
M	services/ziwei/lib/ziwei/patterns.ts
A	services/ziwei/scripts/regression/patterns-sihua-bonus.test.ts
```
