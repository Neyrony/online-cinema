from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from config.settings import settings

SQLALCHEMY_DATABASE_URL = settings.postgres_database_url

engine = create_async_engine(SQLALCHEMY_DATABASE_URL, echo=settings.POSTGRES_ECHO)

AsyncSession = async_sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)
