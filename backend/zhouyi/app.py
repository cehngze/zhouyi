"""
应用入口
"""

import sys

from zhouyi.utils.logger import logger

from zhouyi.config import API_TITLE, API_VERSION, DEBUG, HOST, PORT, CORS_ORIGINS, DOCS_ENABLED
from zhouyi.engines.registry import engine_registry


def init_app():
    """初始化应用：注册所有术数引擎"""
    logger.info(f"正在初始化 {API_TITLE} v{API_VERSION} ...")

    # 注册所有术数引擎
    engine_registry.register_all()
    logger.info(f"已注册 {len(engine_registry.engines)} 个术数引擎")
    for eid, engine in engine_registry.engines.items():
        logger.info(f"  - {eid}: {engine.name}")

    # 初始化基础服务
    from zhouyi.foundation import init_foundation
    init_foundation()
    logger.info("基础服务层初始化完成")


def create_app():
    """创建 FastAPI 应用"""
    from fastapi import FastAPI, Request
    from fastapi.middleware.cors import CORSMiddleware

    init_app()

    app = FastAPI(
        title=API_TITLE,
        version=API_VERSION,
        debug=DEBUG,
        docs_url="/docs" if DOCS_ENABLED else None,
        openapi_url="/openapi.json" if DOCS_ENABLED else None,
        redoc_url=None,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 安全响应头（点击劫持/嗅探/ referrer 泄露防护；上传文件以沙箱方式提供，阻断 HTML XSS）
    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        if request.url.path.startswith("/uploads"):
            # 即便误存了 HTML，也以沙箱文档提供，脚本无法执行、无法访问父页
            resp.headers["Content-Security-Policy"] = "sandbox"
            resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    # 注册路由
    from zhouyi.api.routes import register_routes
    register_routes(app)

    # 健康检查（根路径已挂载前端页面）
    @app.get("/health")
    async def health():
        return {
            "service": API_TITLE,
            "version": API_VERSION,
            "status": "running",
        }

    # 生产环境：自动挂载前端构建产物（如果存在）
    import os
    from pathlib import Path
    from fastapi.staticfiles import StaticFiles
    from zhouyi.config import FRONTEND_DIST_DIR, UPLOAD_DIR

    # 媒体课程文件（视频/音频/电子书/图片）
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

    if os.path.exists(FRONTEND_DIST_DIR):
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIST_DIR), html=True), name="frontend")
        logger.info(f"生产模式：前端已挂载到根路径 / {FRONTEND_DIST_DIR}")

    return app


def main():
    """命令行入口"""
    if "--help" in sys.argv or "-h" in sys.argv:
        print(f"{API_TITLE} v{API_VERSION}")
        print(f"用法: python -m zhouyi.app [--server | --test ENGINE_ID]")
        print(f"  --server       启动 Web 服务器 (默认)")
        print(f"  --test ENGINE  测试指定引擎")
        print(f"  --list         列出所有引擎")
        return

    if "--list" in sys.argv:
        init_app()
        for eid, engine in engine_registry.engines.items():
            print(f"  {eid}: {engine.name}")
        return

    if "--test" in sys.argv:
        idx = sys.argv.index("--test")
        if idx + 1 < len(sys.argv):
            engine_id = sys.argv[idx + 1]
            init_app()
            _run_engine_test(engine_id)
            return

    # 默认启动服务器
    app = create_app()
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)


def _run_engine_test(engine_id: str):
    """快速测试引擎"""
    engine = engine_registry.get(engine_id)
    if not engine:
        print(f"引擎不存在: {engine_id}")
        return

    print(f"\n{'='*60}")
    print(f"引擎: {engine.name} ({engine.id})")
    print(f"{'='*60}")

    input_schema = engine.get_input_schema()
    print(f"\n输入参数:")
    for field in input_schema.get("fields", []):
        print(f"  - {field['name']} ({field['type']}): {field.get('description', '')}")

    print(f"\n引擎就绪，等待实现具体排盘逻辑。")


if __name__ == "__main__":
    main()
