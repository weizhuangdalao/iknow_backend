from fastapi import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_session
from typing import Annotated, Any
from fastapi import Depends, status
from app.core.response import SuccessResponse
from app.core.errors import ProblemDetail
from app.features.auth.dependence import access_token_bearer, AccessTokenBearerDep
from app.features.tags.schemas import (
    TagCreateAndUpdate,
    TagRead,
    TagsPage,
    TagSearch,
)
from app.features.tags import service

tags_router = APIRouter(prefix="/tag")
SessionDep = Annotated[AsyncSession, Depends(get_session)]

@tags_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[TagRead],
    summary="创建标签",
)
async def create_tag(tag: TagCreateAndUpdate, session: SessionDep, auth: AccessTokenBearerDep):
    item = await service.create_tag(tag, session)
    return SuccessResponse[TagRead](data=TagRead.model_validate(item))

@tags_router.post(
    "/list",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[TagsPage],
    summary="查询标签列表",
)
async def get_tag_list(search: TagSearch, session: SessionDep):
    tags, total = await service.get_tag_list(search, session)
    return SuccessResponse[TagsPage](
        data=TagsPage(
            list=[TagRead.model_validate(item) for item in tags],
            total=total,
            page=search.page,
            page_size=search.page_size,
        ))
    
@tags_router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[list[TagRead]],
    summary="获取所有标签",
)
async def get_all_tags(session: SessionDep):
    tags = await service.get_all_tags(session)
    return SuccessResponse[list[TagRead]](data=[TagRead.model_validate(item) for item in tags])


@tags_router.patch(
    "/{id}",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[TagRead],
    summary="更新标签",
)
async def update_tag(id: int, tag: TagCreateAndUpdate, session: SessionDep, auth: AccessTokenBearerDep):
    item = await service.update_tag(id, tag, session)
    return SuccessResponse[TagRead](data=TagRead.model_validate(item))

@tags_router.delete(
    "/{id}",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[None],
    summary="删除标签",
)
async def delete_tag(id: int, session: SessionDep, auth: AccessTokenBearerDep):
    await service.delete_tag(id, session)
    return SuccessResponse(
        message="删除成功",
        data = None
    )
