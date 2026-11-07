# 未知出生时间：原生子时假设

整改基线7da8c2a9c71fe4aa4291307f6cdd303b89792645，原开发分支及PR #1，来源固定ff9a1470ebe652e57b9d690f5d01db9a04f47aae。

## 产品与计算契约

- 用户明确勾选“不知道出生时间，按照子时（23:00—01:00）假设排盘”，不是把未知时间当成真实00:00或默认08:00。时、分控件实际disabled；未知状态不显示真太阳时结果，性别仍必须确认。
- 前端请求保存原始日期、历法、闰月、性别、姓名/出生地、流派设置及unknown_time=true、time_assumption=zi-hour。未知时不生成hour/minute，不丢失客户ID。
- 服务严格检查布尔及假设值。未知时间禁止与hour/minute/clockHour/clockMinute/clock_adjust_minutes/utc_offset_minutes/source_birth混用，返回422；合法经度可作为资料携带但不参与计算。此规则是拒绝矛盾请求，不是接受后静默忽略钟表修正。
- 未知时只做历法转换：公历保留同一天，农历（含闰月）转为对应公历日，不按lateZishi改变日期，直接生成原生BirthInfo.hour=0。保留亮度及leapMonth规则，不调用真太阳时或钟表平移，不伪造origInput。
- algorithm.ts、原600组source-differential.test.ts及其他术数算法均未修改；已知时间原路径保持原样。
- 返回source_chart附带unknown_time/time_assumption元数据，完整保存到记录；当前结果与历史SourceResult只在标识匹配时显示“出生时间不详，本命盘按照子时（23:00—01:00）假设排盘。”。已知命盘不显示。
- Workspace新增只读“查看紫微历史记录”入口，按现有API权限和当前客户过滤，列表最多50条，可重新打开保存的来源命盘；缺少来源结构的旧命盘仍提示重新排盘。不是扩展全平台历史管理系统。

## 本轮实际验证

在项目现有Python环境运行；服务目录先设置 `$env:NODE_PATH=(Resolve-Path node_modules).Path`，source-root为精确来源提交的独立归档，不是迁移后目录。

| 命令 | 结果 |
| --- | --- |
| services/ziwei：`node --import tsx unknown-time.test.ts <source-root>` | 160组独立来源完整命盘deepEqual通过（4种公历/农历/闰月日期×2性别×5亮度×4闰月口径）；52项经度/lateZishi不影响日期索引、矛盾配置拒绝、12组已知钟表时间路径独立对比通过 |
| services/ziwei：`node --import tsx source-differential.test.ts <source-root>` | 原600组完整命盘差分仍通过，未修改此脚本逻辑 |
| services/ziwei：`npm run typecheck`、`npm test` | 类型检查（含新增测试）及全部10来源回归通过 |
| services/ziwei：`node --import tsx adapter.test.ts`、`node --import tsx library-api.test.ts` | 27接入边界、160库API断言通过 |
| services/ziwei：`node check-provenance.mjs <source-root>` | 28文件及独立来源指纹通过，只有BirthForm目标哈希更新 |
| frontend：`npm run test:ziwei-ui` | 85项断言通过；保留空/异常性别确认，新增未知表单、无虚构时间保存、历史假设提示与已知不提示的真实SSR验证 |
| frontend：`npm run build` | tsc与Vite完整生产构建通过，520模块 |
| 根：`python -B services/ziwei/integration-test.py` | 49项真实Python→Node→FastAPI断言通过，含未知索引/元数据、原生完整命盘一致及非法请求422 |
| 根：`python -B services/ziwei/records-test.py` | 21项原记录/客户权限断言通过 |
| 根：`python -B services/ziwei/nonregression.py` | 其他11引擎44项契约加注册检查通过 |
| 根：`node services/ziwei/browser-business.cjs` | 真实Edge 8用例94断言通过；未知状态性别拦截、时分禁用、真实排盘/保存/读取、无hour/minute、缺时间档案自动预填/客户ID及原日期保存、关闭后重新打开历史仍提示假设；原公开/私有/客户/梅花流程仍通过 |
| 根：`node services/ziwei/browser-smoke.cjs` | 原浏览器2用例10断言通过 |

独立对比直接导入来源algorithm.ts和lunar-solar.ts，用对应日期、性别、hour=0生成期望值，再比较去掉目标扩展metadata和detectedPatterns后的完整命盘，并非迁移函数自比。无 origInput 的断言保证未伪造钟表。测试最初误将1990年实际存在的闰五月列为非法fixture，改为2024无闰二月后全部通过，没有修改历法规则迁就测试。

浏览器使用随机临时凭据、隔离SQLite、独立服务端口；result.json、截图在脚本输出的临时证据目录，不提交用户数据/数据库/日志/内部凭据。

## 文件清单

- frontend/src/components/ziwei/source/BirthForm.tsx
- frontend/src/components/ziwei/ZiweiWorkspace.tsx
- frontend/src/components/ziwei/persistence.ts
- frontend/src/components/ziwei/SourceResult.tsx
- frontend/scripts/test-ziwei-ui.mjs
- services/ziwei/server.ts
- services/ziwei/unknown-time.test.ts
- services/ziwei/integration-test.py
- services/ziwei/browser-business.cjs
- services/ziwei/tsconfig.json
- services/ziwei/README.md
- docs/ziwei-source-manifest.json
- docs/ziwei-feature-coverage.md
- docs/ziwei-frontend-adaptations.md
- docs/ziwei-test-results.md
- docs/ziwei-unknown-time.md

## 边界

这是假设命盘，不表示已确定真实时辰；不做自动校时。未知时拒绝钟表修正和时区字段，不能与海外时钟修正组合。高级运限、DST产品入口及未迁移内容保持覆盖矩阵原状态。现有4项high依赖告警、Starlette/httpx弃用及上一轮已记录的测试进程归属不确定性未擅自处理。统一启动器未改，本轮未重复Windows Ctrl+C测试，前轮实际OS信号证据仍见ziwei-final-acceptance.md。仅更新开发分支和PR，不合并main、不部署。


## 最终UI收尾：晚子时选择器

基线c0d51c4371bfbd727e6676b8590fe9bebcee81e3。Workspace通过BirthForm既有onFormSave同步unknownTime，未知时间禁用晚子时选择器，并显示“未知出生时间按照子时假设排盘，不应用晚子时日期偏移。”。不会重置lateZishi，切回已知时间恢复原值和交互；客户档案初始未知时间同样禁用。school_config数据结构不变。BirthForm、Node服务及algorithm.ts均无需修改。

本轮实际命令与结果：

- frontend：`npm run test:ziwei-ui`，86断言通过；`npm run build`，TypeScript检查与520模块生产构建通过。
- 根：`node services/ziwei/browser-business.cjs`，真实Edge8用例105断言通过。已知可用、未知禁用及提示、反复切换后保留current-day并恢复可用、未知hour=0排盘和保存成功，历史提示及原业务流程继续通过。证据位于脚本输出的临时目录，不提交凭据或数据库。首轮新增定位器使用过严的exact标签匹配超时，修正为既有标签定位后重跑通过，无算法改动。
- services/ziwei：原`node --import tsx source-differential.test.ts <source-root>`，600组独立来源差分通过；`node --import tsx unknown-time.test.ts <source-root>`，160组独立未知时间完整命盘对比及52项检查通过。运行前依原文设置NODE_PATH。

本轮仅4文件：frontend/src/components/ziwei/ZiweiWorkspace.tsx、frontend/scripts/test-ziwei-ui.mjs、services/ziwei/browser-business.cjs、本文档。现有依赖告警等边界不变。不合并main、不部署，PR保持Draft。
