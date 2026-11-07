# 紫微迁移真实功能覆盖矩阵

来源固定为 `cehngze/ziwei-doushu@ff9a1470ebe652e57b9d690f5d01db9a04f47aae`；整改基线为目标提交 `9703006cd9f3e895c5e304d4d95bb1b2f8215a3c`。本表区分“文件存在”和“可用产品入口”，不以复用了整个目录作为功能完成证据。本次整改不新增高级算法、AI或阅读器实现。

状态：**UI** 表示已有实际界面入口；**HTTP API only** 表示可经现有排盘请求传参调用但没有对应控件；**库函数 only** 表示只有 TypeScript 开发调用及断言测试，不能称为 HTTP API 或完整交互；**已复制未接入口** 不属于已交付用户能力；**未迁移** 与 **来源未公开/未实现** 分别标明。

| 能力 | 来源证据 | 目标实际状态及入口 | 限制 |
| --- | --- | --- | --- |
| 基础命盘、命身宫、十二宫、十四主星/辅煞、五行局 | algorithm.ts/types.ts | **UI**：术数→紫微，BirthForm→公共cast API→来源ChartBoard/PalaceCell | 不使用旧Python算法；原始钟表时与来源时辰索引分别校验 |
| 未知出生时间子时假设 | 来源BirthForm unknownTime→地支0 | **UI**：勾选后禁用钟表输入、使用hour索引0；记录及历史显示明确假设提示 | 日期不作晚子偏移，农历仍换算；无真实钟表时间，不做真太阳时或钟表平移 |
| 公历、农历与闰月输入 | lunar-solar.ts及来源表单 | **UI**：历法与闰月开关；后端严格验证真实日期 | 农历二月三十不能按公历规则提前拒绝 |
| 晚子规则、闰月口径 | true-solar-time.ts/school-config.ts/algorithm opts | **UI**：独立晚子和闰月选项 | 只声明实际接通规则，不以配置类型存在推定实现 |
| 星曜亮度流派 | setBrightnessSchool/school-data.ts | **UI**：default/QS/XD1/ZZ/XD2 | 每请求同步设置和恢复；并发隔离有断言 |
| 其他流派开关 | school-config.ts | **来源配置声明存在，公开排盘未实现相应可切换机制** | 非默认选项明确拒绝；不重新编造school-patches |
| 真太阳时、国内出生地 | cities.ts/true-solar-time.ts | **UI**：出生地选择传经度；HTTP也可显式传longitude | 未知地点不应猜经度；不是地理定位服务 |
| 海外标准时区 | true-solar-time.ts的utcOffsetMinutes | **HTTP API only**：input_data.utc_offset_minutes | UI没有海外标准时区控件；不是自动IANA历史时区解析 |
| 中国历史夏令时判断 | dst-cn.ts | **库函数 only**：isChinaDST/chinaDSTRange等，来源DST回归保留 | 没有自动DST产品入口；不能称“已经自动修正夏令时” |
| 人工钟表时间修正 | clock-adjust.ts/shiftClock | **HTTP API only**：clock_adjust_minutes | UI没有人工修正控件；跨日要求明确日期，不静默猜测 |
| 本命、大限、流年切换与四化叠加 | ChartBoard/TimeNav | **UI**：来源TimeNav三种视图 | 不把UI三视图宣传成完整七类运限 |
| 流月、流日、流时四化 | sihua.ts | **库函数 only**：getLiuYueSiHua/getLiuRiSiHua/getLiuShiSiHua | 有实际库API断言；没有这些视图的GUI或HTTP专属端点 |
| 小限/童限与运限上下文 | yunxian-context.ts | **库函数 only**：相关年龄/年区间/有效大限函数 | 代码类型包含更多view，不意味着本期全部界面实现 |
| 十二神排列 | shier-shen.ts | **库函数 only**，有实际导出断言 | 暂无专属展示控件 |
| 格局识别 | patterns.ts/detectPatterns | **HTTP API only**：source_chart.detectedPatterns | 有计算结果但没有PatternsCard展示；不是完整格局解读页面 |
| 宫位详情与公开InsightPanel UI | PalaceCell/InsightPanel | **UI**：宫位点击详情及来源面板 | 面板AI发送明确禁用；不假装存在可用AI服务 |
| 私有AI流式解读/完整商业断语 | README开源边界；db-analysis.ts空STAR_DB；InsightPanel的/api/interpret调用 | **来源未公开**，本期不迁移 | 不提供演示假回复、不借旧紫微简化解读填充 |
| 公共记录保存、档案关联、公开案例 | 目标原record/profile/store公共系统 | 本次整改接回目标公共保存/档案流程，实际结果见整改测试报告 | 不是迁移来源网站账户系统；用户权限及数据隔离仍由目标系统负责 |
| 来源古籍阅读器 | app/library、lib/classics | **未迁移** | 不能把来源README列出的阅读能力算作本项目已有功能 |
| 主星百科/知识页 | app/knowledge、lib/seo | **未迁移** | db-analysis断语库空，不能声称有完整内容百科 |
| 合盘页面与辅助知识 | app/heming、heming-knowledge.ts | 辅助文件**已复制未接入口**，合盘页面**未迁移** | 文件保留不等于有合盘产品能力 |
| 来源分享链接辅助函数 | share.ts及类型兼容声明 | **恢复为来源回归依赖，没有产品入口** | 原样share.ts修复iztro-time-index-boundary测试的缺失依赖；没有迁入分享页面，不在运行服务中调用其较早版本时间预处理 |
| 来源历史等网站功能 | history及来源组件 | **未迁移** | 目标采用自己的记录与客户系统，不能宣称来源所有网站功能已迁入 |
| 来源名人时辰样例 | famous.ts与famous-hour-consistency回归 | 文件**已复制用于测试，无独立产品入口** | 目标原有DB名人种子/档案UI是另一套功能，不能视为source famous已接通 |
| 大型样本/解读数据集、NC课程原文 | DATASET-LICENSE/docs/tianji-ziwei | **未迁移** | 不因根MIT代码许可而批量复制另一许可范围资料 |

## 请求字段及库函数调用的区别

例如 HTTP 排盘可提交原始 year/month/day/hour/minute/gender，额外设置 `clock_adjust_minutes`、`utc_offset_minutes`；这些字段没有UI控件，不应从截图推断其已供普通用户操作。服务实际校验范围见 services/ziwei/README.md。

库函数需要在服务目录通过 TypeScript 导入 `lib/ziwei/sihua`、`yunxian-context`、`shier-shen` 或 `dst-cn`，使用 `node --import tsx` 运行。`library-api.test.ts` 和来源回归脚本提供可复现调用实例；它们不是一个新增公开网络服务。

后续每次扩展必须同步更新本表与对应真实测试。仅复制文件、SSR渲染或编译成功，都不能提升为已完成端到端功能。

未知时间接口、独立来源对比与历史展示证据见[子时假设整改报告](ziwei-unknown-time.md)。
