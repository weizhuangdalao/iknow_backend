"""数据库引擎与请求级会话。

三个概念对前端同学最容易混淆：
- Engine：全局连接池（应用生命周期），进程里只建一次。
- Session：一次请求的工作单元 / 事务（请求生命周期），用完归还。
- commit：把本次事务的改动真正落库，由 service 层决定何时发生。
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings


def _pool_options() -> dict[str, Any]:
    return {
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_recycle": settings.DB_POOL_RECYCLE,  # 躲开 MySQL / 代理层的空闲断连
    }


# 引擎是惰性连接池：这里只是登记配置，第一次真正用到时才建立物理连接。
engine = create_async_engine(
    settings.database_url,
    echo=settings.DB_ECHO,
    pool_pre_ping=True,  # 取连接前探活，DB 重启后不会拿到死连接
    **_pool_options(),
)

# expire_on_commit=False：commit 后对象属性仍可读，避免触发额外 SELECT。
# autoflush=False：不让隐式 flush 打乱显式的事务边界。
SessionFactory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """请求级 Session：只负责「借出 / 归还 / 异常回滚」。

    这里刻意不 commit：提交时机属于业务语义，交给 service 显式调用。
    否则读接口也会白白发一次 COMMIT，且 commit 失败时响应已经开始返回，
    无法再转成规范的错误响应。
    """
    async with SessionFactory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def check_database() -> None:
    """就绪探针：拿一条连接执行 SELECT 1，验证「能连上且能查询」。"""
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))


async def dispose_engine() -> None:
    """应用关闭时优雅归还全部连接，避免 reload / 停机时连接泄漏。"""
    await engine.dispose()
