from pydantic import BaseModel

class CategoryCreate(BaseModel):
    name: str
    sort_order: int
    description: str = None

class NewsList(BaseModel):
    id: int
    author: str
    title: str
    content: str
    page: int = 1
    page_size: int = 10

class NewsCreate(BaseModel):
    author: str
    title: str
    content: str
   