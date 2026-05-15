import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from src.utils.config import settings

logger = logging.getLogger(__name__)

engine = create_async_engine(settings.database_url, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    logger.debug("Opening database session")
    async with async_session() as session:
        yield session
    logger.debug("Database session closed")


async def init_db():
    logger.info("Initializing database at %s", settings.database_url.split("?")[0])
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with engine.begin() as conn:
        await conn.run_sync(_run_migrations)
    logger.info("Database initialized")


def _run_migrations(conn):
    from sqlalchemy import inspect

    inspector = inspect(conn)
    columns = [col["name"] for col in inspector.get_columns("users")]
    if "role" not in columns:
        logger.warning("Migrating database: adding users.role column")
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN role VARCHAR(32) NOT NULL DEFAULT 'admin'"
            )
        )
        logger.info("Migration complete: added users.role")
