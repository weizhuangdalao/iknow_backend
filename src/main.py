from fastapi import FastAPI

from contextlib import asynccontextmanager
from src.db.main import init_db

from src.routers.news import news_router
from src.routers.user import user_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

version = "v1"
app = FastAPI(
    version=version,
    title="FastAPI Demo",
    description="A simple FastAPI demo",
    lifespan=lifespan,
)

def get_prefix(resource: str, version: str = version) -> str:
    return f"/api/{version}/{resource}"

app.include_router(news_router, prefix=get_prefix("news"), tags=["news"])
app.include_router(user_router, prefix=get_prefix("user"), tags=["user"])
