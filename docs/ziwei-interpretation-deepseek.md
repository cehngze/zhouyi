# DeepSeek 接入

后端复用 httpx，不新增模型 SDK。官方 Chat Completions 支持 `POST /chat/completions` 与流式输出，`GET /models` 查询当前账号的模型列表。2026-11-25 核对的官方示例模型为 `deepseek-flash`，模型可通过环境变量切换。[接口文档](https://api-docs.deepseek.com/api/create-chat-completion/) · [模型列表](https://api-docs.deepseek.com/api/list-models/) · [官方接入示例](https://api-docs.deepseek.com/)

在项目根目录的本地 `.env` 或启动 Python 的进程环境配置 `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL=https://api.deepseek.com` 和 `DEEPSEEK_MODEL=deepseek-flash`。示例文件只保留空密钥。不要在前端环境文件或 Vite 变量中填入凭据。

提问按主题选择相关宫位、主星和四化，最多取三条规则、三条古籍，每条古籍最多 340 字。十三维内部预览正文不会出站，传入主题可见段数和来源状态。出生姓名、联系方式和地址不进入命盘上下文。用户主动输入的问题和最近六条成功消息会随请求发送给 DeepSeek。每条历史消息最多 850 字，每个问题最多 1,200 字，模型回答上限 1,400 tokens。

每个用户每分钟至多发起 12 次请求。会话通过数据库租约串行写入，同一命盘、模型、提示词版本和完整上下文相同的请求可复用已经完成的回答。客户端接收 `delta`、`done` 或 `error` 三种事件。仅 `done` 表示已持久化成功。回答中的显式古籍引文按整行核验检索编号和书名，核验通过后才增量发送。语义上的错引仍需人工判断。

后端连接超时 8 秒，读取超时 35 秒，本轮总时限 90 秒。特定上游瞬时失败在输出正文前重试一次。缺密钥返回 HTTP 503，限频返回 429，上游余额不足以流内错误呈现。上游原始错误正文和认证头不会回传。收费以供应商账单为准；无上游用量数据时没有可验证的 token 总数。

测试有两种证据。测试用 HTTP 传输覆盖分片、额度异常、重试和断流；真实供应商验收须在后端有有效凭据时从工作台发送首问、追问两次并重新打开会话。方法与本次结果见[测试报告](ziwei-interpretation-test-report.md)。
