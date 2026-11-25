# Windows 本地运行与验收

## 第二阶段运行与审计

本轮工作区为 E:\project\zhouyi\zy\zy_project-mvp，沿用上级myenv解释器。无需密钥即可登录、排盘、保存并使用本地工作台。点击宫位进入事实和古籍关联，报告页可保存和导出Markdown。

从该工作区执行以下命令。审计产物均在外部数据目录 annual-audit。长时年度审计会占用缓存写锁，安排在维护窗口执行。

~~~powershell
..\myenv\python.exe -X utf8 -B backend/scripts/audit_ziwei_years.py
..\myenv\python.exe -X utf8 -B backend/scripts/audit_ziwei_years.py --start 1950 --end 1950 --copyright
..\myenv\python.exe -X utf8 -B backend/scripts/render_ziwei_audit_report.py
~~~

版权定位清单采用gzip，每个年度中断后重新执行该年。结构审计和算法对照以已完成年度恢复；修改结构规则时更新其显式版本。原始1990年和77个压缩包不会被缓存淘汰。

完整算法对照先准备指定提交的源码及官方Git tree JSON至annual-audit，再从本机服务依赖解析历史模块，工具逐一核对源文件Git blob。

~~~powershell
$env:NODE_PATH=(Resolve-Path services/ziwei/node_modules).Path
node services/ziwei/audit-year-compatibility.cjs E:/project/zhouyi/reference/ziwei-interp-v4/annual-audit E:/project/zhouyi/reference/ziwei-interp-v4/annual-audit/public-source/ziwei-doushu-0e39b5c9a17e707291f20ef3cc125b3e885351d4
~~~

加 --all-main-stars 将逐年重算全部出生键，结果与600样本模式分别保存。当前工具复用部署依赖；历史lock的精确依赖环境仍待另行复现。

非AI浏览器入口为 node frontend/scripts/test-ziwei-local-e2e.mjs，需提供已有PLAYWRIGHT_MODULE、BROWSER_EXECUTABLE、PYTHON_EXE。该脚本使用临时SQLite和合成出生资料，将测试后端密钥置空并拒绝外部socket连接，不改本地.env。


在项目根目录打开 PowerShell。本机已有虚拟环境位于上一级的 myenv，Node 依赖沿用 services/ziwei 和 frontend 的锁文件。

```powershell
Set-Location 'E:\project\zhouyi\zy\zy_project-mvp'
..\myenv\python.exe backend\start_local.py --check-only
Push-Location frontend
npm run build
Pop-Location
..\myenv\python.exe backend\start_local.py
```

打开 http://127.0.0.1:8000/ ，注册或登录，在术数页选择紫微斗数，按实际历法和流派排盘并保存记录。保存后可以切换十三个维度、展开格局条件、检索古籍和追问。在报告页生成并下载 Markdown。结束会话后可从历史记录读取已有消息和报告。用 Ctrl+C 退出受控启动器。

默认数据库为 `backend/zhouyi.db`。升级前按原系统方式备份数据库，升级使用新增表。测试可通过独立 `DATABASE_URL` 指向临时 SQLite。运行服务时原生 Node 端口和后端端口须空闲；启动器为二者生成本次有效的内部令牌。

## 外部数据

发布数据存放在 `E:\project\zhouyi\reference\ziwei-interp-v4`。保留压缩原件、1990 年验证文件以及 P0-03 的 JSON。部署到其他 Windows 环境时，按[数据合同](ziwei-interpretation-data-contract.md)准备年度文件、偏移索引和缓存，按[古籍构建方法](ziwei-interpretation-knowledge-base.md)准备检索库。首次查询某一年可能需要等待解压和建索引。普通查询及报告生成均不消费模型 token。

## 模型

按根目录 .env.example 创建本地 .env 并在后端配置密钥。修改后重启 Python。先执行以下命令检查账号可用模型。

```powershell
..\myenv\python.exe backend\scripts\check_ziwei_deepseek.py
```

缺密钥时本地查询、记录和报告仍可使用。配置成功后从工作台选择同一命盘完成首问和两次追问，检查用量、来源，重新打开会话后生成含 AI 解读的报告。HTTP 401 检查登录令牌，404 检查记录归属，409 检查会话状态或命盘快照，429 等待限频窗口恢复。上游调用失败的详细分类见[模型文档](ziwei-interpretation-deepseek.md)。

## 测试入口

```powershell
Push-Location services\ziwei
npm run typecheck
npm test
Pop-Location
..\myenv\python.exe backend\tests\verify_ziwei_engine.py
Push-Location backend
..\..\myenv\python.exe -m unittest tests.features.test_ziwei_reading
Pop-Location
Push-Location frontend
npm run test:ziwei-ui
npm run build
Pop-Location
```

真实浏览器验收入口为 `frontend/scripts/test-ziwei-reading-e2e.mjs`。可通过 PYTHON_EXE、PLAYWRIGHT_MODULE 和浏览器路径指定本机已有运行时。脚本为测试创建独立数据库和随机端口，结果区分真实 DeepSeek 成功和缺少密钥的部分通过。具体数据准备、测试结果和未验证项见[验收报告](ziwei-interpretation-test-report.md)。
