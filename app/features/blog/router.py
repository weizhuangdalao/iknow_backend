'''
展示博客的路由不需要校验token, 供所有用户访问
'''
from fastapi import APIRouter, status, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession
from app.features.auth.dependence import access_token_bearer, AccessTokenBearerDep
from app.features.blog.schemas import BlogRead, BlogCreateAndUpdate, BlogPage, BlogSearch
from app.features.blog import service
from typing import Annotated
from app.db.session import get_session
from app.core.response import SuccessResponse
import uuid


SessionDep = Annotated[AsyncSession, Depends(get_session)]

blogs_router = APIRouter(prefix="/blogs")


@blogs_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[BlogRead],
    summary="创建博客",
) 
async def create_blog(blogPayload: BlogCreateAndUpdate, session: SessionDep, auth: AccessTokenBearerDep ):
    current_user = auth["user"]
    item = await service.create_blog(session, blogPayload, current_user)
    return SuccessResponse(
        data = BlogRead.model_validate(item).model_copy(
            update={"tags": blogPayload.tags or []}
        )
    )

@blogs_router.post(
    "/list",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[BlogPage],
    summary="分页查询博客",
)
async def get_blog_list(
    searchPayload: BlogSearch,
    session: SessionDep,
):
    items, total = await service.get_blog_list(session, searchPayload)
    # 一次性把本页所有博客的标签查出来，避免列表里 N+1
    tagMap = await service.get_blog_tags_map(session, [item.blog_id for item in items])
    return SuccessResponse(
        data = BlogPage(
            list=[
                BlogRead.model_validate(item).model_copy(
                    update={"tags": tagMap.get(item.blog_id, [])}
                )
                for item in items
            ],
            total=total,
            page=searchPayload.page,
            page_size=searchPayload.page_size,
        )
    )

@blogs_router.get(
    "/{blog_id}",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[BlogRead],
    summary="获取博客详情",
)
async def get_blog_detail(
    blog_id: Annotated[uuid.UUID, Path()],
    session: SessionDep,
):
    item, tagList = await service.get_blog_detail(session, blog_id)
    return SuccessResponse(
        data = BlogRead.model_validate(item).model_copy(
            update={"tags": [i.tag_id for i in tagList]}
        )
    )
    
@blogs_router.patch(
    "/{blog_id}",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[BlogRead],
    summary="更新博客",
)
async def update_blog(
    blog_id: Annotated[uuid.UUID, Path()],
    blogPayload: BlogCreateAndUpdate,
    session: SessionDep,
    auth: AccessTokenBearerDep
):
    item = await service.update_blog(session, blog_id, blogPayload)
    return SuccessResponse(
        data = BlogRead.model_validate(item).model_copy(
            update={"tags": blogPayload.tags or []}
        )
    )

@blogs_router.delete(
    "/{blog_id}",
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[None],
    summary="删除博客",
)
async def delete_blog(
    blog_id: Annotated[uuid.UUID, Path()],
    session: SessionDep,
    auth: AccessTokenBearerDep
):
    await service.delete_blog(session, blog_id)
    return SuccessResponse(
        message="删除成功",
        data = None
    )
