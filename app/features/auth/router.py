from __future__ import annotations
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from app.features.auth.schemas import AuthToken
from app.db.session import get_session
from app.features.auth.service import get_user
from app.core.response import SuccessResponse
from app.utils.autojwt import encode_jwt
from datetime import datetime, timedelta, UTC
from app.core.config import settings
from app.core.customException import ExpiredError
from app.features.auth.dependence import AccessTokenBearerDep, RefreshTokenBearerDep, access_token_bearer
import uuid
from app.db.redis import add_jti_to_blacklist


auth_router = APIRouter(prefix="/auth")
SessionDep = Annotated[AsyncSession, Depends(get_session)]



def get_token(payload: dict, expires_delta: timedelta | None = None, refresh: bool = False):
    if expires_delta:
        exp = datetime.now(UTC) + expires_delta
    else:
        exp = datetime.now(UTC) + timedelta(minutes=15)
    
    payload['jti'] = str(uuid.uuid4())
    payload['refresh'] = refresh
    payload['exp'] = exp
    
    token = encode_jwt(payload)
    
    return token
# Swagger 登录接口
@auth_router.post("/token", response_model=AuthToken, summary="获取登录凭证(Swagger文档使用)")
async def swagger_login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep):
    user = await get_user(session, form_data)
    
    token = get_token(
        {"sub": str(user.id)}, 
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
    return AuthToken(access_token=token)

# 业务登录
@auth_router.post("/login", response_model=SuccessResponse[AuthToken], summary="登录")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep):
    user = await get_user(session, form_data)
    
    token = get_token(
        {"sub": str(user.id)}, 
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
    refresh_token = get_token(
        {"sub": str(user.id)}, 
        timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES),
        refresh=True
    )
    return SuccessResponse(message="登录成功", data=AuthToken(access_token=token, refresh_token=refresh_token))

# 刷新令牌获取新的访问令牌
@auth_router.get("/refresh_token", response_model=SuccessResponse[AuthToken], summary="刷新令牌")
async def refresh_token(token_info: RefreshTokenBearerDep):
    print(f"token_info: {token_info}")
    exp_time = token_info["exp"]
    if datetime.fromtimestamp(exp_time, UTC) > datetime.now(UTC):
        accessToken =  get_token(
            {"sub": token_info["sub"]}, 
            timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        return SuccessResponse(message="刷新令牌成功", data=AuthToken(access_token=accessToken))
    
    raise ExpiredError(f"刷新令牌错误或已过期")

# 退出登录
@auth_router.post("/logout", response_model=SuccessResponse, dependencies=[access_token_bearer], summary="退出登录")
async def logout(current_user: AccessTokenBearerDep):
    token_payload = current_user["token_payload"]
    jti = token_payload["jti"]
    
    await add_jti_to_blacklist(jti)
    
    return SuccessResponse(message="退出登录成功", data=None)
    

@auth_router.get("/me", dependencies=[access_token_bearer], summary="获取当前用户信息")
async def me(current_user: AccessTokenBearerDep):
    return {"user_name": current_user.user_name}