"""业务逻辑层：只认识「领域对象」和「领域异常」，不认识 HTTP。

好处：同一段逻辑可以被 HTTP 路由、后台任务、CLI 复用；
测试也可以直接调 service，而不必每次都走一遍网络。
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError
from app.features.users.models import User
from app.features.users.schemas import PageParams, UserCreate, UserUpdate


async def _commit_and_refresh(session: AsyncSession, user: User) -> User:
    """提交事务并读回数据库生成的值（id、created_at、updated_at）。

    server_default 是 MySQL 侧的 NOW()，SQLAlchemy 本地并不知道具体值，
    所以必须 refresh 一次，否则响应里的 created_at 会是 None。
    """
    await session.commit()
    await session.refresh(user)
    return user


async def create_user(session: AsyncSession, payload: UserCreate) -> User:
    # 先查重：给调用方一个可读的 409，而不是让 MySQL 抛 1062 变成 500。
    # 注意唯一索引仍是最终防线，这里的预检查只是改善错误语义（并发下仍可能竞态）。
    exists = await session.scalar(
        select(func.count()).select_from(User).where(User.email == payload.email)
    )
    if exists:
        raise ConflictError(f"邮箱 {payload.email} 已被使用")

    user = User(**payload.model_dump())
    session.add(user)
    await session.flush()  # 发出 INSERT、拿到自增 id，但事务尚未提交
    return await _commit_and_refresh(session, user)


async def get_user(session: AsyncSession, user_id: int) -> User:
    user = await session.get(User, user_id)
    if user is None:
        raise NotFoundError(f"用户 {user_id} 不存在")
    return user


async def list_users(session: AsyncSession, params: PageParams) -> tuple[list[User], int]:
    # 两次查询：一次 count 给前端算总页数，一次取当前页数据。
    total = await session.scalar(select(func.count()).select_from(User))

    stmt = (
        select(User)
        .order_by(User.id.desc())  # 稳定排序，否则翻页时可能重复或漏项
        .offset(params.offset)
        .limit(params.page_size)
    )
    # 单表查询没有关联加载，因此不存在 N+1。
    # 将来给 User 加关联集合时，列表接口必须显式 selectinload / joinedload。
    items = list((await session.scalars(stmt)).all())
    return items, int(total or 0)


async def update_user(session: AsyncSession, user_id: int, payload: UserUpdate) -> User:
    user = await get_user(session, user_id)
    # exclude_unset 是 PATCH 的灵魂：没传的字段不进 changes，就不会被覆盖成默认值。
    changes = payload.model_dump(exclude_unset=True)

    new_email = changes.get("email")
    if new_email is not None:
        duplicate = await session.scalar(
            select(func.count())
            .select_from(User)
            .where(User.email == new_email, User.id != user_id)
        )
        if duplicate:
            raise ConflictError(f"邮箱 {new_email} 已被使用")

    for name, value in changes.items():
        setattr(user, name, value)
    return await _commit_and_refresh(session, user)


async def delete_user(session: AsyncSession, user_id: int) -> None:
    user = await get_user(session, user_id)
    await session.delete(user)
    await session.commit()
