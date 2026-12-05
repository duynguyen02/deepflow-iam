"""Password hashing (Argon2) and JWT token helpers."""

from datetime import timedelta
from typing import Any
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from iam.core.config import get_settings
from iam.core.contracts import utc_now

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2."""
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against its stored Argon2 hash."""
    return _password_hash.verify(password, password_hash)


def create_access_token(
    *,
    user_id: UUID,
    username: str,
    is_superuser: bool,
    roles: list[str],
    permissions: list[str],
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    now = utc_now()
    expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
    exp = now + expires_delta
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "username": username,
        "is_superuser": is_superuser,
        "roles": roles,
        "permissions": permissions,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, int(expires_delta.total_seconds())


def create_refresh_token(
    *,
    user_id: UUID,
    username: str,
    jti: UUID | None = None,
) -> tuple[str, UUID, Any]:
    """Create a signed JWT refresh token and return (token, jti, expires_at)."""
    from uuid import uuid4

    settings = get_settings()
    now = utc_now()
    token_id = jti or uuid4()
    exp = now + timedelta(days=settings.refresh_token_expire_days)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "username": username,
        "jti": str(token_id),
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, token_id, exp


def decode_token(token: str, *, expected_type: str = "access") -> dict[str, Any]:
    """Decode and validate a JWT token's signature, expiry, and token type."""
    settings = get_settings()
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Expected {expected_type} token")
    return dict(payload)
