# TODO — deepflow-iam

- [x] Core config, security (Argon2 + JWT), SQLModel tables, Alembic `0001`
- [x] Auth (`/api/v1/auth`), Users & Grants (`/api/v1/users`), Roles & Permissions (`/api/v1/roles`, `/api/v1/permissions`)
- [x] Catalog & Turbine Sync (`/api/v1/catalog/sync/turbine`)
- [x] OpenAPI -> TypeScript SSOT (`scripts/ssot.py`) & Naive UI Admin Console (`web/`)
- [x] Run live PostgreSQL integration test (`IAM_RUN_INTEGRATION=1`)
- [ ] Deploy on `HP-Z840` (`deepflow_iam` DB on `deepinfra-postgis`)
