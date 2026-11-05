# SIMA API foundation

This is a minimal FastAPI process. It exposes `GET /health/live` for process liveness and `GET /health/ready`, which deliberately returns 503 until a real database connectivity check is implemented. Neither endpoint checks tenant context, migrations or external services. API docs and OpenAPI routes remain disabled until an authenticated contract is ready.

## Locked runtime

- Python: `3.14.10` from `.python-version`
- FastAPI: `0.161.1`
- Uvicorn: `0.54.0`
- Transitive lock: `uv.lock`, generated with uv `0.13.7`
- `requirements.txt` is a hash-pinned export from `uv.lock`; CI regenerates it and rejects drift.

## Checks

A previous GitHub Actions run on the initial API scaffold passed **2/2 tests** at [run 42006932642](https://github.com/Simplkz/SIMA/actions/runs/42006932642). The current branch revision `5cbfc0ec` adds configuration and malformed-URL cases beyond that run. GitHub combined status currently returns no status checks for this revision; the connected workflow-runs tool only exposes pull-request-triggered runs, so the current push run cannot be verified through the available connector. No local test run was performed. Do not treat the historical 2/2 result as verification of the current revision.

Configuration comes from `.env` or process variables. Copy the root `.env.example` for local development; it contains no credentials. `SIMA_ENV` accepts development/test/staging/production and `SIMA_LOG_LEVEL` accepts standard Python log levels. Staging and production require a PostgreSQL URL. Validation rejects malformed URLs without printing their values.

`GET /health/live` reports process liveness only. `GET /health/ready` deliberately returns 503 until a database probe is implemented; setting a URL alone does not mean the service is ready. Responses receive a server-generated request ID and defensive API headers. TLS/HSTS and authentication are not implemented here.

This is a development scaffold, not a production deployment artifact. OIDC, database connectivity, migrations, tenant isolation and persistent audit remain later CP tasks. See the [implementation status](../../docs/implementation-status.md).
