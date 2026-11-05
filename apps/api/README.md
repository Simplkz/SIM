# SIMA API foundation

This is a minimal FastAPI process. It exposes `GET /health/live` for process liveness and `GET /health/ready`, which performs a bounded PostgreSQL TCP endpoint check. Readiness does not authenticate, execute SQL, verify migrations or assert tenant context; it is only a local dependency-reachability signal. API docs and OpenAPI routes remain disabled until an authenticated contract is ready.

## Locked runtime

- Python: `3.14.10` from `.python-version`
- FastAPI: `0.161.1`
- Uvicorn: `0.54.0`
- Transitive lock: `uv.lock`, generated with uv `0.13.7`
- `requirements.txt` is a hash-pinned export from `uv.lock`; CI regenerates it and rejects drift.

## Checks

GitHub Actions [run 42057395294](https://github.com/Simplkz/SIMA/actions/runs/42057395294) passed on code commit `9f43a37a88ea1e7daebab5ca5327151a4ee0be9c`: strict committed-lock/export verification, loopback-only Compose validation, ephemeral PostgreSQL start, Alembic upgrade/downgrade/re-upgrade, readiness smoke, and **36/36 synthetic unit/ASGI/database-contract tests**. No local Windows test run was performed. This CI result covers only the synthetic GitHub-hosted environment.

Configuration comes from `.env` or process variables. Copy the root `.env.example` for local synthetic development; it contains no credentials. `SIMA_ENV` accepts development/test/staging/production. Staging and production require a PostgreSQL URL and all OIDC issuer/audience/JWKS settings. Remote identity and JWKS URLs require HTTPS; HTTP is accepted only for loopback development/test. Configuration errors do not print values.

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

Compose binds the API and database ports to loopback only and stores local PostgreSQL data in the named `sima-postgres-data` volume. Plain `docker compose down` keeps the volume. Do not run `docker compose down --volumes` unless you intentionally want to erase local development data. The default password is a synthetic local-only value; do not reuse it outside this stack. Alembic migration `0001_tenant_identity` creates the synthetic-development identity schema. Migration and app database roles are separate. The app role has read-only grants on tenant identity tables protected by RLS; identity/session/challenge tables remain inaccessible directly. Do not run `docker compose down --volumes` unless you intend to erase the named local volume.

CP-005 dependencies are pinned in pyproject.toml and uv.lock, and requirements.txt is generated from that lock with hashes. Alembic applies the identity schema. GitHub Actions checks upgrade, downgrade-to-base, and re-upgrade on an ephemeral PostgreSQL 16 database, then runs synthetic contract tests in a transaction with rollback cleanup. Strict committed-lock GitHub Actions run 42041397536 passed on head `5000fc9208c35fc3753d1932e7bc47bf5e369a8a`: 20/20 tests, lock/export comparison, ephemeral PostgreSQL Compose smoke, migration upgrade/downgrade/re-upgrade, and TCP readiness. Local Windows Compose was not run.


## CP-006/007 synthetic auth and tenant boundary

No external identity provider is selected or contacted by the tests. The API validates a provider-issued RS256 ID token against configured exact issuer and audience, then verifies the one-time nonce against a short-lived state/cookie challenge. `POST /v1/auth/challenge` issues the challenge; `POST /v1/auth/session` accepts the ID token and returns an HttpOnly, SameSite=Strict opaque session cookie. Only hashes of app session tokens, login challenge values and replayed ID tokens are stored. `POST /v1/auth/logout` revokes the server-side session. No email/name claims are stored.

`GET /v1/auth/session` lists only the caller's current memberships. `GET /v1/tenant-context` treats `X-SIMA-Tenant-ID` as untrusted input and verifies the membership under RLS. Use `SessionStore.tenant_transaction` for future tenant queries: session identity, membership and transaction-local `sima.user_id` / `sima.tenant_id` settings are resolved on the same DB connection.

RLS currently covers only `users`, `tenants`, `memberships`, `legal_entities`, and `membership_legal_entity_scopes`. The app role is SELECT-only for these tables; membership removal revokes the user's active sessions. The SQL tests connect as both `sima_migrator` and the real restricted `sima_app` role, verify cross-tenant and cross-entity row filtering, fail-closed empty context, denied writes, transaction-local context reset and session revocation. Synthetic test setup is cleaned after each case.

This is not production-ready authentication or an independent defense against arbitrary SQL execution using the app credentials: PostgreSQL transaction-local custom settings are trusted only because the API sets them after resolving the opaque session and membership inside the same transaction. Keep database credentials private, use parameterized SQL, and do not expose a SQL execution interface.

Still missing: actual OIDC authorization-code/PKCE callback and provider registration, provider choice, MFA enforcement for privileged roles, invitations, recovery, rate limiting and origin policy. There are no domain routes/jobs/files yet; CP-007 coverage is limited to current identity/legal-entity tables. CP-008 adds the audit/outbox core described below, but its worker process and business handlers remain future work. Keep G0 NOT PASSED and synthetic-only.

Exact verification: GitHub Actions run 42057395294 passed **36/36 tests** plus strict lock/export, loopback Compose, ephemeral PostgreSQL, migration cycle, and readiness checks. The workflow owns and removes its ephemeral database volume. No local Windows database run is implied; exact scope is recorded in the implementation-status document.

## CP-008 transactional audit and outbox

Migration `0004_audit_outbox` adds append-only tenant audit metadata, a deduplicated outbox, inbox idempotency records, lease-based delivery state, progress, bounded retries and a dead-letter state. The event envelope stores identifiers and stable event codes only; it has no arbitrary JSON payload or document content. The database procedure derives actor and tenant from the verified transaction-local CP-006/007 context and checks membership plus optional legal-entity scope. Call `append_audit_outbox` on the same connection and transaction as the future domain mutation so rollback removes both the domain effect and its audit/outbox rows.

`sima_app` may read audit rows through RLS and append through one security-definer procedure; it cannot directly mutate audit or access outbox/inbox tables. `sima_worker` has no direct table grants and can claim leased events, update progress, record an inbox key, complete or fail delivery only through restricted functions. Retry after the bounded attempts is a dead-letter; retrying a dead letter is currently restricted to the migration operator because the product role/permission model is not yet implemented.

The API exposes a bounded one-shot worker contract in `sima.worker.OutboxDispatcher`. A caller supplies a worker-connection factory and an allowlisted mapping from the exact (event_type, event_version) pair to a handler. Claim/lease commits before execution; for each event, handler effects, inbox deduplication and outbox completion share one transaction. Unknown event versions fail closed instead of reaching an older handler. On an exception that transaction rolls back and only a validated stable error code is saved in a separate failure transaction. No exception text or event payload is logged by this contract.

CI uses a synthetic tenant-scoped effect table and command to prove transactional event emission, dispatcher retry after a handler crash, replay deduplication without repeating the effect, fail-closed rejection of an unregistered event version, and refusal to update a foreign-tenant row. [Run 42066982373](https://github.com/Simplkz/SIMA/actions/runs/42066982373) passed on code commit `9c3ad75916e6f57b14c5fc6874c4fd137e1ab165`: strict lock/export checks, loopback-only Compose, ephemeral PostgreSQL, Alembic upgrade/downgrade/re-upgrade, readiness, and **47/47 tests**. Local Windows tests were not run.

CP-008 is not a production job system yet: no long-running worker service/scheduler, business-domain tables or handlers, domain API commands, admin dead-letter retry endpoint, queue-error UI or external WORM/archive has been added. The migration-operator-only dead-letter retry remains deliberate until an admin permission model is approved. The audit trigger blocks ordinary updates/deletes, but a database owner can change schema or disable it; this is append-only application storage, not tamper-proof external archival. The technical G1 recheck is limited to the synthetic CP-006–008 contracts; full G0 remains NOT PASSED and real data/pilot/production remain blocked.

## CP-010 tenant catalog (synthetic-only)

Migration `0005_catalog` adds tenant-scoped categories and products, the controlled UOM seed (EA, G/KG/T, ML/L, MM/CM/M, M2/M3), typed category attributes, product packages with exact numeric base quantities, optional GTIN with checksum validation, immutable product revisions and archive-only deletion behavior. Composite tenant keys and FORCE RLS protect every tenant-owned catalog table. Product revisions and the CP-008 audit/outbox event are written in the same transaction after the API has established a verified tenant context.

The API exposes authenticated `GET /v1/catalog/units`, `/v1/catalog/categories`, `/v1/catalog/products` and `/v1/catalog/products/{id}`. Tenant selection is checked by `SessionStore.tenant_transaction`; query/body tenant identifiers are ignored. Unknown and cross-tenant product IDs both return the same 404. The app role has SELECT only. Write routes return 403 because CP-006/007 do not yet contain an approved role/action matrix. No new role was added.

[GitHub Actions API run 42082374324](https://github.com/Simplkz/SIMA/actions/runs/42082374324) passed: strict lock/export, loopback Compose, ephemeral PostgreSQL, migration upgrade/downgrade/re-upgrade, readiness and **58/58 tests**. Tests cover two-tenant RLS, duplicate code/GTIN, leading zeroes, composite relation failures, typed attributes, exact package quantities, immutable revision/audit behavior, API session/membership denial, and cleanup. This was a GitHub-hosted synthetic run; local Windows DB testing and hosted Preview were not performed.

Catalog UI, write-role policy, CRUD endpoints, import, suppliers/offers, legal-entity links, inventory and procurement are not implemented. Legal/retention review and full G0 remain open.
