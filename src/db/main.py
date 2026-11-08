from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from src.config.main import Config
# from src.models.news import BaseModel
from src.models.user import Base

async_engine = create_async_engine(
    Config.DATABASE_URL,
    echo=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=3600,
)

AsyncSession = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False,
    class_=AsyncSession,
)

async def init_db():
    print("init db")
    async with async_engine.begin() as conn:
        from src.models.user import User

        await conn.run_sync(Base.metadata.create_all)

async def get_session():
    async with AsyncSession() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            raise
        finally:
            await session.close()