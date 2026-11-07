# 紫微斗数来源迁移候选版本

## 来源和范围

- 主项目基线：`cehngze/zhouyi@91ea80a5f993e6c27eaad8ffe5ef11874c91f94b`。
- 来源：`cehngze/ziwei-doushu@ff9a1470ebe652e57b9d690f5d01db9a04f47aae`，按 GitHub API 确认的提交下载官方 codeload 归档。
- 开发分支：`feature/ziwei-source-replacement`。没有修改或合并 main，没有部署。
- 核心算法保留 TypeScript；`services/ziwei` 常驻本地 Node 服务提供内部计算，FastAPI 原有紫微入口只负责受控调用和统一报告适配。
- 来源 MIT 版权保留于 `services/ziwei/SOURCE-LICENSE` 及前端来源组件目录。没有迁移 `docs/tianji-ziwei` 的非商业授权课程资料，也没有下载发布页的大型数据集。

## 迁移内容

服务保留来源 `lib/ziwei` 中的原生排盘、规则表、历法、真太阳时、四化、格局、十二神和运限辅助文件，以及来源十个回归脚本。服务实际运行的依赖按来源 lock 版本固定为 iztro 2.6.1、lunar-javascript 1.7.7、tsx 4.23.15，服务 TypeScript 5.9.3。

`backend/zhouyi/engines/ziwei/engine.py` 的旧简化排盘实现整体替换，不再作为失败回退。统一引擎ID、认证入口、公共导航和用户系统保留；返回 `result.source_chart` 是来源命盘结构，不把来源子起地支索引硬套进旧模型。

前端迁移来源 BirthForm、ChartBoard、PalaceCell、TimeNav、InsightPanel 以及 types/constants/cities，适配 React/Vite 导入和主题。紫微通过已有 CastPanel 导航进入独立工作区，HTTP 请求继续使用项目公共认证 API。Tailwind 仅生成 `.ziwei-source` 范围的样式，关闭 preflight，不替换全站样式。旧紫微结果视图已替换；没有来源命盘的旧记录会提示重新排盘，禁止使用旧算法补算。

输入保留钟表小时/分钟，由服务进行历法和子时处理；原生 `source_birth.hour` 则明确表示来源 0=子、1=丑…的已修正时辰索引。二者不能混用。支持的规则以服务 README 的实际契约为准；来源仅声明但没有开放实现的非默认流派选项应明确拒绝，不能静默忽略或自造简化规则。

来源纯函数也保留明确调用方式：在 `services/ziwei` 的 TypeScript 程序中导入 `./lib/ziwei/sihua` 的 `getDaXianSiHua/getLiuNianSiHua/getLiuYueSiHua/getLiuRiSiHua/getLiuShiSiHua`，导入 `./lib/ziwei/yunxian-context` 的 `getDaXianIndexForYear/getDaXianYears/resolveEffectiveDaXianIndex`，以及 `./lib/ziwei/shier-shen` 的实际导出；使用同目录 `node --import tsx` 运行。它们是源规则的开发调用入口，不代表 UI 新增了来源 Demo 没有提供的全部高级运限交互。规则的语义和参数以保留的原始类型、源码和注释为准。

## 未迁移内容

来源 README 明确：商业版完整 UI、私有断语库、AI prompt/流式解读、用户会员及支付后端不开放。`db-analysis.ts` 是空断语库占位，不能声称迁移了商业解读。原生排盘结构、公开格局规则不等同于付费教学断语；候选版本不伪造这些内容。

InsightPanel 公开界面已复用，但来源组件调用的 /api/interpret 服务不在开源范围，因此输入和发送明确禁用且不会发起请求，不伪造AI回复。

没有嵌入完整 Next.js 网站，没有新增外部 AI 凭据，没有迁移源项目数据库或个人命例数据。服务不对公网开放，不经请求参数指定任意目标 URL，也不为每个请求创建 Node 子进程。

## 兼容修复

为达到完整前端类型检查，最小修复已有类型问题：全局 JSX 命名、课程payload类型窄化、八字既有 life 标签类型、CastResult可选分析类型、评论列表空值快照，以及用户中心从实际 Zustand store 获取 setUser。没有改动其他术数算法。TypeScript 6 的 baseUrl 弃用诊断以显式兼容选项处理，没有升级 TypeScript。

## 安装、启动和验证

Node服务的 Windows 安装、内部认证、端口及测试命令详见 `services/ziwei/README.md`。推荐在根目录执行 `python backend/start_local.py`，或在 backend 目录执行原有 `python start_server.py` / Windows start.bat；它们统一管理一个常驻 Node 和一个 FastAPI，自动生成仅进程内共享的随机凭据。另一个终端启动 Vite。`--check-only` 可先检查解释器、依赖及端口；占用或启动失败明确报错，不杀死现有服务。手工 Node/Python 分开启动仅用于高级调试，不是默认开发步骤。

```powershell
cd services/ziwei
npm ci
npm run typecheck
npm test
```

```powershell
cd frontend
npm ci
npm run ziwei:styles
npm run test:ziwei-ui
npm run build
```

`npm run test:ziwei-ui` 对实际 React 组件进行 SSR 断言，不是完整浏览器交互的替代。服务测试和独立来源差分测试使用的命例均为测试输入，不能写入现有运行数据库。最终实测结果、命令、未执行项与剩余风险另见交付测试报告；不能仅凭源码复制或编译成功宣布完整迁移通过。

## 来源校验与真实浏览器复现

`docs/ziwei-source-manifest.json` 固化来源版本、原始 SHA256 和迁移 SHA256。仓库根目录执行 `node services/ziwei/check-provenance.mjs` 校验迁移文件；额外传入上述提交的原始归档根目录时，同时校验原始文件，防止把二次修改后的副本当作来源。哈希差异本身不代表算法正确性证明，仍需回归及差分断言。

`services/ziwei/browser-smoke.cjs` 使用实际 Chromium/Edge 浏览器依次完成落地页导航、公历排盘、重新排盘、农历二月三十排盘。运行前需安装 Playwright JavaScript 包，并准备本机 Chromium/Edge；用进程变量 `PLAYWRIGHT_MODULE` 指向可解析的 Playwright 包、`BROWSER_EXECUTABLE` 指向浏览器、`PYTHON_EXE` 指向后端 Python。没有指定浏览器路径时，使用 Playwright 已安装的浏览器。不要将这些本机路径写入提交。

从仓库根目录执行 `node services/ziwei/browser-smoke.cjs`。该脚本占用独立端口 18766/18000/15173，自动生成临时内部凭据，数据库和上传目录放在系统临时目录（可用 ZIWEI_TEST_OUTPUT 指向已有的专用审计目录），在 finally 结束自己启动的进程。已有进程占用这些端口时先选择独立测试环境，不要终止不属于测试的服务。输出 result.json 及公历、农历截图，均不加入源码提交。

## 后续整改范围

当前版本在原迁移提交9703006上补回紫微记录保存、客户关联和公开设置，并增加统一启动器；未重迁来源核心算法。真实功能入口与未实现能力见 [覆盖矩阵](ziwei-feature-coverage.md)，不能把复制了源文件等同于全部网站功能已迁移。
