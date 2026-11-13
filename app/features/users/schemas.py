"""API 契约层：Pydantic 模型决定「能收什么」和「会返回什么」。

类比前端：
- TypeScript interface 只在编译期存在；Pydantic 在「运行时」真正校验外部输入。
- response_model 是一份序列化白名单，ORM 上多出来的字段不会漏给前端。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    model_validator,
)

T = TypeVar("T")


class UserCreate(BaseModel):
    """POST 请求体。extra="forbid"：多传字段直接 422，不静默忽略拼写错误。"""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=255, description="邮箱，全表唯一")
    user_name: str = Field(min_length=5, max_length=32)
    nick_name: str | None = Field(default=None, min_length=1, max_length=32)
    bio: str | None = Field(default=None, max_length=512)


class UserUpdate(BaseModel):
    """PATCH 请求体：所有字段可选，用于「局部更新」。

    Pydantic 靠 model_fields_set 区分三种状态：
      未提供（前端的 undefined） / 显式传 null / 传了值
    service 用 exclude_unset=True 只取真正传了的字段。
    """

    model_config = ConfigDict(extra="forbid")

    email: EmailStr | None = Field(default=None, max_length=255)
    user_name: str | None = Field(default=None, min_length=5, max_length=32)
    nick_name: str | None = Field(default=None, min_length=1, max_length=32)
    bio: str | None = Field(default=None, max_length=512)
    is_active: bool | None = None

    @model_validator(mode="after")
    def reject_null_on_required_fields(self) -> UserUpdate:
        # 数据库里非空的三列，不允许通过 PATCH 显式置为 null，
        # 否则会一路走到 MySQL 才报错，变成不可控的 500。
        for name in ("email", "display_name", "is_active"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} 不允许显式置为 null（该列非空）")
        return self


class UserRead(BaseModel):
    """响应体契约。from_attributes 让 Pydantic 能直接从 ORM 实例读属性。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    user_name: str
    nick_name:str | None
    bio: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class PageParams:
    """分页参数值对象（不是 Pydantic 模型，因为它只来自 query string）。"""

    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def get_page_params(
    page: Annotated[int, Query(ge=1, description="页码，从 1 开始")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="每页条数，上限 100")] = 20,
) -> PageParams:
    """分页依赖：把校验规则收在一处，所有列表接口复用。"""
    return PageParams(page=page, page_size=page_size)


PageParamsDep = Annotated[PageParams, Depends(get_page_params)]


class Page(BaseModel, Generic[T]):
    """统一分页信封：前端表格组件可直接绑定 items / total / pages。"""

    items: list[T]
    total: int = Field(ge=0, description="符合条件的总条数")
    page: int = Field(ge=1, description="当前页码")
    page_size: int = Field(ge=1, description="每页条数")

    @computed_field(description="总页数")  # type: ignore[prop-decorator]
    @property
    def pages(self) -> int:
        if self.total == 0:
            return 0
        return (self.total + self.page_size - 1) // self.page_size


UserPage = Page[UserRead]
