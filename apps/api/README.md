# SIMA API foundation

This is a minimal FastAPI process. It exposes `GET /health/live` for process liveness and `GET /health/ready`, which performs a bounded PostgreSQL TCP endpoint check. Readiness does not authenticate, execute SQL, verify migrations or assert tenant context; it is only a local dependency-reachability signal. API docs and OpenAPI routes remain disabled until an authenticated contract is ready.

## Locked runtime

- Python: `3.14.10` from `.python-version`
- FastAPI: `0.161.1`
- Uvicorn: `0.54.0`
- Transitive lock: `uv.lock`, generated with uv `0.13.7`
- `requirements.txt` is a hash-pinned export from `uv.lock`; CI regenerates it and rejects drift.

## Checks

A previous GitHub Actions run on the initial API scaffold passed **2/2 tests** at [run 42006932642](https://github.com/Simplkz/SIMA/actions/runs/42006932642). The current branch adds configuration URL edge cases, TCP-probe unit tests, a Docker Compose smoke test and loopback-only ports. The current push result was unavailable through the connected status endpoint; a draft PR will be used to surface the PR-triggered CI result. No local test run was performed. Do not treat the historical 2/2 result as verification of the current revision.

Configuration comes from `.env` or process variables. Copy the root `.env.example` for local development; it contains no credentials. `SIMA_ENV` accepts development/test/staging/production and `SIMA_LOG_LEVEL` accepts standard Python log levels. Staging and production require a PostgreSQL URL. Validation rejects malformed URLs without printing their values.

`GET /health/live` reports process liveness only. `GET /health/ready` returns 503 when no database URL is configured or TCP connection to its host/port fails. On success it reports only `database_tcp: reachable`; a TCP socket does not prove credentials, database name, schema or migration readiness. Responses receive a server-generated request ID and defensive API headers. TLS/HSTS and authentication are not implemented here.

This is a development scaffold, not a production deployment artifact. CP-005 includes the initial Alembic identity schema and synthetic relational tests; OIDC is CP-006, tenant-scoped authorization/RLS is CP-007, and persistent audit/outbox is CP-008. See the [implementation status](../../docs/implementation-status.md).

## Local development

On Windows PowerShell, from the repository root:

```powershell
Copy-Item .env.example .env
docker compose config --quiet
docker compose up --build --detach
docker compose --profile migration run --rm migrate upgrade head
Invoke-WebRequest http://127.0.0.1:8000/health/ready
docker compose down
```

Compose binds the API and database ports to loopback only and stores local PostgreSQL data in the named `sima-postgres-data` volume. Plain `docker compose down` keeps the volume. Do not run `docker compose down --volumes` unless you intentionally want to erase local development data. The default password is a synthetic local-only value; do not reuse it outside this stack. Alembic migration `0001_tenant_identity` creates the synthetic-development identity schema. Migration and app database roles are separate; the app role intentionally has no table grants until CP-007. Do not run `docker compose down --volumes` unless you intend to erase the named local volume.


CP-005 dependencies are pinned in pyproject.toml and uv.lock, and requirements.txt is generated from that lock with hashes. Alembic applies the identity schema. GitHub Actions checks upgrade, downgrade-to-base, and re-upgrade on an ephemeral PostgreSQL 16 database, then runs synthetic contract tests in a transaction with rollback cleanup. Strict committed-lock GitHub Actions run 42041397536 passed on head `5000fc9208c35fc3753d1932e7bc47bf5e369a8a`: 20/20 tests, lock/export comparison, ephemeral PostgreSQL Compose smoke, migration upgrade/downgrade/re-upgrade, and TCP readiness. Local Windows Compose was not run.
