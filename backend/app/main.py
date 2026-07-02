"""
FastAPI 应用入口

初始化 FastAPI 实例，配置中间件、注册路由。
作为整个 B2B 智能采购协同平台的 HTTP 入口。

启动方式：
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
"""

from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.core.database import engine
from app.models.base import Base

# 导入所有 ORM 模型，确保 Base.metadata 包含全部表定义
# 新增模型时，在此处添加 import 即可被自动建表
from app.models.enterprise import Enterprise  # noqa: F401
from app.models.user import User              # noqa: F401
from app.models.procurement import RfqRequest  # noqa: F401


# ==================== 应用生命周期管理 ====================
@asynccontextmanager
async def lifespan(application: FastAPI):
    """
    应用启动与关闭时的生命周期事件。

    - startup: 自动创建数据库表（开发便利，生产环境应使用 Alembic 迁移）
    - shutdown: 释放数据库连接池资源
    """
    # --- 启动阶段 ---
    print(f"🚀 {settings.app_name} v{settings.app_version} 正在启动...")
    print(f"   调试模式: {'开启' if settings.debug else '关闭'}")
    print(f"   数据库: {settings.db_host}:{settings.db_port}/{settings.db_name}")
    print(f"   AI 接口: {settings.ai_base_url} (模型: {settings.ai_model})")

    # 自动建表：根据 ORM 模型创建所有未存在的表
    # ⚠️ 生产环境建议替换为 Alembic 迁移：alembic upgrade head
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # 验证数据库连接
        result = await conn.execute(text("SELECT 1"))
        result.scalar()
    print("   ✅ 数据库连接正常，表结构已就绪")

    yield  # 应用运行中

    # --- 关闭阶段 ---
    from app.ai.client import close_ai_client
    await close_ai_client()
    await engine.dispose()
    print(f"🛑 {settings.app_name} 已关闭，数据库连接池已释放")


# ==================== 创建 FastAPI 实例 ====================
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="基于AI大模型的B2B电商智能采购与协同系统 API",
    docs_url="/docs",          # Swagger UI 文档地址
    redoc_url="/redoc",        # ReDoc 文档地址
    lifespan=lifespan,
)


# ==================== CORS 跨域中间件 ====================
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,   # 允许的前端地址
    allow_credentials=True,                 # 允许携带 Cookie
    allow_methods=["*"],                    # 允许所有 HTTP 方法
    allow_headers=["*"],                    # 允许所有请求头
)


# ==================== 健康检查路由 ====================
@app.get("/ping", tags=["系统"])
async def ping():
    """
    健康检查接口

    用于验证服务是否正常运行，可被负载均衡器、监控系统调用。
    """
    return {
        "status": "ok",
        "message": "pong",
        "app": settings.app_name,
        "version": settings.app_version,
        "timestamp": datetime.now().isoformat(),
    }


# ==================== 路由注册 ====================
from app.api import auth, ai_procurement

app.include_router(auth.router, prefix="/api/auth", tags=["认证与用户"])
app.include_router(ai_procurement.router, prefix="/api/ai", tags=["AI智能采购"])

# 后续模块在此处追加：
# from app.api import products, orders
# app.include_router(products.router, prefix="/api/products", tags=["商品"])
# app.include_router(orders.router, prefix="/api/orders", tags=["订单"])
