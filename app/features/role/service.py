from sqlalchemy import select, func, or_, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.customException import ConflictError, NotFoundError
from app.features.role.schemas import RoleCreate, RoleRead, SearchRole, RoleUpdate
from app.features.role.models import Role, RolePermission
from app.features.users.models import User


async def _commit_and_refresh(session: AsyncSession, role: Role) -> Role:

    await session.commit()
    await session.refresh(role)
    return role

async def create_role(session: AsyncSession, payload: RoleCreate, current_user: User) -> Role:
    exist = await session.scalar(
        select(func.count()).select_from(Role).where(Role.name == payload.name, Role.code == payload.code)
    )
    if exist:
        raise ConflictError(detail="该角色名称或编码都已存在，请检查角色名称和编码是否重复")
    
    role = Role(**payload.model_dump(exclude={"permission_ids"}))
    session.add(role)
    await session.flush()  # 发出 INSERT、拿到自增 id，但事务尚未提交
    if payload.permission_ids:
        session.add_all(
            [
                RolePermission(role_id=role.id, permission_id=pid, assigned_by=current_user.id)
                for pid in payload.permission_ids
            ]
        )
    return await _commit_and_refresh(session, role)

async def get_role_list(session: AsyncSession, payload: SearchRole) -> tuple[list[Role], int]:
    conditions = []
    if payload.keyword:
        like = f"%{payload.keyword}%"
        conditions.append(or_(Role.name.like(like), Role.code.like(like)))

    total = await session.scalar(
        select(func.count()).select_from(Role).where(*conditions)
    )

    stmt = (
        select(Role)
        .where(*conditions)
        .order_by(Role.id.desc())
        .offset(payload.offset)
        .limit(payload.page_size)
    )
    # 单表查询没有关联加载，因此不存在 N+1。
    # 将来给 User 加关联集合时，列表接口必须显式 selectinload / joinedload。
    items = list((await session.scalars(stmt)).all())
    return items, int(total or 0)

async def get_all_roles(session: AsyncSession) -> list[RoleRead]:
    stmt = select(Role).where(Role.is_active == True)
    return (await session.scalars(stmt)).all()

async def delete_role(session: AsyncSession, id: int) -> None:
    role = await session.get(Role, id)
    if role is None:
        raise NotFoundError(detail="该角色不存在")
    await session.execute(
        delete(RolePermission).where(RolePermission.role_id == role.id)
    )
    await session.delete(role)
    await session.commit()
    
async def update_role(session: AsyncSession, id: int, payload: RoleUpdate, current_user: User) -> Role:
    role = await session.get(Role, id)
    if role is None:
        raise NotFoundError(detail="该角色不存在")
    role.name = payload.name
    role.code = payload.code
    role.description = payload.description
    role.is_active = payload.is_active
    if payload.permission_ids is not None:
        await session.execute(
            delete(RolePermission).where(RolePermission.role_id == role.id)
        )
        session.add_all(
            [
                RolePermission(role_id=role.id, permission_id=pid, assigned_by=current_user.id)
                for pid in payload.permission_ids
            ]
        )
    return await _commit_and_refresh(session, role)

# 获取角色详情
async def get_role_detail(session: AsyncSession, id: int) -> tuple[RoleRead, list[RolePermission]]:
    role = await session.get(Role, id)
    if role is None:
        raise NotFoundError(detail="该角色不存在")
    permissions = await get_role_permissions(session, role.id)
    return role, permissions

# 通过角色ID获取角色权限
async def get_role_permissions(session: AsyncSession, role_id: int) -> list[RolePermission]:
    stmt = select(RolePermission).where(RolePermission.role_id == role_id)
    return (await session.scalars(stmt)).all()
    
