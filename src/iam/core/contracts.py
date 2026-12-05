"""Shared API contracts and UTC timestamp helpers."""

from datetime import UTC, datetime

from pydantic import BaseModel


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class PaginatedResponse[T](BaseModel):
    """Standard paginated list envelope matching DeepFlow API conventions."""

    data: list[T]
    total: int
    page: int
    size: int
    pages: int
