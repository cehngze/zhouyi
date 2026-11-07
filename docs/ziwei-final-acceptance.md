# 最终验收前小范围整改

基线：5a3cfff1a2032caa31a7dbe29237082cbd2ecbec；分支 feature/ziwei-source-replacement；来源仍为 ff9a1470ebe652e57b9d690f5d01db9a04f47aae。

## 性别确认

档案仅接受男/male、女/female；空、null、undefined、其他异常值映射为空字符串。表单无默认男或女，未知时两按钮均未选中并提示确认、禁止提交；原表单提交处理和Workspace再校验，直接触发表单也不会请求排盘。已知性别正常预填，独立入口点选原有男女按钮即可操作。没有更改算法及BirthInfo算法输入类型。

## Windows真实控制台证据

命令：在仓库根目录用项目Python执行 `python -B services/ziwei/windows-console-test.py`。不需要预先运行服务，不要把真实凭据放入命令。

测试通过CREATE_NEW_CONSOLE创建独立Win32控制台，在其中启动未修改的统一启动器 `backend/start_local.py`；不是patch信号/异常、没有使用shutdown-after。用GenerateConsoleCtrlEvent(CTRL_C_EVENT=0)向专属控制台广播实际Ctrl+C事件，控制器仅通过自己的Win32 handler留存事件；launcher及其Node/API接收真实OS信号。此控制台隔离于开发者其他控制台，清理仅按确切自建进程句柄。

本机实际PASS证据：launcher PID 24204，Node 11824，Python API 20104，API端口56553，Node端口56554。API /health 返回running；launcher在启动API前已通过Node带认证健康检查，外部无认证请求返回401；真实POST /api/v1/engines/ziwei/cast返回12宫。控制器记录事件0，启动器退出码0；两个自建进程句柄均signaled；两个端口使用SO_EXCLUSIVEADDRUSE重新绑定成功。

脚本输出隔离临时目录，其中result.json、controller.log、services.log为本次本机原始证据，不提交日志、数据库或内部令牌。第一次夹具请求漏engine_id返回422，修正请求后重新完整运行通过；不是把失败结果当作成功。内部令牌仍由真实launcher自行生成，不注入已知值，也不读取或打印。

边界：自动产生的是实际Win32 Ctrl+C事件，并非人工物理按键；未覆盖Windows Terminal/ConPTY、关闭窗口、OS强杀、断电和系统崩溃。上一轮PIPE测试可能遗留但无法确切归属的进程仍未擅自终止，本次新测试不复用或接管它们。

## 本轮复验命令与结果

| 位置/命令 | 结果 |
| --- | --- |
| frontend：`npm run test:ziwei-ui` | 71断言；新增5类空/异常、4类正常性别映射与SSR校验，含独立入口未确认禁用 |
| frontend：`npm run build` | tsc与Vite生产构建通过，520模块 |
| 根：`node services/ziwei/browser-business.cjs` | 真实Edge 7用例71断言；空/异常档案无默认选中，按钮禁用，直接requestSubmit也无cast请求；选择后实际成功排盘，正常男/女预填成功；原记录/云案例/梅花保存仍通过 |
| 根：`node services/ziwei/browser-smoke.cjs` | 原浏览器2用例10断言，改为明确点选性别后提交，通过 |
| 根：`python -B services/ziwei/windows-console-test.py` | 真实Win32控制台信号、健康、排盘、进程退出、端口释放通过 |
| 根：`python -B services/ziwei/integration-test.py` | Python/Node/FastAPI 39断言通过 |
| 根：`python -B services/ziwei/records-test.py` | 记录API21断言通过 |
| 根：`python -B services/ziwei/nonregression.py` | 其他11引擎44项契约及注册数量通过 |
| services/ziwei：`npm run typecheck`、`npm test` | 类型检查及10个来源回归脚本通过 |
| services/ziwei：`node --import tsx source-differential.test.ts <source-root>` | 600组独立来源完整命盘对比 |
| services/ziwei：`node --import tsx adapter.test.ts`、`node --import tsx library-api.test.ts` | 接入边界27、库API160断言 |
| services/ziwei：`node check-provenance.mjs <source-root>` | 28来源文件指纹验证；仅更新BirthForm目标哈希，算法及来源指纹保持不变 |

浏览器依赖位置、Python环境、独立来源归档准备见原迁移说明及测试报告；脚本使用随机临时凭据和隔离数据库，不依赖实际用户环境。Node来源差分先在服务目录设置 `$env:NODE_PATH=(Resolve-Path node_modules).Path`。

现有4项high依赖告警和Starlette/httpx弃用提示仍保留，没有升级依赖。高级功能覆盖不变，以ziwei-feature-coverage.md为准。本轮不合并main、不部署，保留Gitee origin。

## 修改文件清单

- frontend/src/components/ziwei/persistence.ts
- frontend/src/components/ziwei/ZiweiWorkspace.tsx
- frontend/src/components/ziwei/source/BirthForm.tsx
- frontend/scripts/test-ziwei-ui.mjs
- services/ziwei/browser-business.cjs
- services/ziwei/browser-smoke.cjs
- services/ziwei/windows-console-test.py
- services/ziwei/README.md
- docs/ziwei-source-manifest.json
- docs/ziwei-frontend-adaptations.md
- docs/ziwei-test-results.md
- docs/ziwei-final-acceptance.md
