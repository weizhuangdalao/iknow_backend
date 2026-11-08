from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.main import get_session
from src.schemas.news import CategoryCreate, NewsCreate, NewsList
from src.models.news import News

from src.crud.news import NewsCRUD

news_router = APIRouter()
news_crud = NewsCRUD()


@news_router.get("/category/all")
async def get_new_categories(session: AsyncSession = Depends(get_session)):
    result = await news_crud.get_new_categories(session)

    return {
        "code": 200,
        "message": "success",
        "data": result
    }

@news_router.post("/category/add")
async def create_new_category(category: CategoryCreate, session: AsyncSession = Depends(get_session)):
    result = await news_crud.create_new_category(category, session)
    return {
        "code": 200,
        "message": "success",
        "data": result
    }

@news_router.post("/list")
def get_new_list(news_list: NewsList, session: AsyncSession = Depends(get_session)):
    pass

@news_router.post("/add")
def create_news(news: NewsCreate, session: AsyncSession = Depends(get_session)):
    news_dict = news.model_dump()
    db_news = News(**news_dict)
    session.add(db_news)
    session.commit()
    return db_news
        
        