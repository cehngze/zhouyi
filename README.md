# 周易综合术数平台 (zhouyi)

> 周易八卦 · 覆盖十三大术数体系的综合排盘与预测平台 · 前后端分离架构

## 术数引擎

| 编号 | 术数体系 | 说明 |
|------|---------|------|
| S1 | 周易占卜 | 起卦 + 多体系解卦 |
| S2 | 四柱八字 | 排四柱 + 大运流年 |
| S3 | 紫微斗数 | 排命盘 + 十二宫星曜 |
| S4 | 奇门遁甲 | 定局排盘 + 格局分析 |
| S5 | 数字能量 | 数字吉凶 + 能量场分析 |
| S6 | 姓名学 | 三才五格 + 81数理 |
| S7 | 面相手相 | 相理分析 + 运势推断 |
| S8 | 风水预测 | 八宅 + 玄空飞星 |
| S9 | 六爻预测 | 纳甲装卦 + 六亲推断 |
| S10 | 大六壬 | 四课三传 + 天将推演 |
| S11 | 小六壬 | 六宫定位 + 速断 |
| S12 | 梅花易数 | 体用生克 + 断卦推演 |
| S13 | 太乙神数 | 太乙三才 + 格局推演 |

## 数据库

- 当前默认使用 **SQLite**（`backend/zhouyi.db`），零配置即可运行。
- 后端数据访问统一走 SQLAlchemy ORM，已做好 **MySQL** 兼容。切换到 MySQL：
  1. 复制 `.env.example` 为 `.env`，设置 `DB_BACKEND=mysql` 并填写 `MYSQL_HOST/PORT/USER/PASSWORD/DATABASE`；
  2. 启动时后端会先探测 MySQL，连接失败会自动回退 SQLite（日志可见）。
- 从 SQLite 全量迁移到 MySQL（复制表结构与数据）：
  ```powershell
  cd backend
  $env:MYSQL_HOST='127.0.0.1'; $env:MYSQL_USER='root'
  $env:MYSQL_PASSWORD='你的密码'; $env:MYSQL_DATABASE='zhouyi'
  python scripts/migrate_sqlite_to_mysql.py
  ```
  迁移完成后切换 `DB_BACKEND=mysql` 重启并验证数据。

## 项目结构

```
zy_project/
├── backend/                     # 纯 API 后端（FastAPI）
│   ├── zhouyi/                  # 主包
│   │   ├── foundation/          # 基础服务层（历法/五行/干支/八卦）
│   │   ├── engines/             # 13个术数引擎（S1-S13）
│   │   ├── auth/                # 权限服务层
│   │   ├── features/            # 通用功能层
│   │   ├── api/                 # API 路由层
│   │   ├── utils/               # 工具函数
│   │   ├── config.py
│   │   └── app.py
│   ├── data/                    # 术数数据文件
│   ├── tests/                   # 测试
│   ├── start_server.py          # 一键启动脚本
│   └── start.bat                # Windows 启动脚本
│
├── frontend/                    # React + TypeScript + Vite 前端
│   ├── src/
│   │   ├── api/                 # API 调用层（Axios）
│   │   ├── components/          # 通用组件
│   │   │   ├── Layout/          # 布局（TopNav + 容器）
│   │   │   ├── Landing/         # 落地页（八卦 Canvas）
│   │   │   ├── AiAssistant/     # AI 助手面板
│   │   │   └── common/          # 通用（EngineCard / CastPanel）
│   │   ├── pages/               # 四Tab页面
│   │   │   ├── HomePage.tsx     # 首页：档案管理
│   │   │   ├── ClassroomPage.tsx # 课堂：天玑课堂
│   │   │   ├── DivinationPage.tsx # 术数：排盘中心
│   │   │   └── PlazaPage.tsx    # 广场：社区交流
│   │   ├── hooks/               # 自定义 Hooks
│   │   ├── store/               # 状态管理（Zustand）
│   │   ├── styles/              # 全局样式
│   │   └── types/               # TypeScript 类型
│   ├── index.html
│   ├── vite.config.ts            # Vite 配置（含 API 代理）
│   └── package.json
│
├── static/                      # 旧前端（开发参考）
│   └── index.html               # 原始 2250 行 HTML 原型
└── docs/                        # 项目文档
    └── PRD-周易占卜软件项目文档-v4.md
```

## 快速开始

首次获取代码请先按[开发环境搭建说明](docs/development-environment.md)创建环境并安装依赖。
推荐 Python 3.11.15（Conda 定义见 `environment.yml`）、Node.js 24.19.0、npm 11.17.0。
后端完整依赖以 `backend/requirements.txt` 为准；前端使用锁文件安装，不上传本机环境。

紫微斗数候选迁移采用原生 TypeScript 内部计算服务；需先按
[迁移说明](docs/ziwei-source-replacement.md)及[服务运行指南](services/ziwei/README.md)
安装 `services/ziwei` 依赖，再在已激活的 Python 环境执行 `python backend/start_local.py`。
统一启动器自动生成不落盘的随机内部凭据，常驻启动 Node 与 FastAPI，并在退出时清理自己启动的子进程。
手工分开启动只用于调试，需自行设置相同凭据。
其他术数不依赖此服务；服务不可用时紫微明确报错，不回退旧简化算法。

### 后端（API 服务器）

```bash
# 方式1：使用启动脚本（推荐）
cd backend
python start_server.py

# 方式2：仅启动 API（其他术数可独立使用，紫微仍需内部服务）
cd backend
python -m uvicorn zhouyi.app:create_app --factory --host 127.0.0.1 --port 8000

# API文档: http://127.0.0.1:8000/docs
```

### 前端（开发服务器）

```bash
cd frontend

# 首次运行需安装依赖
npm ci

# 启动开发服务器（端口 5173，自动代理 /api → 8000）
npm run dev
```

### 访问

- **开发模式**：访问 `http://localhost:5173`（前端 HMR + API 代理）
- **API 文档**：访问 `http://localhost:8000/docs`（Swagger UI）

## 紫微智能解读工作台

登录并保存紫微命盘后，可以查看十三维基础解读、格局成立依据、古籍原文和历史报告。AI 助手通过 Python 后端连接 DeepSeek。Windows 启动、数据准备及验证步骤见[本地运行手册](docs/ziwei-interpretation-operations.md)。已验证能力和限制见[解读 MVP 验收报告](docs/ziwei-interpretation-test-report.md)。

## 技术栈

### 后端
- Python 3.11+
- FastAPI + Uvicorn（Web 框架）
- SQLAlchemy（ORM）
- Pydantic（数据验证）
- sxtwl / lunarcalendar（历法计算）

### 前端
- React 19 + TypeScript
- Vite（构建工具）
- Zustand（状态管理）
- Axios（HTTP 客户端）
- CSS Custom Properties（主题系统）
