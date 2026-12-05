from fastapi import APIRouter

from app.features.users.router import users_router
from app.features.auth.router import auth_router
from app.features.role.router import role_router
from app.features.permissions.router import permission_router
from app.features.blog.router import blogs_router
from app.features.tags.router import tags_router
from app.features.upload.router import upload_router



api_router = APIRouter()
# users_router 自带 /users 前缀；聚合层只负责汇总和打 tag。
# 注意：include_router 不会把「父级依赖」继承给子路由，
# 将来加鉴权时，必须给每个需要保护的路由组显式挂 Depends。
api_router.include_router(users_router, tags=["users"])
api_router.include_router(auth_router, tags=["auth"])
api_router.include_router(role_router, tags=["role"])
api_router.include_router(permission_router, tags=["permissions"])
api_router.include_router(blogs_router, tags=["blog"])
api_router.include_router(tags_router, tags=["tags"])
api_router.include_router(upload_router, tags=["upload"])
