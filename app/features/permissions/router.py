from fastapi import APIRouter, status, Depends, Query
from .schemas import (
    PermissionItem, 
    PermissionSearchParams,
    PermissionCreate,
    PermissionUpdate,
    PermissionItemTree
)
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated
from app.core.response import SuccessResponse
from app.features.auth.dependence import access_token_bearer
from app.db.session import get_session
from app.features.permissions import service



permission_router = APIRouter(prefix='/permissions', tags=['权限'], dependencies=[access_token_bearer])
SessionDep = Annotated[AsyncSession, Depends(get_session)]

@permission_router.get(
    '',
    status_code=status.HTTP_200_OK, 
    response_model=SuccessResponse[list[PermissionItem]], 
    summary='获取所有权限'
)
async def get_permissions(params: Annotated[PermissionSearchParams, Query()], session: SessionDep):
    items = await service.get_permissions(params, session)
    print(f'items: [{[item.__dict__ for item in items]}]')
    return SuccessResponse(data=items)

@permission_router.get(
    '/tree',
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[list[PermissionItemTree]],
    summary='获取权限树'
)
async def get_permission_tree(params: Annotated[PermissionSearchParams, Query()], session: SessionDep):
    items = await service.get_permissions(params, session)
    tree_data = get_tree1(items)
    print(f'tree_data: [{tree_data}]')
    return SuccessResponse(data=tree_data)
    

@permission_router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[PermissionItem],
    summary='创建权限'
)
async def create_permission(payload: PermissionCreate, session: SessionDep):
    print(f'payload: {payload}')
    item = await service.create_permission(payload, session)
    return SuccessResponse(data=item)

@permission_router.patch(
    '/{id}',
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[PermissionItem],
    summary='更新权限'
)
async def update_permission(id: int, payload: PermissionUpdate, session: SessionDep):
    item = await service.update_permission(id, payload, session)
    return SuccessResponse(message='update success', data=item)

@permission_router.delete(
    '/{id}',
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[PermissionItem],
    summary='删除权限'
)
async def delete_permission(id: int, session: SessionDep):
    await service.delete_permission(id, session)
    return SuccessResponse(message='delete success')


def get_tree(items: list[PermissionItem]) -> list[PermissionItemTree]:
    map = {item.id: {**item.__dict__, 'children': []} for item in items}
    tree_data = []
    
    for item in items:
        if item.parent_id is None:
            tree_data.append(map[item.id])
        else:
            if map[item.parent_id] is not None:
                map[item.parent_id]['children'].append(map[item.id])
    
    return tree_data

def get_tree1(
    items: list[PermissionItem],
    parent_id: int | None = None,
    tree_data: list[PermissionItemTree] | None = None
) -> list[PermissionItemTree]:
    if tree_data is None:
        tree_data = []
    for i in items:
        if i.parent_id == parent_id:
            tree_data.append(i)
    
    for item in tree_data:
        item.children = []
        get_tree1(items, item.id, item.children)
    
    return tree_data