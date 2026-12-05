"""Authentication and policy-evaluation routes (/api/v1/auth)."""

from uuid import UUID

import jwt
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from iam.api.deps import CurrentUserDep, SessionDep, resolve_user_context
from iam.api.schemas import (
    AuthMeResponse,
    AuthorizeRequest,
    AuthorizeResponse,
    LoginRequest,
    RefreshRequest,
    TokenResponse,
)
from iam.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from iam.models import UserRecord

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login_endpoint(payload: LoginRequest, session: SessionDep) -> TokenResponse:
    user = await session.scalar(
        select(UserRecord).where(UserRecord.username == payload.username)
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    user_view, perm_codes, grants = await resolve_user_context(session, user)
    access_token, expires_in = create_access_token(
        user_id=user.id,
        username=user.username,
        is_superuser=user.is_superuser,
        roles=user_view.roles,
        permissions=perm_codes,
    )
    refresh_token = create_refresh_token(user_id=user.id, username=user.username)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
        user=user_view,
        permissions=perm_codes,
        resource_grants=grants,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_endpoint(payload: RefreshRequest, session: SessionDep) -> TokenResponse:
    try:
        claims = decode_token(payload.refresh_token, expected_type="refresh")
        user_id = UUID(str(claims["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        ) from exc

    user = await session.get(UserRecord, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User inactive or not found",
        )
    user_view, perm_codes, grants = await resolve_user_context(session, user)
    access_token, expires_in = create_access_token(
        user_id=user.id,
        username=user.username,
        is_superuser=user.is_superuser,
        roles=user_view.roles,
        permissions=perm_codes,
    )
    new_refresh = create_refresh_token(user_id=user.id, username=user.username)
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=expires_in,
        user=user_view,
        permissions=perm_codes,
        resource_grants=grants,
    )


@router.get("/me", response_model=AuthMeResponse)
async def me_endpoint(user: CurrentUserDep, session: SessionDep) -> AuthMeResponse:
    user_view, perm_codes, grants = await resolve_user_context(session, user)
    return AuthMeResponse(user=user_view, permissions=perm_codes, resource_grants=grants)


@router.post("/authorize", response_model=AuthorizeResponse)
async def authorize_endpoint(
    payload: AuthorizeRequest,
    user: CurrentUserDep,
    session: SessionDep,
) -> AuthorizeResponse:
    if user.is_superuser:
        return AuthorizeResponse(
            allowed=True,
            reason="superuser",
            user_id=user.id,
            username=user.username,
        )

    _, perm_codes, grants = await resolve_user_context(session, user)
    if payload.permission and payload.permission not in perm_codes:
        return AuthorizeResponse(
            allowed=False,
            reason=f"Missing permission: {payload.permission}",
            user_id=user.id,
            username=user.username,
        )

    if payload.resource_type and payload.resource_id:
        target_service = payload.service or "turbine"
        target_action = payload.action or "read"
        matched = any(
            g.service == target_service
            and g.resource_type == payload.resource_type
            and g.resource_id in (payload.resource_id, "*")
            and g.action in (target_action, "*")
            for g in grants
        )
        if not matched:
            return AuthorizeResponse(
                allowed=False,
                reason=f"Missing resource grant for {payload.resource_type}:{payload.resource_id}",
                user_id=user.id,
                username=user.username,
            )

    return AuthorizeResponse(
        allowed=True,
        reason="authorized",
        user_id=user.id,
        username=user.username,
    )
