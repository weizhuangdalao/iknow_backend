"""service 层单测：绕开 HTTP，直接验证业务规则与领域异常。

分层测试的意义：
- test_users_api.py 验证「HTTP 契约」（状态码、响应字段、错误格式）
- 这里验证「业务规则」（查重、局部更新、删除后不可见）
出问题时能立刻定位是哪一层坏了。
"""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError
from app.features.users import service
from app.features.users.schemas import PageParams, UserCreate, UserUpdate


async def test_crud_lifecycle_directly(db_session: AsyncSession) -> None:
    created = await service.create_user(
        db_session, UserCreate(email="svc@example.com", display_name="直调")
    )
    assert created.id > 0
    assert created.created_at is not None, "server_default 必须 refresh 后才能读到"

    found = await service.get_user(db_session, created.id)
    assert found.email == "svc@example.com"

    items, total = await service.list_users(db_session, PageParams(page=1, page_size=10))
    assert total == 1
    assert items[0].id == created.id

    updated = await service.update_user(
        db_session, created.id, UserUpdate(display_name="改名")
    )
    assert updated.display_name == "改名"
    assert updated.email == "svc@example.com"

    await service.delete_user(db_session, created.id)
    with pytest.raises(NotFoundError):
        await service.get_user(db_session, created.id)


async def test_create_duplicate_raises_conflict(db_session: AsyncSession) -> None:
    await service.create_user(
        db_session, UserCreate(email="dup2@example.com", display_name="甲")
    )
    with pytest.raises(ConflictError):
        await service.create_user(
            db_session, UserCreate(email="dup2@example.com", display_name="乙")
        )


async def test_update_email_conflict_raises(db_session: AsyncSession) -> None:
    first = await service.create_user(
        db_session, UserCreate(email="u1@example.com", display_name="甲")
    )
    await service.create_user(
        db_session, UserCreate(email="u2@example.com", display_name="乙")
    )
    with pytest.raises(ConflictError):
        await service.update_user(
            db_session, first.id, UserUpdate(email="u2@example.com")
        )


async def test_missing_user_raises_not_found(db_session: AsyncSession) -> None:
    with pytest.raises(NotFoundError):
        await service.get_user(db_session, 999999)
    with pytest.raises(NotFoundError):
        await service.delete_user(db_session, 999999)
