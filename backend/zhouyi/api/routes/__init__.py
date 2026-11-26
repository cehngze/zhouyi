"""
API 路由注册
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from zhouyi.utils.logger import logger

from zhouyi.config import API_V1_PREFIX


def register_routes(app: FastAPI):
    """注册所有 API 路由"""

    from zhouyi.api.routes.engine_routes import router as engine_router
    from zhouyi.api.routes.auth_routes import router as auth_router
    from zhouyi.api.routes.record_routes import router as record_router
    from zhouyi.api.routes.profile_routes import router as profile_router
    from zhouyi.api.routes.admin_routes import router as admin_router
    from zhouyi.api.routes.learning_routes import router as learning_router
    from zhouyi.api.routes.plaza_routes import router as plaza_router
    from zhouyi.api.routes.payment_routes import router as payment_router
    from zhouyi.api.routes.course_routes import router as course_router
    from zhouyi.api.routes.ziwei_interpretation import router as interpretation_router
    from zhouyi.api.routes.ziwei_knowledge_v2 import router as knowledge_v2_router
    from zhouyi.api.routes.ziwei_knowledge_v21 import router as knowledge_v21_router
    from zhouyi.features.ziwei_knowledge import KnowledgeUnavailable

    @app.exception_handler(KnowledgeUnavailable)
    async def knowledge_unavailable(request: Request, exc: KnowledgeUnavailable):
        return JSONResponse(status_code=503, content={"detail": "古籍索引不可用，请检查知识库构建状态"})

    app.include_router(engine_router, prefix=API_V1_PREFIX)
    app.include_router(auth_router, prefix=API_V1_PREFIX)
    app.include_router(record_router, prefix=API_V1_PREFIX)
    app.include_router(profile_router, prefix=API_V1_PREFIX)
    app.include_router(admin_router, prefix=API_V1_PREFIX)
    app.include_router(learning_router, prefix=API_V1_PREFIX)
    app.include_router(plaza_router, prefix=API_V1_PREFIX)
    app.include_router(payment_router, prefix=API_V1_PREFIX)
    app.include_router(course_router, prefix=API_V1_PREFIX)
    app.include_router(interpretation_router, prefix=API_V1_PREFIX)
    app.include_router(knowledge_v2_router, prefix=API_V1_PREFIX)
    app.include_router(knowledge_v21_router, prefix=API_V1_PREFIX)

    logger.info("API 路由注册完成")
