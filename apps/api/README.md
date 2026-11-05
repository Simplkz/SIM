# SIMA API foundation

This is a minimal FastAPI process. It exposes only `GET /health/live`, which confirms that the process responds; it does not check PostgreSQL, tenant context, migrations or external services. API docs and OpenAPI routes remain disabled until an authenticated contract is ready.

## Locked runtime

- Python: `3.14.10` from `.python-version`
- FastAPI: `0.161.1`
- Uvicorn: `0.54.0`
- Transitive lock: `uv.lock` (uv `0.13.7`)
- `requirements.txt` is a hash-pinned export from `uv.lock`; CI regenerates it and rejects drift.

## Checks

The GitHub Actions workflow `.github/workflows/sima-api.yml` runs `uv lock --check`, installs only the locked environment, compares the generated requirements export, and runs the standard-library ASGI tests. No client documents, organizations or financial values are used.

The source CostPilot branch passed the same lock verification and both ASGI tests before this repository snapshot. The destination-repository run is recorded in `../..` `docs/implementation-status.md`. This is a development scaffold, not a production deployment artifact.
