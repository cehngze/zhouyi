# 紫微斗数内部计算服务

源码：cehngze/ziwei-doushu，提交 ff9a1470ebe652e57b9d690f5d01db9a04f47aae。源码许可证见 SOURCE-LICENSE（MIT）。核心源码保留原样；patterns.ts 仅去掉 Next.js 专属 server-only 标记。没有迁移非商业授权课程资料、私有断语库或 AI 服务。

Windows推荐统一启动：先激活项目Python环境，在本目录运行 `npm ci` 安装依赖；回到仓库根目录执行 `python backend/start_local.py`。启动器检查解释器、依赖和两个端口，自动生成只在父子进程环境中的随机强凭据，先等待Node鉴权健康检查，再等待FastAPI健康检查。所有服务仅监听环回地址；任一子服务异常或正常Ctrl+C时，只清理本次启动的子进程。不会停止、复用或接管已有占用端口服务。

可指定 `--port 8000 --ziwei-port 8766`；`--check-only`仅检查不启动。原 `python backend/start_server.py --port 9000` 和激活环境后的 `backend/start.bat` 现在也转入统一受控启动。当前Python解释器由激活环境决定，不再硬编码原机器myenv位置。API-only调试仍可使用原uvicorn命令，但未另启动Node时紫微计算明确503，其他模块保持可用。

仅高级调试需要手动双终端：生成至少32字符随机值，给两个终端相同 `ZIWEI_INTERNAL_TOKEN` 环境变量，再分别 `npm start` 和启动API，手工管理生命周期，不输出或提交凭据。端口可用 `ZIWEI_PORT` 同步设置。不要将内部端口反向代理到公网。缺凭据服务拒绝启动，Python也明确拒绝计算，不回退。

`python -B services/ziwei/launcher-test.py` 从仓库根目录验证正常生命周期、占用端口保留、真实API启动失败清理及注入KeyboardInterrupt异常清理。另运行 `python -B services/ziwei/windows-console-test.py`，在独立真实Windows控制台中发送OS级CTRL_C_EVENT并验证排盘、子进程退出和端口释放；不是异常注入，也不等于人工键盘/Windows Terminal关闭测试。强制杀死启动器、断电或系统崩溃不保证执行finally，不作此承诺。

从仓库根目录运行 `python -B services/ziwei/integration-test.py`：测试自动生成仅进程内的随机凭据、启动随机端口服务、使用内存SQLite，完成真实Python适配/FastAPI端点、错误状态、认证与并发流派隔离断言，并在finally停止它自己启动的服务。

`npm test` 执行来源十个回归脚本；`npm run typecheck` 验证服务 TypeScript。服务不启动 Next.js。Python 只通过固定环回 URL 调用已运行服务，不逐次派生 Node 进程；连接或计算失败会显式报错，不回退旧算法。

原生库API可直接从 `lib/ziwei/sihua.ts`、`yunxian-context.ts`、`shier-shen.ts` 导入。运行 `node --import tsx library-api.test.ts` 查看实际调用示例并验证160项断言；运行 `node --import tsx adapter.test.ts` 验证27项接入边界。高级运限库可调用不等于完整高级运限GUI已经迁移。

POST /chart，Content-Type application/json，最多16KiB。输入 year/month/day、hour(钟表0–23)、minute、gender，支持calendar_type=solar/lunar、is_leap_month、longitude。也接受明确的source_birth原生BirthInfo，其hour为地支0–11，日期必须已修正。返回来源完整ZiweiChart，并扩展detectedPatterns作为来源格局识别结果。

school_config仅支持来源公开实现中可验证的brightnessSchool、leapMonth、lateZishi。其他配置不同于来源默认值时拒绝，不伪造不存在的school-patches功能。钟表预处理复用来源true-solar-time/lunar-solar；不自动猜测夏令时，原始钟表应由用户确认是否已转换成标准时间。明确设置clock_adjust_minutes（整数、绝对值不超过180）可调用来源clock-adjust平移，跨日必须手动确认原始日期而不是自动猜测；utc_offset_minutes可指定出生地标准时区分钟偏移。

来源含全局亮度状态，服务的设置、同步计算、finally恢复之间没有await，避免并发请求的流派污染。请求和响应不写出生信息日志。模式识别保留来源规则，不表示断语已作专业审定。


未知出生时间：请求使用 `unknown_time: true, time_assumption: "zi-hour"`，必须省略hour/minute/clockHour/clockMinute/clock_adjust_minutes/utc_offset_minutes及source_birth；矛盾字段直接拒绝，不静默把钟表当0。经度可保留合法范围资料，但不参与未知时辰计算。原始日期只作正常历法转换，不作lateZishi日期偏移，直接生成BirthInfo.hour=0。响应附unknown_time/time_assumption，且无虚构origInput。已知时间路径不变；unknown_time为非布尔、假设值不合法或只有假设而无true均拒绝。

在服务目录设置NODE_PATH后执行 `node --import tsx unknown-time.test.ts <source-root>`，独立对照来源generateChart(hour:0)，不是迁移算法自比；原source-differential.test.ts的600组逻辑不改。详细契约与测试见docs/ziwei-unknown-time.md。
