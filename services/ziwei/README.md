# 紫微斗数内部计算服务

源码：cehngze/ziwei-doushu，提交 ff9a1470ebe652e57b9d690f5d01db9a04f47aae。源码许可证见 SOURCE-LICENSE（MIT）。核心源码保留原样；patterns.ts 仅去掉 Next.js 专属 server-only 标记。没有迁移非商业授权课程资料、私有断语库或 AI 服务。

Windows，在此目录运行 `npm ci`。在本机生成至少32字符的随机内部凭据，使用两个终端进程的 `ZIWEI_INTERNAL_TOKEN` 环境变量设置相同值（不要输出或提交该值），再运行 `npm start`。保持该终端运行，再在同样持有凭据的第二终端正常启动 Python 后端。服务只监听 127.0.0.1:8766；可用进程环境变量 ZIWEI_PORT 改端口，Python 后端使用相同值。不要把此端口反向代理到公网。凭据缺失服务拒绝启动；Python也明确拒绝计算，不回退。

从仓库根目录运行 `python -B services/ziwei/integration-test.py`：测试自动生成仅进程内的随机凭据、启动随机端口服务、使用内存SQLite，完成真实Python适配/FastAPI端点、错误状态、认证与并发流派隔离断言，并在finally停止它自己启动的服务。

`npm test` 执行来源十个回归脚本；`npm run typecheck` 验证服务 TypeScript。服务不启动 Next.js。Python 只通过固定环回 URL 调用已运行服务，不逐次派生 Node 进程；连接或计算失败会显式报错，不回退旧算法。

原生库API可直接从 `lib/ziwei/sihua.ts`、`yunxian-context.ts`、`shier-shen.ts` 导入。运行 `node --import tsx library-api.test.ts` 查看实际调用示例并验证160项断言；运行 `node --import tsx adapter.test.ts` 验证27项接入边界。高级运限库可调用不等于完整高级运限GUI已经迁移。

POST /chart，Content-Type application/json，最多16KiB。输入 year/month/day、hour(钟表0–23)、minute、gender，支持calendar_type=solar/lunar、is_leap_month、longitude。也接受明确的source_birth原生BirthInfo，其hour为地支0–11，日期必须已修正。返回来源完整ZiweiChart，并扩展detectedPatterns作为来源格局识别结果。

school_config仅支持来源公开实现中可验证的brightnessSchool、leapMonth、lateZishi。其他配置不同于来源默认值时拒绝，不伪造不存在的school-patches功能。钟表预处理复用来源true-solar-time/lunar-solar；不自动猜测夏令时，原始钟表应由用户确认是否已转换成标准时间。明确设置clock_adjust_minutes（整数、绝对值不超过180）可调用来源clock-adjust平移，跨日必须手动确认原始日期而不是自动猜测；utc_offset_minutes可指定出生地标准时区分钟偏移。

来源含全局亮度状态，服务的设置、同步计算、finally恢复之间没有await，避免并发请求的流派污染。请求和响应不写出生信息日志。模式识别保留来源规则，不表示断语已作专业审定。
