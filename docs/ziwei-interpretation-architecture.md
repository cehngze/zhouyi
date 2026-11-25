# 紫微智能解读 MVP

## 第二阶段本地分析

保存命盘后，工作台提供十二宫结构与生年四化事实。每宫列出宫干支、星曜类别、亮度、命身宫标记、三方四正、大限和关联格局。星曜同宫关系仅描述位置事实。GET /api/v1/ziwei/interpretation/records/{id}/palaces/{branch}/evidence 根据实际宫星、四化及格局名称检索已核底本，以 keyword_match 标识词项关联。

GET /api/v1/ziwei/interpretation/ai-status 只返回 configured 布尔值。未配置时显示说明并禁用提问，点击命盘宫位进入本地分析。现有模型客户端保留。

报告快照补入十二宫结构、生年四化、生成时间及实际检索到的原文。无成功 AI 回答时只保留相应状态说明。


工作台使用 FastAPI 的 `/api/v1/ziwei/interpretation`。登录、JWT 和命盘记录沿用原系统。保存后的命盘记录 ID 贯穿查询、规则分析、会话和报告。计算继续由本地 Node 服务执行，默认 QS；解读数据的 XD2/split 单独注明。

| 操作 | 读取 | 产物 |
|---|---|---|
| 排盘、保存 | 原生 TS、出生资料 | 命盘快照、原始输入、归属用户 |
| 基础解读 | 最终排盘日期、地支时辰、性别 | 按出生键读取的 13 维段落、隔离原因、来源和许可 |
| 格局 | 原生图、四化和规则版本 | 条件、星宫事实、加分及破格依据 |
| 古籍 | 带出处的 SQLite 知识索引 | 原文、章节、来源 ID、检索日志 |
| AI 追问 | 相关宫星、规则、古籍和近期会话 | DeepSeek SSE、消息状态、来源、用量 |
| 报告 | 同一命盘、过滤后的基础解读、可选会话 | Markdown、实际命盘快照及版本 |

旧记录可能由通用保存接口写入。解读路由按已保存输入重新调用原生服务并核对原命盘的排盘日、时辰与性别。旧数据无法复算时接口明确返回错误。历史报告保存生成当时的命盘和 Markdown，重新打开时无需重新生成。

## HTTP 接口

下表路径均接在工作台前缀之后。私有资源按记录归属授权，外部用户和不存在的记录统一返回 404。

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/records/{id}/dimensions`、`/records/{id}/rules` | 读十三维、规则 |
| GET | `/knowledge?q=官禄宫&star=紫微` | 检索，支持 limit、star、palace、pattern |
| GET | `/knowledge/{source_id}` | 读古籍上下文 |
| POST / GET | `/records/{id}/sessions` | 创建或列出会话 |
| GET / PATCH | `/sessions/{id}` | 打开或结束会话 |
| POST | `/sessions/{id}/messages` | 提交 question 并接收 SSE |
| POST / GET | `/records/{id}/reports` | 生成或列出报告，可提交 session_id |
| GET | `/reports/{id}` | 读取已保存的报告及版本 |

## 持久化和一致性

既有数据库初始化以 SQLAlchemy 的 create_all 增量创建四张表。会话、消息、报告随所属命盘删除而级联清理。成功、失败与中断分别记录，只有完整回答进入后续提示词和报告。消息保存本轮用量；缓存答复记录本次实际消耗为零。独立 SQLite 年度索引与古籍索引存放于业务数据库之外。

资料处理边界、检索实现和复现入口见 [数据合同](ziwei-interpretation-data-contract.md)、[知识库](ziwei-interpretation-knowledge-base.md)、[模型接入](ziwei-interpretation-deepseek.md)和[运行手册](ziwei-interpretation-operations.md)。
