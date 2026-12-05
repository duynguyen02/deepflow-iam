"""Shared security audit logging helper."""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from iam.core.contracts import utc_now
from iam.models import AuditLogRecord


def add_audit_log(
    session: AsyncSession,
    *,
    actor_user_id: UUID | None,
    actor_username: str,
    action: str,
    target_type: str,
    target_id: str,
    detail: dict[str, Any] | None = None,
) -> AuditLogRecord:
    """Append an audit log entry to the current database session."""
    entry = AuditLogRecord(
        actor_user_id=actor_user_id,
        actor_username=actor_username,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=detail or {},
        created_at=utc_now(),
    )
    session.add(entry)
    return entry
