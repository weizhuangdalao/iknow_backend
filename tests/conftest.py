"""测试基础设施：不联网、不污染数据库。

三层机制（对前端同学：相当于 supertest + jest.mock + 每次用例后还原数据库）：
1) ASGITransport        —— 直接把请求打进 ASGI app，不开端口、不走 TCP。
2) dependency_overrides —— 把 get_session 换成「测试事务里的 Session」。
3) 外层事务 + savepoint —— 业务代码的 commit 只释放 savepoint，
   fixture 退出时整体 rollback，数据库回到用例开始前的状态。
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import engine, get_session
from app.main import app


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    async with engine.connect() as conn:
        # 先显式开事务：一旦执行过语句，连接会 autobegin，就再也无法 begin 了。
        trans = await conn.begin()

        has_table = await conn.run_sync(lambda c: inspect(c).has_table("users"))
        if not has_table:
            pytest.fail("数据库里没有 users 表，请先执行 uv run alembic upgrade head")

        session = AsyncSession(
            bind=conn,
            expire_on_commit=False,
            autoflush=False,
            # 关键：业务层的 commit 只提交到 savepoint，不会真正提交外层事务。
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            if trans.is_active:
                await trans.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_get_session
    try:
        # httpx 0.28 起 AsyncClient(app=...) 已移除，必须显式传 ASGITransport。
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as async_client:
            yield async_client
    finally:
        app.dependency_overrides.clear()
