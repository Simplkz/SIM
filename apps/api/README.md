# SIMA API foundation

This is a minimal FastAPI process. It exposes only `GET /health/live`, which confirms that the process responds; it does not check PostgreSQL, tenant context, migrations or external services. API docs and OpenAPI routes remain disabled until an authenticated contract is ready.

## Locked runtime

- Python: `3.14.10` from `.python-version`
- FastAPI: `0.161.1`
- Uvicorn: `0.54.0`
- Transitive lock: `uv.lock`, generated with uv `0.13.7`
- `requirements.txt` is a hash-pinned export from `uv.lock`; CI regenerates it and rejects drift.

## Checks

GitHub Actions `.github/workflows/sima-api.yml` runs `uv lock --check`, installs only the locked environment, compares the generated requirements export, and runs the standard-library ASGI tests. The destination repository import passed at [run 42006671690](https://github.com/Simplkz/SIMA/actions/runs/42006671690): **2/2 tests**. No client documents, organizations or financial values are used.

This is a development scaffold, not a production deployment artifact. See the [implementation status](../../docs/implementation-status.md).
