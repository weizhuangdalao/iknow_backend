
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.main import get_session
from src.schemas.user import UserRegister
from src.crud.user import get_user_by_username, create_user, create_token

user_router = APIRouter()

@user_router.post("/register")
async def register(user: UserRegister, session: AsyncSession = Depends(get_session)):
    existing_user = await get_user_by_username(user.username, session)
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户已存在")

    new_user = await create_user(user, session)
    token = await create_token(new_user.id, session)
    return {
        "code": 200,
        "message": "注册成功",
        "data": {
            "token": token,
            "userInfo": {
                "id": new_user.id,
                "username": new_user.username,
                "email": new_user.email,
            }
        }
    }
    