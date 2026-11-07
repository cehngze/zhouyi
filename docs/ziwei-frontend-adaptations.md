# 紫微前端迁移适配与验证

来源：`cehngze/ziwei-doushu`，提交 `ff9a1470ebe652e57b9d690f5d01db9a04f47aae`。来源 MIT 许可保存在 `frontend/src/components/ziwei/source/LICENSE`。

## 组件与边界

复用 BirthForm、ChartBoard、PalaceCell、TimeNav、InsightPanel 和 types/constants/cities。必要修改为内部 import 路径适配、使用周易局部主题，以及 BirthForm 增加 calendarType 属性。未迁移 Next.js 网站、全站主题、商业断语、AI 接口或课程引文。InsightPanel 本身是公开 MIT 界面，不应与私有断语混为一谈；保留公开组件并挂载所选宫位，禁用未开放的 `/api/interpret` 发送入口，明确显示不可用说明，不发生对应网络请求。

新 ZiweiWorkspace 通过原 `castEngine` 公共 API 请求后端，保留认证拦截器和原导航。提交 year/month/day、原始钟表 hour/minute、gender、可选经度以及历法、闰月、亮度/晚子时/闰月规则；不使用来源 Demo 的简化时辰预览作为实际计算输入。服务负责统一时间校正及排盘。日期合法性分工：公历表单保持原校验，农历允许一至三十日，具体月份天数与闰月合法性由后端来源历法转换验证。

新 SourceResult 只展示来源结构 source_chart；缺失该结构的旧简化记录提示重新排盘，不静默解释或补算。旧 ZiweiResultView 的简化图表已替换为新结构适配入口。

新增 clsx 2.1.1、Tailwind 3.4.19（样式构建工具）。Tailwind 只扫描迁移组件，关闭 preflight，所有 utility 选择器限定于 `.ziwei-source`。原全站布局和 CSS reset 不变。`npm run ziwei:styles` 可以重新生成已提交的局部样式。

## 既有类型诊断的最小修复

解除 TypeScript 6 的 baseUrl 弃用诊断后，完整类型检查暴露了以下已有问题。为完成规定构建，只做局部类型及正确空值处理，没有重写其他术数算法：

| 文件 | 原问题与必要修复 |
| --- | --- |
| tsconfig.app.json | 加入 ignoreDeprecations=6.0，保持原路径别名 |
| src/admin.tsx | 课程类型非空检查后，payload 显式保留已窄化的 course_type；parts 使用已存在的 MediaCourse 数据类型。解决两处 API 调用诊断 |
| src/App.tsx | 使用 React.ReactElement 替换不再提供的全局 JSX.Element 名称 |
| src/components/bazi/BaziResultView.tsx | TabKey 联合补上组件已经展示和处理的 life；不改变计算及页面行为，解决两处诊断 |
| src/types/engine.ts | 为 CastResult 声明已有保存逻辑使用的可选 analysis 字段 |
| src/components/common/CastPanel.tsx | 明确 report 经 unknown 转为记录数据字典；不更改保存内容 |
| src/pages/UserCenterPage.tsx | setUser 改从已经提供此 setter 的 Zustand store 获取；原 useAuth 返回值没有该成员 |
| src/store/appStore.ts | 保存已判空的帖子详情快照，再读取 id，避免重复 get() 无法保持窄化及潜在空值 |

## 已执行验证

在 frontend 目录：

```powershell
npm run ziwei:styles
npm run test:ziwei-ui
npm run build
```

- `npm run build` 完整通过：包含 `tsc -b` 和 Vite 生产打包，518 个模块。不是绕过类型检查的单独打包结果。
- `npm run test:ziwei-ui` 通过：6 个实际 React SSR 渲染用例、17 个断言，经 Vite 加载真实 TSX 和 import。覆盖空表单、预填出生信息、有效农历二月三十、旧记录明确提示、工作区的历法/晚子时/闰月规则入口，以及公开 InsightPanel 的未提供 AI 服务说明和禁用状态。
- SSR 不等于浏览器点击或端到端验证；真实浏览器流程应单独报告，不将上述用例计为完整交互测试。
- Vite 仍提示未来原生配置加载器不支持当前 __dirname 写法；本轮不做无关配置重构。

## 依赖安全检查

2026-11-07 执行只读 `npm audit --json`，返回 4 个 high：axios、follow-redirects、source-map-js、vite。退出码 1 表示报告了漏洞，而不是审计请求失败。沙箱首次请求因 DNS 限制失败，在正常权限流程下于沙箱外查询成功。未执行 audit fix 或升级操作。

这些包在迁移前锁文件已存在；应将报告交由单独的依赖安全升级任务处理。此结论只说明包及版本是否来自既有基线，不代表漏洞不可利用，也不代表本版本已适合生产部署。

本轮没有为渲染验证引入大型测试框架；SSR 使用项目已有 React、ReactDOM 和 Vite。

## 记录保存和客户关联整改

紫微专用工作区复用已有 `useAppStore.saveRecordAction` 和 `/api/v1/records`，不增加平行记录接口。排盘成功时同时冻结本次 input_data 和 customer_id，保存完整 result_data（包含来源 source_chart）、analysis_data、report_data，以及用户明确选择的 is_public。匿名状态显示登录提示并禁用保存，保存成功后禁用重复提交；公开云案例默认不选中，并明确提示出生资料和命盘将被分享。

从档案进入时读取现有 profiles API，预填姓名、公历年月日、钟表时分、中文/英文性别和出生地点原文，午夜 00:00 保持零值。只有能唯一匹配来源城市表时才预填经度；未知或有歧义的地点不猜测坐标。档案读取失败时阻止排盘，不以默认空档案继续关联。异步读取采用取消标记；客户切换清理命盘/结果并使在途请求失效，避免慢响应跨档案串盘。既有其他术数的记录保存流程不变。

相应前端检查扩展为 **6 个 SSR 渲染用例 + 3 个档案/保存逻辑用例，38 个断言**，覆盖客户午夜和性别/地点预填、未知地点不生成经度、source_chart 完整保存、原始历法/流派输入快照、客户关联、公开/私有标记及缺失来源结构拒绝。实际浏览器登录、保存及云案例展示由端到端检查另行记录，不能将纯逻辑断言称为网络持久化验证。


## 最终验收前性别确认修复

BirthFormState允许空性别，仅表单状态可为空；原生命盘BirthInfo及核心算法类型未改。档案只将男/male、女/female映射为已知性别，其他值保留未确认。独立入口也无隐式默认，使用原有男女按钮点选即可继续。表单禁用提交、handleSubmit及Workspace提交前校验，防止Enter/程序触发绕过；已知档案正常预填。来源BirthForm为界面适配，manifest仅更新目标哈希，来源哈希未变。验收见[最终小范围整改](ziwei-final-acceptance.md)。


## 未知时间子时假设

保留来源unknownTime→原生hour索引0规则。BirthForm明确禁用钟表下拉并显示假设，不再显示假真太阳时结果；Workspace以unknown_time/time_assumption提交且不发送hour/minute。来源算法文件不改；仅界面BirthForm目标指纹更新。SourceResult按source_chart持久化标识显示假设，Workspace增加只读紫微历史查看入口，缺少来源结构的旧记录仍提示重排。详见ziwei-unknown-time.md。
