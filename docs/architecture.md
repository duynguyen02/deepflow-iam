# Architecture — `deepflow-iam`

## Role in the DeepFlow Platform

`deepflow-iam` is the centralized **Authentication (AuthN)**, **Role-Based Access Control (RBAC)**, and **Resource Scope (AuthZ)** service for DeepFlow products (`deepflow-turbine` and downstream domain portals such as irrigation or traffic UIs).

- **Isolated Persistence**: Owns its own PostgreSQL database (`deepflow_iam`) and Alembic migrations, never sharing tables with `deepflow_turbine`.
- **Two-Layer Authorization**:
  1. **Functional Permissions** (`roles` + `permissions`): Actions such as `lake:read`, `lake:zfv:write`, `lake:dispatch:write`, `task:dispatch`.
  2. **Resource Grants** (`user_resource_grants`): Scoped access per `(service, resource_type, resource_id, action)` (e.g., `turbine / lake:song_hoa / read`).
- **Downstream Catalog Sync**: `POST /api/v1/catalog/sync/turbine` queries `deepflow-turbine` (`GET /api/v1/lakes`) and caches resource metadata in `resource_catalog` so administrators select real resource IDs in the UI without runtime coupling during logins.
- **SSOT**: FastAPI OpenAPI schemas in `src/iam/api/schemas.py` generate `web/src/api/generated.ts` via `scripts/ssot.py`.
