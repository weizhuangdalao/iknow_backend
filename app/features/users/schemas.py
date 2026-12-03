"""API 契约层：Pydantic 模型决定「能收什么」和「会返回什么」。
"""
from __future__ import annotations

from dataclasses import dataclass
from app.core.annotations import DateTimeStr
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    field_validator,
    model_validator,
    AliasChoices,
)


T = TypeVar("T")

class SearchUser(BaseModel):
    
    model_config = ConfigDict(extra="ignore")

    page: int = 1
    page_size: int = 20
    user_name: str | None = None
    nick_name: str | None = None

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

class UserCreate(BaseModel):
    """
       如果请求体里出现了模型里没有定义的字段，直接报错，而不是悄悄忽略。
       "ignore"	忽略多余字段（默认行为）
        "forbid"	出现多余字段 → 直接抛校验错误（返回 422)
        "allow"	允许并把多余字段一起存进模型
    """

    model_config = ConfigDict(extra="ignore")

    user_name: str = Field(min_length=5, max_length=32, validation_alias=AliasChoices("userName"))
    password: str = Field(min_length=3, max_length=32, validation_alias=AliasChoices("password"))
    email: EmailStr | None = Field(default=None, max_length=255, description="邮箱，全表唯一")
    nick_name: str | None = Field(default=None, min_length=1, max_length=32, validation_alias=AliasChoices("nickName"))
    bio: str | None = Field(default=None, max_length=512)
    is_active: bool = Field(default=True, description="是否激活")
    role_ids: list[int] | None = Field(default_factory=list, description="角色ID列表")
    
    
    # 单独处理email是''的情况
    @field_validator("email", mode="before")
    @classmethod
    def empty_email_to_none(cls, value: EmailStr | None) -> EmailStr | None:
        if value == "":
            return None
        return value

class UserUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: EmailStr | None = Field(default=None, max_length=255)
    user_name: str | None = Field(default=None, min_length=5, max_length=32, validation_alias=AliasChoices("userName"))
    nick_name: str | None = Field(default=None, min_length=1, max_length=32, validation_alias=AliasChoices("nickName"))
    bio: str | None = Field(default=None, max_length=512)
    is_active: bool | None = None
    role_ids: list[int] | None = Field(default_factory=list, description="角色ID列表")

    @model_validator(mode="after")
    def reject_null_on_required_fields(self) -> UserUpdate:
        # 数据库里非空的三列，不允许通过 PATCH 显式置为 null，
        # 否则会一路走到 MySQL 才报错，变成不可控的 500。
        for name in ("email", "display_name", "is_active"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} 不允许显式置为 null（该列非空）")
        return self
    
# @dataclass(frozen=True, slots=True)
# class PageParams:
#     """分页参数值对象（不是 Pydantic 模型，因为它只来自 query string）。"""

#     page: int
#     page_size: int

#     @property
#     def offset(self) -> int:
#         return (self.page - 1) * self.page_size


# def get_page_params(
#     page: Annotated[int, Query(ge=1, description="页码，从 1 开始")] = 1,
#     page_size: Annotated[int, Query(ge=1, le=100, description="每页条数，上限 100")] = 20,
# ) -> PageParams:
#     """分页依赖：把校验规则收在一处，所有列表接口复用。"""
#     return PageParams(page=page, page_size=page_size)


# PageParamsDep = Annotated[PageParams, Depends(get_page_params)]

class UserRead(BaseModel):
    """响应体契约。from_attributes 让 Pydantic 能直接从 ORM 实例读属性。"""
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr | None
    user_name: str
    nick_name:str | None
    bio: str | None
    is_active: bool
    created_at: DateTimeStr
    updated_at: DateTimeStr

class UserRole(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: int
    role_id: int
    assigned_by: int | None = None
    
class UserReadWithRoleIds(UserRead):
    model_config = ConfigDict(from_attributes=True)
    roles: list[UserRole] | None = None

class Page(BaseModel, Generic[T]):
    """统一分页信封：前端表格组件可直接绑定 list / total / pages。"""

    list: list[T]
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
