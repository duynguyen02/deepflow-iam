"""Integration tests for IAM auth, RBAC, resource grants, and Turbine catalog sync."""

import os
from collections.abc import AsyncIterator

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from iam.api.app import app as iam_app
from iam.bootstrap import seed_defaults
from iam.core.config import get_settings
from iam.core.db import get_session
from iam.sync_turbine import sync_turbine_lakes


@pytest.mark.skipif(
    os.getenv("IAM_RUN_INTEGRATION") != "1",
    reason="Set IAM_RUN_INTEGRATION=1 to run live PostgreSQL IAM tests",
)
async def test_iam_auth_grants_and_turbine_sync_with_rollback() -> None:
    settings = get_settings()
    engine = create_async_engine(settings.postgres_uri)
    conn = await engine.connect()
    tx = await conn.begin()
    try:
        session = AsyncSession(
            bind=conn,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        await seed_defaults(session)

        async def _override_session() -> AsyncIterator[AsyncSession]:
            yield session

        iam_app.dependency_overrides[get_session] = _override_session

        def turbine_handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/lakes":
                return httpx.Response(
                    200,
                    json={
                        "data": [
                            {
                                "lake_id": "song_hoa",
                                "name": "Song Hoa Reservoir",
                                "latitude": 13.09,
                                "longitude": 109.12,
                                "enabled": True,
                                "timezone": "Asia/Ho_Chi_Minh",
                            }
                        ],
                        "total": 1,
                        "page": 1,
                        "size": 100,
                        "pages": 1,
                    },
                )
            return httpx.Response(404)

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(turbine_handler),
            base_url="http://turbine.test",
        ) as mock_turbine:
            synced = await sync_turbine_lakes(session, http_client=mock_turbine)
            assert synced == 1

        async with AsyncClient(
            transport=ASGITransport(app=iam_app),
            base_url="http://iam.test",
        ) as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={
                    "username": settings.bootstrap_admin_username,
                    "password": settings.bootstrap_admin_password,
                },
            )
            assert login_resp.status_code == 200
            admin_token = login_resp.json()["access_token"]
            admin_headers = {"Authorization": f"Bearer {admin_token}"}

            catalog_resp = await client.get(
                "/api/v1/catalog/resources",
                headers=admin_headers,
            )
            assert catalog_resp.status_code == 200
            assert catalog_resp.json()["data"][0]["resource_id"] == "song_hoa"

            user_resp = await client.post(
                "/api/v1/users",
                headers=admin_headers,
                json={
                    "username": "op_song_hoa",
                    "password": "op-password-123",
                    "full_name": "Song Hoa Viewer",
                    "role_codes": ["viewer"],
                },
            )
            assert user_resp.status_code == 201
            op_id = user_resp.json()["id"]

            grants_resp = await client.put(
                f"/api/v1/users/{op_id}/grants",
                headers=admin_headers,
                json={
                    "grants": [
                        {
                            "service": "turbine",
                            "resource_type": "lake",
                            "resource_id": "song_hoa",
                            "action": "read",
                        }
                    ]
                },
            )
            assert grants_resp.status_code == 200
            assert grants_resp.json()["total"] == 1

            op_login = await client.post(
                "/api/v1/auth/login",
                json={"username": "op_song_hoa", "password": "op-password-123"},
            )
            assert op_login.status_code == 200
            op_headers = {"Authorization": f"Bearer {op_login.json()['access_token']}"}

            allow_resp = await client.post(
                "/api/v1/auth/authorize",
                headers=op_headers,
                json={
                    "permission": "lake:read",
                    "service": "turbine",
                    "resource_type": "lake",
                    "resource_id": "song_hoa",
                    "action": "read",
                },
            )
            assert allow_resp.status_code == 200
            assert allow_resp.json()["allowed"] is True

            deny_lake_resp = await client.post(
                "/api/v1/auth/authorize",
                headers=op_headers,
                json={
                    "permission": "lake:read",
                    "service": "turbine",
                    "resource_type": "lake",
                    "resource_id": "other_lake",
                    "action": "read",
                },
            )
            assert deny_lake_resp.status_code == 200
            assert deny_lake_resp.json()["allowed"] is False

            deny_perm_resp = await client.post(
                "/api/v1/auth/authorize",
                headers=op_headers,
                json={
                    "permission": "lake:zfv:write",
                    "service": "turbine",
                    "resource_type": "lake",
                    "resource_id": "song_hoa",
                    "action": "read",
                },
            )
            assert deny_perm_resp.status_code == 200
            assert deny_perm_resp.json()["allowed"] is False

            # Refresh token rotation
            op_refresh = op_login.json()["refresh_token"]
            rot_resp = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": op_refresh},
            )
            assert rot_resp.status_code == 200
            rotated_refresh = rot_resp.json()["refresh_token"]

            # Old rotated token must be rejected
            replay_resp = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": op_refresh},
            )
            assert replay_resp.status_code == 401

            # Wrong current password rejected
            bad_pwd = await client.post(
                "/api/v1/auth/change-password",
                headers=op_headers,
                json={"current_password": "wrong", "new_password": "new-password-456"},
            )
            assert bad_pwd.status_code == 400

            # Valid password change revokes active refresh tokens
            ok_pwd = await client.post(
                "/api/v1/auth/change-password",
                headers=op_headers,
                json={"current_password": "op-password-123", "new_password": "new-password-456"},
            )
            assert ok_pwd.status_code == 200

            revoked_refresh = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": rotated_refresh},
            )
            assert revoked_refresh.status_code == 401

            # Login with new password & logout revoking token
            new_login = await client.post(
                "/api/v1/auth/login",
                json={"username": "op_song_hoa", "password": "new-password-456"},
            )
            assert new_login.status_code == 200
            new_rt = new_login.json()["refresh_token"]

            logout_resp = await client.post(
                "/api/v1/auth/logout",
                json={"refresh_token": new_rt},
            )
            assert logout_resp.status_code == 200
            after_logout = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": new_rt},
            )
            assert after_logout.status_code == 401

            # Audit logs recorded login, user creation, grants, password change, logout
            audit_resp = await client.get(
                "/api/v1/audit-logs",
                headers=admin_headers,
                params={"size": 20},
            )
            assert audit_resp.status_code == 200
            actions = {row["action"] for row in audit_resp.json()["data"]}
            assert {
                "auth.login",
                "user.create",
                "user.grants.replace",
                "auth.change_password",
                "auth.logout",
            }.issubset(actions)
    finally:
        iam_app.dependency_overrides.clear()
        await tx.rollback()
        await conn.close()
        await engine.dispose()
