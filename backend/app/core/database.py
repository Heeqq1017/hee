"""
异步数据库引擎与会话管理

基于 SQLAlchemy 2.0 异步模式 + aiomysql 驱动，提供：
1. 异步引擎（AsyncEngine）— 连接池管理
2. 异步会话工厂（async_sessionmaker）— 创建数据库会话
3. get_db 依赖注入 — 供 FastAPI 路由使用，自动管理会话生命周期
"""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from typing import AsyncGenerator

from app.config import settings


# ==================== 创建异步引擎 ====================
# pool_pre_ping=True：每次从连接池取出连接前先执行 SELECT 1 检测连接是否存活
# pool_recycle=3600：每小时回收一次连接，防止 MySQL 8小时空闲断连
# echo=True 仅在调试模式下开启，会打印所有 SQL 语句
engine: AsyncEngine = create_async_engine(
    settings.async_database_url,
    echo=settings.debug,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=10,          # 连接池常驻连接数
    max_overflow=20,       # 连接池最大溢出连接数（高峰时最多 30 个连接）
)


# ==================== 异步会话工厂 ====================
# expire_on_commit=False：提交后不自动过期属性，避免后续访问触发隐式懒加载
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ==================== FastAPI 依赖注入 ====================
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI 依赖注入函数，供路由和服务层使用。

    使用方式：
        @router.get("/example")
        async def example(db: AsyncSession = Depends(get_db)):
            ...

    行为：
    - 每个请求创建一个独立的 AsyncSession
    - 请求正常结束时自动 commit
    - 请求异常时自动 rollback
    - 无论成功失败，最终都会 close 会话
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
