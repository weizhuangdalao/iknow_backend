
from pydantic import (BaseModel, ConfigDict, Field, AliasChoices, computed_field)
from app.core.annotations import DateTimeStr
from typing import Generic, TypeVar



T = TypeVar("T")

class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str = Field(min_length=1, max_length=20)
    code: str = Field(min_length=1, max_length=20)
    description: str = Field(default="", max_length=255)
    is_system: bool = Field(default=False, description="是否系统角色")
    is_active: bool = Field(default=True, description="是否激活")
    created_at: DateTimeStr
    updated_at: DateTimeStr

class RolePermission(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    role_id: int
    permission_id: int
    assigned_by: int | None = None

class RoleReadWithPermissions(RoleRead):
    model_config = ConfigDict(from_attributes=True)
    permissions: list[RolePermission] = Field(default_factory=list, description="权限列表")
    
class RoleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=20)
    code: str = Field(min_length=1, max_length=20)
    description: str = Field(default="", max_length=255)
    is_system: bool = Field(default=False, description="是否系统角色")
    is_active: bool = Field(default=True, description="是否激活")
    permission_ids: list[int] = Field(default_factory=list, description="权限ID列表")

class RoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = None
    code: str | None = None
    description: str | None = None
    is_system: bool | None = None
    is_active: bool | None = None
    permission_ids: list[int] | None = None

class SearchRole(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    page: int = 1
    page_size: int = Field(ge=1, description="每页条数", default=10, validation_alias=AliasChoices("pageSize"))
    keyword: str | None = None
    
    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size
    
class Page(BaseModel, Generic[T]):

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


RolesPage = Page[RoleRead]