"""FastAPI 应用入口。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.core.config import settings
from app.core.database import init_database
from app.core.exceptions import register_exception_handlers
from app.middleware.request_log import RequestLogMiddleware
from app.middleware.operation_log import OperationLogMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    """应用生命周期：启动时建表+初始化数据。"""
    logger.info("应用启动中...")
    init_database()
    # 初始化默认数据（幂等）
    from app.init_db import init_db
    init_db()
    # 预热缓存客户端（连接 Redis，失败则降级内存）
    try:
        from app.core.redis import get_cache
        get_cache()
    except Exception as exc:  # noqa: BLE001
        logger.warning("缓存预热失败: %s", exc)
    logger.info("应用启动完成")
    yield
    logger.info("应用关闭")


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用。"""
    app = FastAPI(
        title=settings.APP_NAME,
        description="全栈电商平台 API",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 请求日志中间件
    app.add_middleware(RequestLogMiddleware)
    # 后台操作日志中间件（记录增删改到 operation_logs 表）
    app.add_middleware(OperationLogMiddleware)

    # 全局异常处理
    register_exception_handlers(app)

    # 注册路由
    from app.api.v1 import api_router
    app.include_router(api_router, prefix=settings.API_PREFIX)

    # 静态文件：商品图片等（挂载到根路径 /static/xxx）
    static_dir = Path(__file__).parent.parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
        logger.info(f"静态文件已挂载: /static → {static_dir}")

    # 健康检查
    @app.get("/health", tags=["系统"])
    def health() -> dict:
        return {"code": 0, "message": "success", "data": {"status": "ok"}}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
