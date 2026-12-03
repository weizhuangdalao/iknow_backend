from __future__ import annotations
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.features.users.models import User
from app.core.customException import NotFoundError
from app.utils.passwordHash import check_password

async def get_user(session: AsyncSession, form_data: OAuth2PasswordRequestForm) -> User:
    stmt = select(User).where(User.user_name == form_data.username)
    
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    
    if user is None:
        
        raise NotFoundError(f"用户 {form_data.username} 不存在")
    
    if not check_password(form_data.password, user.password):
        
        raise NotFoundError(f"用户 {form_data.username} 密码错误")
    
    return user

async def get_user_for_id(session: AsyncSession, user_id: str) -> User:
    stmt = select(User).where(User.id == user_id)
    
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    
    if user is None:
        raise NotFoundError(f"用户 {user_id} 不存在")
    
    return user
