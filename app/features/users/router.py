
from __future__ import annotations
from typing import Annotated, Any
from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.errors import ProblemDetail
from app.db.session import get_session
from app.features.users import service
from app.features.users.schemas import (
    # PageParamsDep,
    SearchUser,
    UserCreate,
    UserPage,
    UserRead,
    UserUpdate,
    UserReadWithRoleIds,
    UserRole,
)
from app.core.response import SuccessResponse
from app.features.auth.dependence import access_token_bearer, AccessTokenBearerDep

users_router = APIRouter(prefix="/users", dependencies=[access_token_bearer])

SessionDep = Annotated[AsyncSession, Depends(get_session)]

# 显式声明错误响应， OpenAPI 代码生成器才能生成对应的错误类型。文档显示
ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    404: {"model": ProblemDetail, "description": "用户不存在"},
    409: {"model": ProblemDetail, "description": "邮箱唯一约束冲突"},
    422: {"model": ProblemDetail, "description": "请求体 / 参数校验失败"},
}

@users_router.post(
    "",
    response_model=SuccessResponse[UserRead],
    status_code=status.HTTP_201_CREATED,
    responses=ERROR_RESPONSES,
    summary="创建用户",
)
async def create_user(payload: UserCreate, session: SessionDep, auth: AccessTokenBearerDep) -> SuccessResponse[UserRead]:
    current_user = auth["user"]
    user = await service.create_user(session, payload, current_user)
    return SuccessResponse(message="user created successfully", data=user)


@users_router.post(
    "/list",
    response_model=SuccessResponse[UserPage],
    responses=ERROR_RESPONSES,
    summary="分页查询用户列表",
)
async def list_users( payload: SearchUser, session: SessionDep) -> SuccessResponse[UserPage]:
    items, total = await service.list_users(session, payload)
    return SuccessResponse(data=UserPage(
        list=[UserRead.model_validate(item) for item in items],
        total=total,
        page=payload.page,
        page_size=payload.page_size,
    ))


@users_router.get(
    "/{user_id}",
    response_model=SuccessResponse[UserReadWithRoleIds],
    responses=ERROR_RESPONSES,
    summary="查询单个用户",
)
async def get_user_detail(user_id: Annotated[int, Path(ge=1)], session: SessionDep) -> Any:
    user = await service.get_user_for_userid(session, user_id)
    role_ids = await service.get_user_role_ids(session, user_id)
    data = UserRead.model_validate(user).model_dump()
    data.update({"roles": [UserRole.model_validate(item).model_dump() for item in role_ids]})
    return SuccessResponse(data=UserReadWithRoleIds.model_validate(data))


@users_router.patch(
    "/{user_id}",
    response_model=SuccessResponse[UserRead],
    responses=ERROR_RESPONSES,
    summary="更新用户",
)
async def update_user(
    user_id: Annotated[int, Path(ge=1)], payload: UserUpdate, session: SessionDep, auth: AccessTokenBearerDep
) -> Any:
    current_user = auth["user"]
    user = await service.update_user(session, user_id, payload, current_user)
    return SuccessResponse(message="user updated successfully", data=user)


@users_router.delete(
    "/{user_id}",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse,
    responses=ERROR_RESPONSES,
    summary="删除用户",
)
async def delete_user(user_id: Annotated[int, Path(ge=1)], session: SessionDep) -> SuccessResponse:
    user = await service.delete_user(session, user_id)
    return SuccessResponse(message=f"user {user.user_name} deleted successfully")
