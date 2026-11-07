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
