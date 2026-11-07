# 紫微迁移测试证据（2026-11-07）

来源提交：`ff9a1470ebe652e57b9d690f5d01db9a04f47aae`。以下为实际执行结果，不代表专业术数规则已经获得独立学术审定。

| 命令（从仓库根目录，除特别注明） | 实际结果 |
| --- | --- |
| `cd services/ziwei; npm test` | 来源10个回归脚本全部通过。含768个命盘×7类完整性规则、1930–1995年24106天DST差分（5802天夏令时）、36组边界区间、11个样例时辰、立春年/月柱10项，以及日期存在性、红鸾天喜、时辰索引、双四化同宫等原有断言 |
| `cd services/ziwei; npm run typecheck` | 通过；服务使用锁定TypeScript 5.9.3，不改原生算法 |
| `cd services/ziwei; node --import tsx adapter.test.ts` | 27项断言通过：闰日跨月/晚子规则、农历闰月、真钟表平移、原生地支索引/无效日期、流派状态恢复、不支持配置拒绝 |
| `cd services/ziwei; node --import tsx library-api.test.ts` | 160项真实库API断言通过：10年干×两性别博士十二神、12地支将前/岁前十二神排列、每个大限首尾年龄/流年定位及十年区间、流年/流月/流日/流时四化的结构和天干范围 |
| `cd services/ziwei; node --import tsx source-differential.test.ts <source-root>` | 600组来源原始模块/新适配器完整命盘deepEqual通过。5年份×3时辰×2性别×5亮度流派×4闰月口径；额外格局字段单独检查数组，不伪称原模块原本输出该字段 |
| `python -B services/ziwei/integration-test.py` | 39项断言通过。自动启动随机端口真实Node进程，随机内部凭据、内存SQLite，验证Python→Node→FastAPI、12宫14主星、匿名权限不提升、422无效输入、401内部认证、token错配映射503、20个并发流派请求逐一与串行结果一致、断连503且无旧算法回退 |
| `python -B services/ziwei/nonregression.py` | 11个其他引擎实际完成cast/analyze/interpret/render_chart：周易、八字、奇门、数字、姓名、面相手相、风水、六爻、大六壬、小六壬、梅花。44项返回契约断言和12引擎注册数量断言通过；不等于这些算法所有业务场景已穷举 |

`<source-root>` 指从GitHub精确提交下载的、未修改算法的来源归档根目录，不是迁移后的服务目录。在Windows PowerShell先进入服务目录执行 `$env:NODE_PATH=(Resolve-Path node_modules).Path`，让来源模块解析相同锁定第三方依赖，再执行独立差分命令。差分脚本实际动态导入来源归档中的algorithm.ts，而非把迁移函数与它自身比较。源码来源/迁移后SHA256的独立检查见 `check-provenance.mjs` 和迁移清单。

旧 `backend/tests/verify_ziwei_engine.py` 导入已废弃简化算法函数，已改为转入真实内部服务集成测试，不再保留旧算法断言或fallback。除该专属测试外，不删除其他引擎测试。

本机Python 3.11.15，Node 24.19.0，npm 11.17.0。未升级现有Python环境。集成测试首次在受限沙箱中遇到本地环回连接限制，改为在正常审批的沙箱外运行后通过。FastAPI TestClient提示现有Starlette/httpx组合弃用警告，未为消除警告升级依赖。

安全：服务仅环回监听，必须共享至少32字符的ZIWEI_INTERNAL_TOKEN；脚本动态生成凭据且不打印。请求体16KiB、请求/响应超时10秒、Python响应限2MiB、固定loopback URL不使用系统代理。其他非默认但来源未公开实现的流派设置返回错误，不静默忽略。测试使用内存SQLite；不读取或迁移用户运行数据。

## 前端与最终浏览器验证

| 命令 | 实际结果 |
| --- | --- |
| `cd frontend; npm run ziwei:styles` | 通过，局部 Tailwind 样式生成，关闭 preflight，不重置全站 |
| `cd frontend; npm run test:ziwei-ui` | 6个实际React SSR用例、17项断言通过，含公开InsightPanel禁用未提供AI服务、农历二月三十输入 |
| `cd frontend; npm run build` | 完整通过，包括 TypeScript 类型检查和 Vite 519模块生产构建 |
| `node services/ziwei/check-provenance.mjs <source-root>` | 27份来源/迁移文件的SHA256核验通过；21份字节未变，6份必要适配（patterns与5个公开前端组件） |
| `node services/ziwei/browser-smoke.cjs`（按迁移说明设置外部Playwright、Edge与Python） | 真实headless Edge，2个端到端用例、10项实际断言通过。落地页→导航→紫微→公历/农历二月三十→Vite代理→FastAPI→已认证Node→12宫；点击夫妻宫详情；两项computedStyle确认局部Tailwind确实生效；0 pageerror、0次未开放/api/interpret请求 |

浏览器脚本使用18766/18000/15173独立端口、系统临时测试数据库和上传目录、进程内随机凭据，并在finally停止自建进程。截图及result.json在脚本输出的临时目录，不提交机器路径、凭据或数据库。

前端仍有4项high依赖审计结果，均来自迁移前已锁定版本（axios、follow-redirects、source-map-js、vite），见前端适配报告；未用升级、忽略诊断或声称无风险来掩盖。生产负载、长期稳定性、全部平台和全量术数准确性不在本次候选版本测试声明中。
