from fastapi import APIRouter, Path, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_session
from typing import Annotated, Any
from app.core.response import SuccessResponse
from app.core.errors import ProblemDetail
from app.features.auth.dependence import access_token_bearer, AccessTokenBearerDep
from app.features.role.schemas import (
    RoleCreate, 
    RoleRead, 
    RolesPage, 
    SearchRole, 
    RoleUpdate, 
    RoleReadWithPermissions,
    RolePermission
)
from app.features.role import service

role_router = APIRouter(prefix="/role", dependencies=[access_token_bearer])
SessionDep = Annotated[AsyncSession, Depends(get_session)]

# 显式声明错误响应， OpenAPI 代码生成器才能生成对应的错误类型。文档显示
ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    404: {"model": ProblemDetail, "description": "角色不存在"},
    409: {"model": ProblemDetail, "description": "角色名称唯一约束冲突"},
    422: {"model": ProblemDetail, "description": "请求体 / 参数校验失败"},
}

@role_router.post(
    "",
    response_model=SuccessResponse[RoleRead],
    status_code=status.HTTP_201_CREATED,
    responses=ERROR_RESPONSES,
    summary="创建角色",
)
async def create_role(payload: RoleCreate, session: SessionDep, auth: AccessTokenBearerDep) -> SuccessResponse[RoleRead]:
    current_user = auth["user"]
    role = await service.create_role(session, payload, current_user)
    return SuccessResponse[RoleRead](message="role created successfully", data=role)

@role_router.get(
    "/{id}",
    response_model=SuccessResponse[RoleReadWithPermissions],
    status_code=status.HTTP_200_OK,
    responses=ERROR_RESPONSES,
    summary="获取角色详情",
)
async def get_role_detail(id: Annotated[int, Path()], session: SessionDep):
    role, permissions = await service.get_role_detail(session, id)
    data = RoleRead.model_validate(role).model_dump()
    data.update({"permissions": [RolePermission.model_validate(permission).model_dump() for permission in permissions]})
    return SuccessResponse[RoleReadWithPermissions](data=RoleReadWithPermissions.model_validate(data))

@role_router.post(
    "/list",
    response_model=SuccessResponse[RolesPage],
    status_code=status.HTTP_200_OK,
    responses=ERROR_RESPONSES,
    summary="获取角色列表",
)
async def get_role_list(payload:SearchRole,  session: SessionDep) -> SuccessResponse[RolesPage]:
    items, total = await service.get_role_list(session, payload)
    return SuccessResponse[RolesPage](data=RolesPage(
        list=[RoleRead.model_validate(item) for item in items],
        total=total,
        page=payload.page,
        page_size=payload.page_size,
    ))

@role_router.post(
    "/all",
    response_model=SuccessResponse[list[RoleRead]],
    status_code=status.HTTP_200_OK,
    responses=ERROR_RESPONSES,
    summary="获取所有角色",
)
async def get_all_roles(session: SessionDep) -> SuccessResponse[list[RoleRead]]:
    roles = await service.get_all_roles(session)
    return SuccessResponse[list[RoleRead]](data=roles)

@role_router.delete(
    "/{id}",
    response_model=SuccessResponse[None],
    status_code=status.HTTP_200_OK,
    responses=ERROR_RESPONSES,
    summary="删除角色",
)
async def delete_role(id: Annotated[int, Path()], session: SessionDep) -> SuccessResponse[None]:
    await service.delete_role(session, id)
    return SuccessResponse[None](message="role deleted successfully")

@role_router.patch(
    "/{id}",
    response_model=SuccessResponse[RoleRead],
    status_code=status.HTTP_200_OK,
    responses=ERROR_RESPONSES,
    summary="更新角色",
)
async def update_role(id: Annotated[int, Path()],  payload: RoleUpdate, session: SessionDep, auth: AccessTokenBearerDep) -> SuccessResponse[RoleRead]:
    current_user = auth["user"]
    role = await service.update_role(session, id, payload, current_user)
    return SuccessResponse[RoleRead](message="role updated successfully", data=role)
