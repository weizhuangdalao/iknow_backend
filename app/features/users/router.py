"""HTTP 路由层：只做三件事——声明契约、注入依赖、调用 service。

任何 if/else 业务判断都不该出现在这里。
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ProblemDetail
from app.db.session import get_session
from app.features.users import service
from app.features.users.schemas import (
    PageParamsDep,
    UserCreate,
    UserPage,
    UserRead,
    UserUpdate,
)

# feature 自带前缀，聚合层只负责汇总；这样每个模块可以独立搬到别的版本里。
users_router = APIRouter(prefix="/users")

SessionDep = Annotated[AsyncSession, Depends(get_session)]

# 显式声明错误响应，前端的 OpenAPI 代码生成器才能生成对应的错误类型。
ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    404: {"model": ProblemDetail, "description": "用户不存在"},
    409: {"model": ProblemDetail, "description": "邮箱唯一约束冲突"},
    422: {"model": ProblemDetail, "description": "请求体 / 参数校验失败"},
}


@users_router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses=ERROR_RESPONSES,
    summary="创建用户",
)
async def create_user(payload: UserCreate, session: SessionDep) -> Any:
    return await service.create_user(session, payload)


@users_router.get(
    "",
    response_model=UserPage,
    responses=ERROR_RESPONSES,
    summary="分页查询用户列表",
)
async def list_users(session: SessionDep, params: PageParamsDep) -> UserPage:
    items, total = await service.list_users(session, params)
    return UserPage(
        items=[UserRead.model_validate(item) for item in items],
        total=total,
        page=params.page,
        page_size=params.page_size,
    )


@users_router.get(
    "/{user_id}",
    response_model=UserRead,
    responses=ERROR_RESPONSES,
    summary="查询单个用户",
)
async def get_user(user_id: Annotated[int, Path(ge=1)], session: SessionDep) -> Any:
    return await service.get_user(session, user_id)


@users_router.patch(
    "/{user_id}",
    response_model=UserRead,
    responses=ERROR_RESPONSES,
    summary="局部更新用户",
)
async def update_user(
    user_id: Annotated[int, Path(ge=1)], payload: UserUpdate, session: SessionDep
) -> Any:
    return await service.update_user(session, user_id, payload)


@users_router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    responses=ERROR_RESPONSES,
    summary="删除用户",
)
async def delete_user(user_id: Annotated[int, Path(ge=1)], session: SessionDep) -> None:
    await service.delete_user(session, user_id)
