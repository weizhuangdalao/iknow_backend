from __future__ import annotations
from fastapi import Depends
from fastapi.requests import HTTPConnection
from fastapi.security import OAuth2PasswordBearer
from typing import Annotated, Coroutine
from sqlalchemy.ext.asyncio import AsyncSession
from app.features.users.models import User
from app.utils.autojwt import decode_jwt
from app.db.session import get_session
from app.features.auth.service import get_user_for_id
from app.core.customException import NotFoundError, ExpiredError, BusinessRuleError, UnauthorizedError
from app.db.redis import is_jti_blacklisted
from typing import Literal
import jwt


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)
SessionDep = Annotated[AsyncSession, Depends(get_session)]

async def get_current_user_from_access(token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep):

    payload = valid_token(token, "access")
    
    if payload["refresh"]:
        raise BusinessRuleError(f"请使用访问令牌")
    
    if await is_jti_blacklisted(payload["jti"]):
        raise UnauthorizedError(f"访问令牌已被禁止, 请获取新令牌")
    
    user = await get_user_for_id(session, int(payload["sub"]))
    if user is None or user.is_active == 0:
        raise NotFoundError(f"用户不存在或已被禁用")
    
    return {"user": user, "token_payload": payload}

async def get_refresh_token_details(token: Annotated[str, Depends(oauth2_scheme)]):
    payload = valid_token(token, "refresh")
    
    if not payload["refresh"]:
        raise BusinessRuleError(f"请使用刷新令牌")
    return payload

def valid_token(token: str | None, token_type: Literal["access", "refresh"]) -> dict:
    if token is None:
        raise UnauthorizedError(f"未提供令牌")
    
    try:
        payload = decode_jwt(token)
    except jwt.ExpiredSignatureError as exc:
        if token_type == 'access':
            raise ExpiredError(f"访问令牌已过期, 请使用刷新令牌获取新访问令牌")
        else:
            raise ExpiredError(f"刷新令牌已过期, 请重新登录", "refresh_token_expired")
    
    return payload

AccessTokenBearerDep = Annotated[dict, Depends(get_current_user_from_access)]
access_token_bearer = Depends(get_current_user_from_access)
RefreshTokenBearerDep = Annotated[dict, Depends(get_refresh_token_details)]

