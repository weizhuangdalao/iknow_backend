from pydantic import (BaseModel, ConfigDict, Field, AliasChoices, computed_field)
from app.core.annotations import DateTimeStr
from typing import Generic, TypeVar

T = TypeVar("T")

class TagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str = Field(min_length=1, max_length=64)
    sub_title: str = Field(min_length=1, max_length=64)
    description: str = Field(default="", max_length=255)
    created_at: DateTimeStr
    updated_at: DateTimeStr
    
class TagCreateAndUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=64)
    sub_title: str | None = Field(min_length=1, max_length=64, default=None)
    description: str | None = Field(max_length=255, default=None)
    
class TagSearch(BaseModel):
    title: str | None = Field(min_length=1, max_length=64, default=None)
    page: int = Field(ge=1, description="当前页码")
    page_size: int = Field(ge=1, description="每页条数")
        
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


TagsPage = Page[TagRead]
