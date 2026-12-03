from sqlalchemy.ext.asyncio import AsyncSession
from .schemas import PermissionSearchParams, PermissionCreate, PermissionUpdate
from sqlalchemy import or_, select
from app.core.customException import ConflictError, NotFoundError
from app.features.permissions.models import Permission

async def _commit_and_refresh(session: AsyncSession, permission: Permission) -> Permission:

    await session.commit()
    await session.refresh(permission)
    return permission

async def get_permissions(params: PermissionSearchParams, session: AsyncSession) -> list[Permission]:
    conditions = []
    if params.keyword:
        conditions.append(or_(Permission.name.like(f"%{params.keyword}%"), Permission.code.like(f"%{params.keyword}%")))
    if params.type:
        conditions.append(Permission.type == params.type)
    stmt = select(Permission).where(*conditions).order_by(Permission.id.desc())
    items = list((await session.scalars(stmt)).all())
    return items

async def create_permission(payload: PermissionCreate, session: AsyncSession) -> Permission:
    permission = Permission(**payload.model_dump())
    session.add(permission)
    await session.flush()
    return await _commit_and_refresh(session, permission)

async def delete_permission(id: int, session: AsyncSession) -> None:
    permission = await session.get(Permission, id)
    if not permission:
        raise NotFoundError(detail = 'permission not found')
    session.delete(permission)
    await session.commit()
    

async def update_permission(id: int, payload: PermissionUpdate, session: AsyncSession) -> Permission:
    permission = await session.get(Permission, id)
    if not Permission:
        raise NotFoundError(detail = 'permission not found')
    if payload.parent_id:
        permission.parent_id = payload.parent_id
    if payload.name:
        permission.name = payload.name
    if payload.code:
        permission.code = payload.code
    permission.description = payload.description
    
    return await _commit_and_refresh(session, permission)
