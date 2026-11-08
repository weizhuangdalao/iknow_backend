from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.news import News, Category
from src.schemas.news import CategoryCreate



class NewsCRUD:
    async def get_new_categories(self, session: AsyncSession):
        statement = select(Category)
        categorys = await session.execute(statement)
        return categorys.scalars().all()

    async def create_new_category(self, category: CategoryCreate, session: AsyncSession):
        category_dict = category.model_dump()
        new_category = Category(**category_dict)
        session.add(new_category)
        await session.commit()
        return new_category
