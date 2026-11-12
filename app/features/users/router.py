from fastapi import APIRouter

users_router = APIRouter()

@users_router.get("/all")
async def get_all_users():
    return []