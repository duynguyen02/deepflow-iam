"""Async SQLAlchemy engine and FastAPI session dependency."""

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from iam.core.config import get_settings


@lru_cache(maxsize=1)
def get_engine() -> AsyncEngine:
    """Return cached async PostgreSQL engine."""
    return create_async_engine(get_settings().postgres_uri, pool_pre_ping=True)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield an AsyncSession per HTTP request."""
    async with AsyncSession(get_engine(), expire_on_commit=False) as session:
        yield session
