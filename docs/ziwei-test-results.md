# 紫微迁移测试证据（2026-11-07）

## 整改轮新增验证

- `python -B services/ziwei/records-test.py`：21项真实现有records/profile API断言通过。使用StaticPool内存SQLite及合成档案，保存/回读完整原生source_chart、原始输入、school_config、analysis/report、customer_id与公开状态；本人档案成功、他人/不存在/无名人标签的user0档案拒绝、明确名人库种子成功；跨用户不能查看/取消公开/删除，其他八字保存仍成功。
- `python -B services/ziwei/launcher-test.py`：23项真实生命周期断言通过。正常启动及健康/自动关闭、第三方已占端口仍可接受连接、真实API子进程缺模块失败后本次Node清理、注入KeyboardInterrupt后自有子进程退出和端口释放。测试精确检查实际生成的内部随机token未进入输出。
- KeyboardInterrupt使用测试注入触发与Ctrl+C相同的Python异常清理路径，**不是Windows OS控制台广播信号端到端测试**。强制终止启动器/断电/系统崩溃不保证执行finally。
- 初次launcher测试将子服务日志接入未消费的PIPE导致阻塞，修正为临时文件接日志后通过；早期失败fixture未事先记录全部子PID，不能证明其旧子进程全部清理，未猜测归属或杀死其他服务。本轮成功fixture对确切自建子PID逐一确认退出、两个端口可重新bind。
- 整改全套来源回归复跑发现第一轮typecheck时排除了UI share模块，而一个来源回归需要该模块；已恢复原始share源码并提供纯类型桥。此前结果不能视为删除该依赖后的最终全套PASS；本轮以重新执行的来源10脚本和类型检查为准，具体复跑由主交付汇总。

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
| `cd frontend; npm run test:ziwei-ui` | 9个实际React SSR与持久化用例、38项断言通过，含公开InsightPanel禁用未提供AI服务、农历二月三十输入 |
| `cd frontend; npm run build` | 完整通过，包括 TypeScript 类型检查和 Vite 520模块生产构建 |
| `node services/ziwei/check-provenance.mjs <source-root>` | 28份来源/迁移文件的SHA256核验通过；22份字节未变，6份必要适配（patterns与5个公开前端组件） |
| `node services/ziwei/browser-smoke.cjs`（按迁移说明设置外部Playwright、Edge与Python） | 真实headless Edge，2个端到端用例、10项实际断言通过。落地页→导航→紫微→公历/农历二月三十→Vite代理→FastAPI→已认证Node→12宫；点击夫妻宫详情；两项computedStyle确认局部Tailwind确实生效；0 pageerror、0次未开放/api/interpret请求 |
| [node services/ziwei/browser-business.cjs](../services/ziwei/browser-business.cjs) | 真实浏览器4用例50断言通过：匿名、真实登录/客户预填、公开/私有完整记录与原梅花保存流程，0页面错误，无mock保存 |
| [python -B services/ziwei/records-test.py](../services/ziwei/records-test.py) | 21项真实记录API断言通过，含own/foreign/missing/shared归属、完整数据回读和其他引擎保存 |
| [python -B services/ziwei/launcher-test.py](../services/ziwei/launcher-test.py) | 23项生命周期断言通过；模拟KeyboardInterrupt而非OS级信号，限制见上文 |

浏览器脚本使用18766/18000/15173独立端口、系统临时测试数据库和上传目录、进程内随机凭据，并在finally停止自建进程。截图及result.json在脚本输出的临时目录，不提交机器路径、凭据或数据库。

前端仍有4项high依赖审计结果，均来自迁移前已锁定版本（axios、follow-redirects、source-map-js、vite），见前端适配报告；未用升级、忽略诊断或声称无风险来掩盖。生产负载、长期稳定性、全部平台和全量术数准确性不在本次候选版本测试声明中。

## 整改复跑发现与修复

整改复跑 npm test 时发现原候选遗漏 share.ts：iztro-time-index-boundary 回归仍导入它，导致 ERR_MODULE_NOT_FOUND。前次宣称全部回归通过所依据的是移除该文件之前的运行结果，不能代表最后提交状态。现已恢复来源原样 share.ts，并用纯类型声明桥接 Next 的 BirthFormState 别名及相对导入；没有改写其函数或回归断言。十个回归脚本本身已纳入服务类型检查，恢复后实际 typecheck 和全部十个原回归均通过。share 仅作为回归/库依赖存在，不等于接通了分享产品。最终来源指纹共28文件(22原样、6必要适配)。

## 整改最终集中验收

- 来源10脚本恢复依赖后实际全PASS，服务类型检查包含10脚本的类型依赖闭包；最终独立原归档600组deepEqual PASS，接入边界27与库API160 PASS。Node/Python/FastAPI39、其他11引擎44+注册1均本轮重跑PASS。
- 前端完整build(含tsc)520模块PASS；SSR/persistence 9用例38断言PASS。
- 原始真实浏览器脚本2用例10断言再次PASS。新增真实业务浏览器4用例50动态计数断言PASS：匿名保存禁用、真实注册/登录、首页客户实际导航、00:00/中文性别/地点预填、完整命盘及冻结输入/流派/客户ID真实公开保存、无客户农历二月三十私有保存、公开列表隐私状态、其他梅花实际排盘通过原保存handler成功；0页面错误与0未开放AI调用。没有注入store或mock记录网络。
- 记录API21与统一启动生命周期23断言通过；生命周期的注入KeyboardInterrupt不是OS级控制台信号测试，原失败fixture残留归属的不确定性如上保留。

可复现脚本：[真实业务浏览器](../services/ziwei/browser-business.cjs)、[原始浏览器](../services/ziwei/browser-smoke.cjs)、[记录API](../services/ziwei/records-test.py)、[启动生命周期](../services/ziwei/launcher-test.py)、[独立来源差分](../services/ziwei/source-differential.test.ts)。

功能是否有UI/API/库函数入口及未迁移范围，以[真实功能覆盖矩阵](ziwei-feature-coverage.md)为准。本轮没有修改来源核心算法或重迁旧代码，没有部署或合并main。


## 最终小范围整改复验

后续性别确认和真实Win32 Ctrl+C验证以[最终整改报告](ziwei-final-acceptance.md)为准。前述“OS级信号未验证”是上一轮历史状态，本轮已完成独立真实控制台CTRL_C_EVENT测试；并未宣称人工键盘、窗口关闭或OS强杀均已覆盖。


## 未知时间子时假设恢复

本轮结果见[独立来源对比及端到端报告](ziwei-unknown-time.md)。原600差分脚本和algorithm.ts未改；未知时间另测160组独立完整命盘。前端/历史标识、无虚构钟表字段及实际保存均单独覆盖，不再适用早期“未知时间禁止排盘”的描述。
