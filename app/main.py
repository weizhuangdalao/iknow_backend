"""ASGI 应用入口：组装路由、错误契约、生命周期与运维探针。"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from app.api.v1.api import api_router
from app.core.config import settings
from app.core.errors import ProblemDetail, register_exception_handlers
from app.db.session import check_database, dispose_engine
from app.db.redis import check_redis, dispose_redis



@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """lifespan = 应用的挂载 / 卸载钩子（类比前端组件的 mount / unmount）。

    启动阶段不做 I/O：引擎是惰性连接池；关闭阶段必须 dispose，
    否则热重载和多 worker 停机会留下未归还的连接。
    """
    try:
        await check_redis()
        print("Redis connected redistribution ❤❤")
        yield
    finally:
        await dispose_engine()
        print("Database engine disposed")
        await dispose_redis()
        print("Redis client closed")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.1.0",
    lifespan=lifespan,
)
register_exception_handlers(app)
app.include_router(api_router, prefix="/api/v1")
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/healthz", tags=["ops"], summary="存活探针：进程还活着吗")
async def healthz() -> dict[str, str]:
    # 存活探针不碰数据库：DB 挂了进程也该继续存活，由编排系统判断是否重启。
    return {"status": "ok"}


@app.get(
    "/readyz",
    tags=["ops"],
    summary="就绪探针：能不能正常接流量",
    responses={503: {"model": ProblemDetail}},
)
async def readyz() -> dict[str, str]:
    try:
        await check_database()
    except Exception as exc:
        # 失败时走 HTTPException → 全局 handler → problem+json，不向前端抛栈。
        raise HTTPException(status_code=503, detail="数据库不可用") from exc
    return {"status": "ready"}
