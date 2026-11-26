# Windows 本地运行与验收

## 本轮状态和工作区

P0-07仍在reference目录连续运行。它保护审计工作区全部跟踪文件及HEAD、Git状态，不能在任务结束前回填修改。本轮代码在隔离工作树 `E:\project\zhouyi\zy\zy_project-nonai-stage-20261126` 开发，指定工作区 `zy_project-mvp` 保持原状；原 `zy_project` 及其20个并发文件不动，main不动。Git提交与PR更新可从隔离工作树完成，审计最终证明通过后再安排回填。

Python沿用 `E:\project\zhouyi\zy\myenv\python.exe`（3.11.15），Node沿用v24.19.0。隔离工作树只读复用现有Node依赖，不安装或升级依赖。前端构建缓存位于自身`.build-cache`、`.vite-cache`，不写共享node_modules。原始数据、缓存、逐段清单均不提交Git。

## 安全启动与测试

在隔离工作树运行前端构建：进入frontend后执行 `npm run build`。后端与原生Node仍用现有本地启动方式，测试必须指定独立DATABASE_URL，不连接用户数据库。原生Node调用保持原有内部令牌机制。本阶段不要复制用户.env或读取其中的供应商凭据。

完整非AI验收入口为 `node frontend/scripts/test-ziwei-non-ai-final-e2e.mjs`。设置以下非敏感进程变量：

- PYTHON_EXE：既有myenv解释器。
- PLAYWRIGHT_MODULE：本机已有Playwright模块路径。
- BROWSER_EXECUTABLE：本机Edge可执行文件。
- ZIWEI_TEST_OUTPUT：仓库外证据目录。

该脚本启动真实FastAPI、原生Node、Vite和Edge，自动配置临时SQLite、临时古籍索引和微型合成审核夹具，不加载用户.env、不访问P0-07年度缓存，拒绝后端外部连接。结果包含真实浏览器步骤、HTTP准入校验、Markdown实际下载及历史恢复。合成审核夹具不等于任何真实年度审核通过。测试记录可按输出目录独立保留，不影响用户数据。

小型回归在项目根目录、PYTHONPATH=backend的进程中执行以下unittest模块：test_ziwei_annual_access、test_ziwei_admission_builder、test_ziwei_copyright_signals、test_ziwei_knowledge_links、test_ziwei_non_ai_freeze、test_ziwei_local_analysis、test_ziwei_dataset（均在backend.tests.features下）。Windows测试临时目录应使用可写E盘目录，避免受限C盘目录的原子替换限制。

## 连续年度审计

P0-07的现有进程、检查点和已验证低内存参数不变，不另起任务。只有77年完成、独立回读、原始数据与源码保护均通过，并生成匹配摘要的最终证明后，才允许P0-08扫描。

只读准备检查：`python -B backend/scripts/audit_ziwei_copyright77.py --plan`，不会使用年度缓存或开始扫描。正式工具按年度顺序独占5GiB LRU，每年校验压缩包/原始SHA、出生键、全部13维、定位清单与统计，原子发布complete.json。失败现场另存，已通过年度只读校验，不覆盖。E盘不足15GB停止新年度。

`continue_ziwei_non_ai_audits.py --root <数据目录> --pinned-tools <工具摘要清单>`每55秒只读等待P0-07最终证明，不占年度缓存；单实例锁防止重复队列。工具摘要发生变化则停止。证明成立后，顺序调用版权扫描和准入发行器。日志和工具摘要保存在reference。不要同时手工再启动其他年度扫描。

1950旧版权结果只有在脚本版本、16字课程指纹摘要、逐段四项定位和总统计全部匹配后才能复用。1990尚缺同口径定位清单，需要补齐。旧报告保留；新结果独立保存。自动无信号不代表法律授权。

## 审核清单与内容准入

`build_ziwei_admission_registry.py`关联两类已验证审核，输出不可变admission-releases发行目录。默认状态pending_independent_acceptance，不自动启用正文。使用`--approve-internal-preview`仅限独立验收后的内部预览发行，不代表商业批准。

验收后将ZIWEI_REVIEW_REGISTRY_FILE固定为数据目录内的相对发行路径，将ZIWEI_REVIEW_REGISTRY_SHA256固定为发行输出的摘要。这些是审核元数据配置，不是用户密钥。缺少可信摘要、年度资料、版本不一致、任一定位/哈希不符，相关正文全部隔离，不借用别年。A/B/C及版权风险均隔离；只有D+candidate且版权无风险信号可成为内部预览候选。commercial_approved始终false。

未通过年度仍可排盘、查询出生键、使用结构化规则及已核实古籍。界面与Markdown必须保留“本内容仅供内部功能验证，尚未完成商业授权审核，不得作为商业发布内容。”

## 古籍及DeepSeek边界

古籍继续使用SQLite FTS5和三卷固定修订底本（89篇、2034正文单元）。全集独立底本未确认，不新增来源不明正文。词项关联不证明格局成立，没有证据显示“未检索到对应依据”。

本阶段AI状态接口固定待配置；提问接口在读取供应商配置前返回503。保留既有AI代码，但不要运行check_ziwei_deepseek.py、模型列表探测、真实或合成模型传输验收，也不要配置、读取或输出用户API Key。非AI独立验收后另行授权DeepSeek阶段。
