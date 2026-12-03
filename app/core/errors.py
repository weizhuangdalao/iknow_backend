"""统一错误契约（RFC 9457 problem+json）。

前端只需要写一个响应拦截器：
    if (res.headers['content-type'].includes('application/problem+json')) { ... }
而不用为 404 / 409 / 422 各写一套解析逻辑。

关键设计：service 层抛「领域异常」，不认识 HTTP；
由全局 exception handler 统一翻译成 HTTP 状态码 + 响应体。
"""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.core.customException import AppError

PROBLEM_MEDIA_TYPE = "application/problem+json"


class ProblemDetail(BaseModel):
    """错误响应体形状，会进入 OpenAPI 的 components.schemas。"""

    type: str = Field(default="about:blank", description="机器可读的错误类型标识")
    title: str = Field(description="简短、稳定的人类可读标题")
    status: int = Field(description="HTTP 状态码")
    detail: str = Field(description="针对本次请求的具体说明")
    errors: list[dict[str, Any]] | None = Field(default=None, description="字段级校验错误")


def problem_response(
    status: int,
    title: str,
    detail: str,
    *,
    type_uri: str = "about:blank",
    errors: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    body = ProblemDetail(
        type=type_uri, title=title, status=status, detail=detail, errors=errors
    )
    return JSONResponse(
        status_code=status,
        content=body.model_dump(exclude_none=True),
        media_type=PROBLEM_MEDIA_TYPE,
    )


def _status_title(status_code: int) -> str:
    try:
        return HTTPStatus(status_code).phrase
    except ValueError:
        return "HTTP error"


def register_exception_handlers(app: FastAPI) -> None:
    """
    1) AppError       —— 业务层主动抛出的可预期错误（404/409）
    2) HTTPException  —— FastAPI/路由层抛出的 HTTP 错误（如 503）
    3) ValidationError—— Pydantic 校验失败（422），附带字段级 loc
    """

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        print(f"AppError: {exc}")
        return problem_response(
            exc.status_code, exc.title, exc.detail, type_uri=exc.type_uri
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return problem_response(
            exc.status_code,
            _status_title(exc.status_code),
            str(exc.detail),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # 只取可 JSON 序列化的字段：原始 errors() 里的 ctx 可能含异常对象。
        print(exc.errors())
        errors = [
            {"loc": list(item["loc"]), "msg": item["msg"], "type": item["type"]}
            for item in exc.errors()
        ]
        return problem_response(
            422,
            "Validation failed",
            "请求参数校验未通过",
            errors=errors,
        )
    
    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(_: Request, exc: IntegrityError) -> JSONResponse:
        print(f'IntegrityError: {exc}')
        return problem_response(
            409,
            "Resource conflict",
            "数据库约束冲突",
            type_uri="https://api.iknow.example/errors/conflict",
        )
        
    @app.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_error(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        return problem_response(
            500,
            "Internal server error",
            "数据库操作失败",
            type_uri="https://api.iknow.example/errors/internal-server-error",
        )
