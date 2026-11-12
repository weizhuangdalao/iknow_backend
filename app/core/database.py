
from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.core.config import settings

from typing import Any

_url = settings.database_url

def _pool_options() -> dict[str, Any]:
    return {
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_recycle": settings.DB_POOL_RECYCLE,  # 躲开 MySQL / 代理层的空闲断连
    }

engine = create_async_engine(
    _url,
    echo=settings.DB_ECHO,
    pool_pre_ping=True,  # 取连接前探活，DB 重启后不会拿到死连接
    **_pool_options(),
)

SessionFactory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

async def get_session() -> AsyncIterator[AsyncSession]:
    """请求级 Session：正常退出统一 commit，任何异常统一 rollback，async with 保证归还连接。"""
    async with SessionFactory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        else:
            await session.commit()