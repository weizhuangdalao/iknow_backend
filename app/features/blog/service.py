
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.features.blog.schemas import BlogCreateAndUpdate, BlogSearch
from app.features.blog.models import Blogs, BlogTags
from app.features.users.models import User
from app.core.customException import NotFoundError
from datetime import datetime
import uuid


def _now() -> datetime:
    """表里的时间列是无时区 DATETIME，且 created_at/updated_at 由 MySQL
    CURRENT_TIMESTAMP 填充（服务器本地时间），发布时间必须用同一口径，
    否则同一行里会出现两种时区的时间。"""
    return datetime.now()


async def _commit_and_refresh(
    session: AsyncSession, blog: Blogs
) -> Blogs:
    await session.commit()
    await session.refresh(blog)
    return blog

async def create_blog(
    session: AsyncSession, blogPayload: BlogCreateAndUpdate, author: User
) -> Blogs:
    """创建博客"""
    blog = Blogs(**blogPayload.model_dump(exclude={"tags"}))
    blog.author_id = author.id
    # 直接以「已发布」状态创建时补上发布时间，否则 published_at 会一直是空
    if blog.is_published:
        blog.published_at = _now()
    session.add(blog)
    # 先 flush 拿到主键，才能写 blog_tags
    await session.flush()
    if blogPayload.tags:
        session.add_all(
            [BlogTags(blog_id=blog.blog_id, tag_id=tag_id) for tag_id in blogPayload.tags]
        )
    return await _commit_and_refresh(session, blog)

async def get_blog_list(
    session: AsyncSession, searchPayload: BlogSearch
) -> tuple[list[Blogs], int]:
    """分页查询博客"""
    print(f"searchPayload: {searchPayload}")
    conditions = []
    if searchPayload.title:
        conditions.append(Blogs.title.like(f"%{searchPayload.title}%"))
    if searchPayload.type:
        conditions.append(Blogs.type == searchPayload.type)
    if searchPayload.is_published is not None:
        conditions.append(
            Blogs.is_published == searchPayload.is_published
        )
    if searchPayload.tag_ids is not None:
        conditions.append(
            Blogs.blog_id.in_(
                select(BlogTags.blog_id).where(BlogTags.tag_id.in_(searchPayload.tag_ids))
            )
        )
    
    total = await session.scalar(
        select(func.count()).select_from(Blogs).where(*conditions)
    )
    
    stmt = (
        select(Blogs)
        .where(*conditions)
        # 没有排序时分页结果顺序不稳定，同一条可能出现在两页里
        .order_by(Blogs.created_at.desc(), Blogs.blog_id.desc())
        .offset(searchPayload.offset)
        .limit(searchPayload.page_size)
    )
    items = list((await session.scalars(stmt)).all())
    return items, int(total or 0)

async def get_blog_tags_map(
    session: AsyncSession, blog_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[int]]:
    """批量取 blog -> [tag_id]，避免列表里逐条查询"""
    if not blog_ids:
        return {}
    rows = (
        await session.scalars(
            select(BlogTags).where(BlogTags.blog_id.in_(blog_ids))
        )
    ).all()
    result: dict[uuid.UUID, list[int]] = {}
    for row in rows:
        result.setdefault(row.blog_id, []).append(row.tag_id)
    return result

async def get_blog_detail(
    session: AsyncSession, blog_id: uuid.UUID
) -> tuple[Blogs, list[BlogTags]]:
    """获取博客详情"""
    blog = await session.get(Blogs, blog_id)
    if blog is None:
        raise NotFoundError(detail="博客不存在")
    tagList = list((await session.scalars(
        select(BlogTags).where(BlogTags.blog_id == blog_id)
    )).all())
    
    return blog, tagList
    
async def update_blog(
    session: AsyncSession, blog_id: uuid.UUID, blogPayload: BlogCreateAndUpdate
) -> Blogs:
    """更新博客"""
    blog = await session.get(Blogs, blog_id)
    if blog is None:
        raise NotFoundError(detail="博客不存在")

    # exclude_unset：只改请求里真正出现的字段，避免把没传的 summary 清空
    data = blogPayload.model_dump(exclude_unset=True, exclude={"tags"})
    for field, value in data.items():
        setattr(blog, field, value)

    if data.get("is_published") is True and blog.published_at is None:
        blog.published_at = _now()
    elif data.get("is_published") is False:
        blog.published_at = None

    if blogPayload.tags is not None:
        await session.execute(
            delete(BlogTags).where(BlogTags.blog_id == blog_id)
        )
        session.add_all(
            [
                BlogTags(blog_id=blog_id, tag_id=tid)
                for tid in blogPayload.tags
            ]
        )   
    return await _commit_and_refresh(session, blog)

async def delete_blog(
    session: AsyncSession, blog_id: uuid.UUID
) -> None:
    """删除博客"""
    blog = await session.get(Blogs, blog_id)
    if blog is None:
        raise NotFoundError(detail="博客不存在")
    await session.execute(
        delete(BlogTags).where(BlogTags.blog_id == blog_id)
    )
    await session.delete(blog)
    await session.commit()
