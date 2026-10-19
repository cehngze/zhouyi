# 开发环境搭建与复现

以下命令从仓库根目录运行，除非另有 `cd`。只共享环境定义和依赖清单，不复制环境目录、运行数据库或用户数据。

## 版本与管理方式

2026-10-20 检查的开发机使用 **Conda 环境、Python 3.11.15、Windows x64**，不是 venv。Conda 层只需要管理 Python 和 pip；业务依赖由 pip 安装。

| 项目 | 约定 |
| --- | --- |
| Python | 3.11.15，与已检查的解释器一致；原 setup.py 声明 >=3.11，但其他版本未在此次验证 |
| Conda | 支持 environment.yml 的 Conda；本机创建环境时记录为 26.5.3，无需导出机器专属 build/prefix |
| pip | 26.1.2，见 environment.yml |
| Node.js | 建议 24.19.0，见根目录 .nvmrc；锁文件中 Vite/plugin-react/oxlint 的下限为 ^20.19.0 或 >=22.12.0 |
| npm | 建议 11.17.0，packageManager 记录具体版本，engines 约定 11.x |
| 数据库 | 默认 SQLite，无需另装服务；MySQL 是可选后端 |

`backend/requirements.txt` 已逐项固定直接依赖版本，本次保留原文件及版本，不将整台开发机的 pip freeze 当作项目依赖。`environment.yml` 安装的是该文件声明的完整基线，**不是当前开发机所有已装包的快照**。传递依赖没有完整锁定，因此不承诺跨时间、跨操作系统的二进制完全一致；本轮未新建环境或联网重装验证。

前端 `package-lock.json` 保留所有已锁定的包、下载地址和 integrity，只同步根包的 engines 元数据。始终使用 `npm ci`；不要删锁文件，也不要上传 node_modules。

## 获取代码和创建 Python 环境

```powershell
git clone https://github.com/cehngze/zhouyi.git
cd zhouyi
conda env create --file environment.yml
conda activate zhouyi-dev
python --version
python -m pip --version
python -m pip check
```

私有仓库需要先有 GitHub 访问权限；通过凭据管理器认证，不把 Token 写进 URL。创建命令会安装 `backend/requirements.txt`，不需要再重复安装。已有同名环境时不要覆盖或删除；用 `conda env create --name zhouyi-dev-new --file environment.yml` 创建另一个环境，再激活新名称。

若不使用 Conda，也可以在**已安装的 Python 3.11.15** 上创建 venv；这是替代路线，不与上面的 Conda 环境混用：

```powershell
# Windows：先确认 py -3.11 实际选中的是 3.11.15
py -3.11 --version
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install pip==26.1.2
python -m pip install -r backend/requirements.txt
python -m pip check
```

macOS/Linux 对应命令为 `python3.11 -m venv .venv`、`source .venv/bin/activate`，创建前同样检查解释器版本。原生扩展 sxtwl 的 wheel 可用性依赖平台；没有合适 wheel 时可能需要本机 C++ 构建工具，此次没有验证其他平台。

## 安装前端依赖

选择 Node.js 24.19.0 和 npm 11.17.0 后运行：

```powershell
node --version
npm --version
cd frontend
npm ci
cd ..
```

若使用 nvm，在根目录按 `.nvmrc` 选择版本；不同操作系统的 nvm 命令可能不同。`npm ci` 会按锁文件重建前端依赖，**不要为了验证而在正在使用的工作目录中重复执行**。本次只检查清单及现有依赖，没有重装当前 node_modules。

## 本地环境变量

仅在新克隆、根目录还没有 `.env` 时复制：

```powershell
Copy-Item .env.example .env
```

已有 `.env` 时保留其内容，不覆盖。后端通过 python-dotenv 读取配置；以下启动命令在 backend 目录执行，dotenv 可以找到父目录的 `.env`。已经设置的进程环境变量优先于文件。

| 变量 | 本地开发说明 |
| --- | --- |
| DB_BACKEND | 默认 sqlite；mysql 才启用 MySQL 探测 |
| JWT_SECRET_KEY | 示例留空；当前代码会在每个进程启动时随机生成，重启会使旧 token 失效。需要稳定登录时，在本机生成强随机值填入真实 .env，绝不提交 |
| DEBUG | 示例为 true；仅本地开发使用 |
| DOCS_ENABLED | 示例为 true，以便访问 /docs；生产环境关闭 |
| CORS_ORIGINS | 示例仅含 localhost 和 127.0.0.1 的 5173 端口；修改前端端口后对应调整 |
| MYSQL_HOST/PORT/USER/PASSWORD/DATABASE/CHARSET | 可选；密码示例为空，真实连接信息只保存在本机 |
| DATABASE_URL | 可选覆盖 SQLAlchemy URL；不把含凭据的 URL 写入仓库或日志 |
| SQLALCHEMY_POOL_SIZE/MAX_OVERFLOW/POOL_RECYCLE | 可选 MySQL 连接池参数，通常保持代码默认值 |
| API_TARGET | Vite 读取的**进程环境变量**，默认 http://127.0.0.1:8000；不是前端公开密钥配置，也不要假设根 .env 会被 Vite 自动加载为该变量 |

不要在 `.env.example` 填真实值；`.env` 及环境实例由 .gitignore 排除，示例文件例外保留。

## 数据库初始化与迁移

首次创建后端应用时，`create_app()` 调用 foundation 初始化，随后由 `init_database()` 自动创建 ORM 表、执行现有列兼容处理并插入项目内置种子数据。SQLite 文件默认在 `backend/zhouyi.db`，不需要复制其他开发者的数据库。

requirements 中包含 Alembic，但仓库没有提供可运行的 Alembic 修订链；不要直接执行 `alembic upgrade head`。现有初始化也不等于完整、可逆的数据库迁移系统；对已有数据进行结构变更前先备份。

使用 MySQL 时，先配置根 `.env` 的 MYSQL_*，再将 DB_BACKEND 改为 mysql。启动代码会尝试建库和连接；失败会回退 SQLite，**启动成功不等于 MySQL 已连接**，应检查脱敏后的日志。MySQL 建库需要权限；密码含 URL 特殊字符时应使用正确编码的 DATABASE_URL，并避免输出凭据。

若确需把已有 SQLite 数据复制到 MySQL：先离线备份源库和目标库，选用空的目标数据库，在本机设置 MYSQL_*，然后在激活的环境中运行：

```powershell
cd backend
$env:DB_BACKEND = 'sqlite'
python scripts/migrate_sqlite_to_mysql.py
Remove-Item Env:DB_BACKEND
cd ..
```

该脚本默认读 `backend/zhouyi.db`，使用项目 ORM 表结构复制数据；不是仅检查操作，目标已存在相同键时可能失败。脚本会读取本机配置，SOURCE_SQLITE_URL/TARGET_MYSQL_URL 可覆盖连接 URL，但仍会检查默认源文件存在。不为新开发环境执行此迁移，也不上传任何源库或导出数据。

## 启动与检查

第一个终端激活 Python 环境，再运行：

```powershell
cd backend
python -m uvicorn zhouyi.app:create_app --factory --host 127.0.0.1 --port 8000
```

第二个终端运行：

```powershell
cd frontend
npm run dev
```

访问前端 `http://localhost:5173`、健康检查 `http://127.0.0.1:8000/health`。只有 DOCS_ENABLED=true 时才开放 `http://127.0.0.1:8000/docs`。首次启动没有课程上传数据属于正常情况，运行资源不随 Git 仓库分发。

后端也可运行 `python start_server.py`，其依赖检查使用当前解释器。旧 `backend/start.bat` 依赖仓库外 myenv 的原相对布局，新电脑使用上述 uvicorn 命令。`frontend/start.bat` 在依赖不存在时使用 npm ci；建议先切换到 frontend 目录启动。

更换后端端口时同步设置前端代理，例如在第二个终端执行 `$env:API_TARGET='http://127.0.0.1:9000'` 后再 npm run dev。

## 验证范围与已知问题

2026-10-20 只读检查结果：

| 依赖 | requirements.txt | 本机实际 |
| --- | --- | --- |
| FastAPI | 0.115.0 | 0.141.1 |
| Uvicorn | 0.30.6 | 0.52.1 |
| Pydantic | 2.9.2 | 2.13.4 |
| SQLAlchemy | 2.0.35 | 2.0.51 |
| numpy / pandas | 1.26.4 / 2.2.2 | 2.3.5 / 3.0.5 |
| python-jose | 3.3.0 | 3.5.0 |

其他直接依赖也有版本差异。当前环境没有 Alembic、opencc-python-reimplemented、reportlab、matplotlib、svgwrite、pytest、pytest-asyncio、ruff；因此 PDF/SVG 导出、完整测试及开发工具不能假定可用。额外安装的 rapidocr-onnxruntime 还缺少 opencv-python，导致当前环境 pip check 失败；OCR 不是此仓库开发环境定义的一部分，不为消除这条告警引入 OpenCV/OCR 大依赖。

核心 FastAPI/Pydantic/SQLAlchemy/历法库等能导入；隔离检查使用内存 SQLite 和仓库外临时上传目录，应用初始化、建表、/health 与 OpenAPI 响应通过，没有接触本机运行数据库。沙箱内的 Windows 异步事件循环曾受本地套接字限制阻塞，在沙箱外执行相同检查后通过。现有环境没有被升级、卸载或重建。

**完整 requirements 安装、全功能测试和全新机器复现尚未实际验证**。不要在现有混合环境中直接重装 requirements 来“修复”版本差异；使用新环境隔离验证。

前端当前锁定 TypeScript 6.0.3，已有 tsconfig.app.json 的 baseUrl 会触发 TS5101 弃用诊断。`npm run build` 因此尚不能认定通过；本次不修改无关 TypeScript 配置。单独 Vite 打包成功不能替代完整构建或类型检查。

## 排查

- **装错解释器**：对比 `python --version`、`python -m pip --version`；始终用 python -m pip，避免把包装进另一个环境。
- **依赖安装失败**：先检查 Python/Node 版本、网络及包来源；保留清单和锁文件。不要覆盖正在使用的环境，也不要把本机镜像密码写进配置。
- **API 文档 404**：检查 DOCS_ENABLED；健康检查使用 /health，生产构建前端挂载在 / 而非 /app。
- **端口或代理不一致**：后端 --port 与前端 API_TARGET 一起调整；若直接跨域访问，还要调整 CORS_ORIGINS。
- **MySQL 未生效**：检查日志中的实际数据库后端和建库权限，注意自动回退；不把含密码的完整异常日志公开。
- **测试**：完整依赖安装完成后，在 backend 目录使用 `python -m pytest tests`；先使用独立环境和独立测试数据库，别让需要应用初始化的测试连接现有运行数据库。
- **Git 凭据警告**：开发机有一个失效的 WorkBuddy helper 路径；它不是项目环境依赖，未写入配置文件，也未在本次修改全局 Git 设置。
