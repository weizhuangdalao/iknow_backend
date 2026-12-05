
from __future__ import annotations

from sqlalchemy import func, select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.customException import ConflictError, NotFoundError
from app.features.users.models import User, UserRole
from app.features.users.schemas import SearchUser, UserCreate, UserUpdate
from app.utils.passwordHash import hash_password
from app.features.users.models import User


async def _commit_and_refresh(session: AsyncSession, user: User) -> User:
    """提交事务并读回数据库生成的值（id、created_at、updated_at）。

    server_default 是 MySQL 侧的 NOW()，SQLAlchemy 本地并不知道具体值，
    所以必须 refresh 一次，否则响应里的 created_at 会是 None。
    """
    await session.commit()
    await session.refresh(user)
    return user


async def create_user(session: AsyncSession, payload: UserCreate, current_user: User) -> User:
    
    exists = await session.scalar(
        select(func.count()).select_from(User).where(User.user_name == payload.user_name)
    )
    if exists:
        raise ConflictError(f"用户名 {payload.user_name} 已被使用")

    user = User(**payload.model_dump())
    user.password = hash_password(user.password)
    session.add(user)
    await session.flush()  # 发出 INSERT、拿到自增 id，但事务尚未提交
    if payload.role_ids is not None:
        session.add_all(
            UserRole(user_id=user.id, role_id=role_id, assigned_by=current_user.id) for role_id in payload.role_ids
        )
    return await _commit_and_refresh(session, user)


async def get_user_for_userid(session: AsyncSession, user_id: int) -> User:
    user = await session.get(User, user_id)
    if user is None:
        raise NotFoundError(f"用户 {user_id} 不存在")
    return user

async def get_user_role_ids(session: AsyncSession, user_id: int) -> list[UserRole]:
    stmt = select(UserRole).where(UserRole.user_id == user_id)
    return (await session.scalars(stmt)).all()

async def list_users(session: AsyncSession, payload: SearchUser) -> tuple[list[User], int]:
    # 两次查询：一次 count 给前端算总页数，一次取当前页数据。
    total = await session.scalar(select(func.count()).select_from(User))

    stmt = (
        select(User)
        .order_by(User.id.desc())
        .offset(payload.offset)
        .limit(payload.page_size)
    )
    # 单表查询没有关联加载，因此不存在 N+1。
    # 将来给 User 加关联集合时，列表接口必须显式 selectinload / joinedload。
    items = list((await session.scalars(stmt)).all())
    return items, int(total or 0)


async def update_user(session: AsyncSession, user_id: int, payload: UserUpdate, current_user: User) -> User:
    user = await get_user_for_userid(session, user_id)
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
        if name == "password":
            value = hash_password(value)
        
        if name == "role_ids":
            await session.execute(
                delete(UserRole).where(UserRole.user_id == user_id)
            )
            session.add_all(
                UserRole(user_id=user.id, role_id=role_id, assigned_by=current_user.id) for role_id in payload.role_ids
            )
            continue
        
        setattr(user, name, value)
    return await _commit_and_refresh(session, user)


async def delete_user(session: AsyncSession, user_id: int) -> User:
    user = await get_user_for_userid(session, user_id)
    await session.execute(
        delete(UserRole).where(UserRole.user_id == user_id)
    )
    await session.delete(user)
    await session.commit()
    return user
