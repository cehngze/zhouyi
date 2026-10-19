# 周易综合术数平台 - 启动指南

> 前后端分离架构：后端 FastAPI + 前端 React/Vite

首次搭建请先阅读 [开发环境说明](docs/development-environment.md)，创建并激活 Python 环境。
推荐 Python 3.11.15、Node.js 24.19.0、npm 11.17.0；不要复制其他电脑的环境目录。

## 项目结构

```
zy_project/
├── backend/                 # 后端 API 服务（FastAPI）
│   ├── zhouyi/              # 主程序包
│   │   ├── foundation/      # 基础服务层
│   │   ├── engines/         # 13个术数引擎
│   │   ├── auth/            # 权限服务
│   │   ├── api/             # API 路由
│   │   ├── config.py        # 配置文件
│   │   └── app.py           # 应用入口
│   ├── data/                # 数据文件
│   ├── tests/               # 测试
│   ├── start_server.py      # 启动脚本
│   ├── start.bat            # Windows 一键启动
│   └── requirements.txt
│
├── frontend/                # 前端 SPA（React + TypeScript + Vite）
│   ├── src/
│   │   ├── api/             # API 调用层
│   │   ├── components/      # 通用组件
│   │   ├── pages/           # 页面
│   │   ├── hooks/           # 自定义 Hooks
│   │   ├── store/           # 状态管理（Zustand）
│   │   └── styles/          # 全局样式
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts       # Vite 配置（开发代理）
│
└── docs/                    # 项目文档
```

---

## 一、启动后端

### 方式1：旧版 Windows 一键启动（依赖原目录布局）

`backend/start.bat` 固定使用仓库外的 `myenv` 相对路径，仅适用于原有布局。
新电脑请优先使用下方已激活环境中的 Python/uvicorn 命令。
```bash
cd backend
start.bat
```

### 方式2：Python 脚本启动
```bash
cd backend
python start_server.py
# 指定端口
python start_server.py --port 9000
```

### 方式3：直接使用 uvicorn
```bash
cd backend
python -m uvicorn zhouyi.app:create_app --factory --host 127.0.0.1 --port 8000
```

后端启动后访问：
- **API 文档**：http://127.0.0.1:8000/docs（需设置 `DOCS_ENABLED=true`）
- **健康检查**：http://127.0.0.1:8000/health

---

## 二、启动前端（开发模式）

```bash
cd frontend

# 首次运行需安装依赖
npm ci

# 启动开发服务器
npm run dev
```

前端开发服务器：
- **地址**：http://localhost:5173
- **特性**：热更新（HMR）、API 自动代理到 `http://localhost:8000`

---

## 三、生产部署

```bash
# 1. 构建前端
cd frontend
npm run build          # 输出到 frontend/dist/

# 2. 启动后端（自动挂载前端静态文件）
cd backend
python start_server.py
```

后端检测到 `frontend/dist/` 存在后会自动挂载到 `/` 路径。
当前 TypeScript 检查受既有 `baseUrl` 弃用诊断影响；在该问题另行修复前，不能认为完整生产构建已经通过。

---

## 四、访问地址汇总

| 页面 | 开发模式 | 生产模式 |
|------|---------|---------|
| **前端页面** | http://localhost:5173 | http://127.0.0.1:8000/ |
| **API 文档** | http://localhost:8000/docs | http://127.0.0.1:8000/docs |

---

## 五、停止服务

在命令行窗口按 `Ctrl + C` 即可停止对应服务。

---

## 六、常见问题

### Q: 前端页面空白或 API 请求失败
1. 确保后端已启动（`http://127.0.0.1:8000/docs` 可访问）
2. 开发模式下前端通过 Vite proxy 转发 `/api` 请求到后端
3. 不要直接双击 `index.html` 打开，必须通过开发服务器访问

### Q: 端口被占用
后端更换端口：
```bash
cd backend
python start_server.py --port 9000
```
前端更换端口（修改 `frontend/vite.config.ts` 中 `server.port`）

### Q: PyCharm 配置
1. 后端：用 PyCharm 打开 `backend/` 目录，设置解释器
2. 前端：用 PyCharm 打开 `frontend/` 目录（或使用 VS Code）

### Q: 前端依赖安装失败
```bash
cd frontend
node --version
npm --version
npm ci
```

保留已提交的 `package-lock.json`，不要通过删除锁文件或自动升级依赖来绕过问题。
网络异常时检查网络与仓库访问权限；版本不匹配时按开发环境说明选择匹配版本。
