from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.user import User, UserToken
from src.utils.security import get_password_hash
import uuid
from datetime import datetime, timedelta

async def get_user_by_username(username: str, session: AsyncSession):
    statement = Select(User).where(User.username == username)

    result = await session.execute(statement)

    return result.scalar_one_or_none()

async def create_user(user: User, session: AsyncSession):
    user_dict = user.model_dump()

    user_dict["password"] = get_password_hash(user.password)

    new_user =User(**user_dict)
    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)
    return new_user

async def create_token(user_id: int, session: AsyncSession):
    token = uuid.uuid4()
    expires_at = datetime.now() + timedelta(days=7)

    statement = Select(UserToken).where(UserToken.user_id == user_id)

    result = await session.execute(statement)
    user_token = result.scalar_one_or_none()
    if user_token:
        user_token.token = token
        user_token.expires_at = expires_at
    else:
        new_user_token = UserToken(user_id=user_id, token=token, expires_at=expires_at)
        session.add(new_user_token)
        await session.commit()
    return token