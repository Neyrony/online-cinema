from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from config.settings import settings
from crud.accounts.tokens import delete_expired_tokens


async def delete_expired_tokens_manager() -> None:
    engine = create_async_engine(settings.postgres_database_url)
    async_session = async_sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    try:
        async with async_session() as db:
            await delete_expired_tokens(db=db)
            await db.commit()
    finally:
        await engine.dispose()
