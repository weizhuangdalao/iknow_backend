from pydantic import BaseModel, Field, ConfigDict, computed_field
from datetime import datetime
from typing import Generic, TypeVar
import uuid

T = TypeVar("T")

class BlogRead(BaseModel):
    
    model_config = {"from_attributes": True}
    
    # 主键在模型里叫 blog_id 且是 UUID，对外统一暴露成 id。
    # FastAPI 序列化时用 by_alias=True，所以必须显式给出 serialization_alias，
    # 否则响应里会变成 blog_id，前端拿不到 id
    id: uuid.UUID = Field(
        validation_alias="blog_id",
        serialization_alias="id",
    )
    title: str
    summary: str | None = None
    content: str
    type: int | None = None
    is_published: bool = Field(default=False, description="是否发布")
    published_at: datetime | None = None
    author_id: int | None = None
    # tags 不是 ORM 字段，靠 router 单独填充；这里给默认值，
    # 否则 model_validate(ORM 对象) 会因缺字段直接报错
    tags: list[int] | None = None
    created_at: datetime
    updated_at: datetime

class BlogTag(BaseModel):
    model_config = {"from_attributes": True}
    
    tag_id: int
    blog_id: int
    
class BlogSearch(BaseModel):
    
    model_config = ConfigDict(extra="ignore")
    
    title: str | None = Field(default=None, description="博客标题")
    type: int | None = Field(default=None, description="博客类型")
    tag_ids: list[int] | None = Field(default=None, description="标签ID列表")
    is_published: bool | None = Field(default=None, description="是否发布")
    page: int = Field(ge=1, description="当前页码")
    page_size: int = Field(ge=1, description="每页条数")
    
    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size
    
class BlogCreateAndUpdate(BaseModel):
    
    model_config = ConfigDict(extra="ignore")
    
    # 字符串长度校验要用 min_length/max_length；ge/le 是数值比较，
    # 用在 str 上会让 pydantic 直接抛 TypeError，接口变成 500
    title: str = Field(min_length=1, max_length=255, description="博客标题")
    summary: str | None = Field(default=None, max_length=255, description="博客摘要")
    content: str = Field(min_length=1, description="博客内容")
    type: int | None = None
    is_published: bool = Field(default=False, description="是否发布")
    tags: list[int] | None = Field(default_factory=None)
    
    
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


BlogPage = Page[BlogRead]