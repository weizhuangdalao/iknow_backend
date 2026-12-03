'''
统一响应体形状

'''
from fastapi import status
from pydantic import BaseModel, Field
from typing import Generic, TypeVar

T = TypeVar("T")

class SuccessResponse(BaseModel, Generic[T]):
    """成功响应体契约。"""
    code: int = status.HTTP_200_OK
    message: str = "success"
    data: T | None = None