from sqlalchemy import select, func, or_, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.customException import ConflictError, NotFoundError
from app.features.tags.schemas import TagCreateAndUpdate, TagRead, TagSearch, TagsPage
from app.features.tags.models import Tags


async def _commit_and_refresh(session: AsyncSession, tag: Tags) -> Tags:

    await session.commit()
    await session.refresh(tag)
    return tag

async def create_tag(tag: TagCreateAndUpdate, session: AsyncSession) -> Tags:
    exist = await session.scalar(
        select(func.count()).select_from(Tags).where(
            or_(Tags.title == tag.title, Tags.sub_title == tag.sub_title)
        )
    )
    if exist:
        raise ConflictError(detail="该标签标题或子标题已存在，请检查标签标题或子标题是否重复")
    tag_orm = Tags(**tag.model_dump())
    session.add(tag_orm)
    await session.flush()
    return await _commit_and_refresh(session, tag_orm)

async def get_tag_list(search: TagSearch, session: AsyncSession) -> tuple[list[TagRead], int]:
    # title 为 None 时不能拼 LIKE 条件：LIKE NULL 恒为 NULL，count 会是 0、列表也会空
    filters = []
    if search.title:
        filters.append(Tags.title.like(f"%{search.title}%"))

    total = await session.scalar(
        select(func.count()).select_from(Tags).where(*filters)
    )

    stmt = (
        select(Tags)
        .where(*filters)
        .order_by(Tags.id.desc())
        .offset(search.offset)
        .limit(search.page_size)
    )
    tags = list((await session.scalars(stmt)).all())
    return tags, int(total or 0)

async def get_all_tags(session: AsyncSession) -> list[Tags]:
    return list((await session.scalars(select(Tags))).all())

async def update_tag(id: int, tag: TagCreateAndUpdate, session: AsyncSession) -> Tags:
    item = await session.get(Tags, id)
    if not item:
        raise NotFoundError("标签不存在")
    # 形参 tag 是请求体，不能直接拿它当 ORM 对象用；
    # exclude_unset 让 PATCH 只覆盖真正传上来的字段
    data = tag.model_dump(exclude_unset=True)
    if data.get("title"):
        item.title = data["title"]
    if data.get("sub_title"):
        item.sub_title = data["sub_title"]
    if data.get("description") is not None:
        item.description = data["description"]
    return await _commit_and_refresh(session, item)

async def delete_tag(id: int, session: AsyncSession) -> None:
    tag = await session.get(Tags, id)
    if not tag:
        raise NotFoundError("标签不存在")
    await session.delete(tag)
    await session.commit()
    return None
