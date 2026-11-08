# SIM API foundation

This is a minimal FastAPI process. It exposes `GET /health/live` for process liveness and `GET /health/ready`, which performs a bounded PostgreSQL TCP endpoint check. Readiness does not authenticate, execute SQL, verify migrations or assert tenant context; it is only a local dependency-reachability signal. API docs and OpenAPI routes remain disabled until an authenticated contract is ready.

> **Brand and compatibility:** the current product name is SIM. Existing `SIMA_*` environment variables, `sima_*` database settings, the `sima.*` Python package and `X-SIMA-Tenant-ID` header stay unchanged for compatibility; they are technical identifiers, not displayed branding.

## ZITADEL browser OIDC — feature branch

The feature branch `codex/sim-zitadel-oidc-20261109` adds `GET /v1/auth/login` and `GET /v1/auth/callback` over the existing same-origin Next.js rewrite. Authlib Authorization Code + PKCE S256 uses issuer discovery. A five-minute encrypted HttpOnly transaction cookie binds the one-time server challenge; the existing RS256 verifier checks issuer, audience, signature, time claims, nonce and `azp`. SIM then issues only its existing opaque server session. No ID/access/refresh token is retained. Existing `POST /v1/auth/challenge`, `POST /v1/auth/session`, session, tenant-context and logout contracts remain compatible. Logout revokes the local session before optionally redirecting to the configured end-session endpoint.

Cookie SameSite is Lax because the OIDC callback is a top-level cross-site GET; cookies remain HttpOnly and Secure outside development/test. Uvicorn access logs are disabled to avoid recording authorization code/state query parameters. External proxy/edge logs still need operational review. The exact issuer, client identifier and redirect values are owner-created configuration and are blank in `.env.example`.

No ZITADEL account or application has been created or tested. Mocked synthetic unit/ASGI tests do not establish hosted E2E, MFA policy, legal compliance or free-tier eligibility. On implementation SHA `5d1a89b77e7235205be6acbdd104b37e00f82947`, API run [42522000218](https://github.com/Simplkz/SIM/actions/runs/42522000218) and Web run [42522000391](https://github.com/Simplkz/SIM/actions/runs/42522000391) concluded failure before any job steps; tests/typecheck/build did not run, and no runner logs were available. See [integration](../../docs/auth/zitadel-integration.md), [security](../../docs/auth/oidc-security.md), [role and tenant boundary](../../docs/auth/roles-and-tenants.md), and [owner setup](../../docs/auth/zitadel-owner-setup.md). Full G0 remains NOT PASSED; M2 Runtime remains BLOCKED.

## Locked runtime

- Python: `3.14.10` from `.python-version`
- FastAPI: `0.161.1`
- Uvicorn: `0.54.0`
- Transitive lock: `uv.lock`, generated with uv `0.13.7`
- `requirements.txt` is a hash-pinned export from `uv.lock`; CI regenerates it and rejects drift.

## Checks

GitHub Actions [run 42057395294](https://github.com/Simplkz/SIM/actions/runs/42057395294) passed on code commit `9f43a37a88ea1e7daebab5ca5327151a4ee0be9c`: strict committed-lock/export verification, loopback-only Compose validation, ephemeral PostgreSQL start, Alembic upgrade/downgrade/re-upgrade, readiness smoke, and **36/36 synthetic unit/ASGI/database-contract tests**. No local Windows test run was performed. This CI result covers only the synthetic GitHub-hosted environment.

Configuration comes from `.env` or process variables. Copy the root `.env.example` for local synthetic development; it contains no credentials. `SIMA_ENV` accepts development/test/staging/production. Staging and production require a PostgreSQL URL and either complete server-side browser OIDC configuration or the complete legacy issuer/audience/JWKS verifier configuration. The two modes cannot be enabled together. Remote identity and JWKS URLs require HTTPS; HTTP is accepted only for loopback development/test. Configuration errors do not print values.

`GET /health/live` reports process liveness only. `GET /health/ready` returns 503 when no database URL is configured or TCP connection to its host/port fails. On success it reports only `database_tcp: reachable`; a TCP socket does not prove credentials, database name, schema or migration readiness. Responses receive a server-generated request ID and defensive API headers. TLS/HSTS remain deployment/edge responsibilities; authentication flow is described above.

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

No external identity provider is selected or contacted by the tests. The API validates a provider-issued RS256 ID token against configured exact issuer and audience, then verifies the one-time nonce against a short-lived state/cookie challenge. `POST /v1/auth/challenge` issues the challenge; `POST /v1/auth/session` accepts the ID token and returns an HttpOnly, SameSite=Lax opaque session cookie. Only hashes of app session tokens, login challenge values and replayed ID tokens are stored. `POST /v1/auth/logout` revokes the server-side session. No email/name claims are stored.

`GET /v1/auth/session` lists only the caller's current memberships. `GET /v1/tenant-context` treats `X-SIMA-Tenant-ID` as untrusted input and verifies the membership under RLS. Use `SessionStore.tenant_transaction` for future tenant queries: session identity, membership and transaction-local `sima.user_id` / `sima.tenant_id` settings are resolved on the same DB connection.

RLS currently covers only `users`, `tenants`, `memberships`, `legal_entities`, and `membership_legal_entity_scopes`. The app role is SELECT-only for these tables; membership removal revokes the user's active sessions. The SQL tests connect as both `sima_migrator` and the real restricted `sima_app` role, verify cross-tenant and cross-entity row filtering, fail-closed empty context, denied writes, transaction-local context reset and session revocation. Synthetic test setup is cleaned after each case.

This is not production-ready authentication or an independent defense against arbitrary SQL execution using the app credentials: PostgreSQL transaction-local custom settings are trusted only because the API sets them after resolving the opaque session and membership inside the same transaction. Keep database credentials private, use parameterized SQL, and do not expose a SQL execution interface.

Still missing: owner-created ZITADEL application and real issuer config; hosted end-to-end verification; provider-specific MFA policy validation; invitations, recovery, rate limiting, logout notification/back-channel logout, and formal edge-origin policy review. There are no domain routes/jobs/files yet; CP-007 coverage is limited to current identity/legal-entity tables. CP-008 adds the audit/outbox core described below, but its worker process and business handlers remain future work. Keep G0 NOT PASSED and synthetic-only.

Exact verification: GitHub Actions run 42057395294 passed **36/36 tests** plus strict lock/export, loopback Compose, ephemeral PostgreSQL, migration cycle, and readiness checks. The workflow owns and removes its ephemeral database volume. No local Windows database run is implied; exact scope is recorded in the implementation-status document.

## CP-008 transactional audit and outbox

Migration `0004_audit_outbox` adds append-only tenant audit metadata, a deduplicated outbox, inbox idempotency records, lease-based delivery state, progress, bounded retries and a dead-letter state. The event envelope stores identifiers and stable event codes only; it has no arbitrary JSON payload or document content. The database procedure derives actor and tenant from the verified transaction-local CP-006/007 context and checks membership plus optional legal-entity scope. Call `append_audit_outbox` on the same connection and transaction as the future domain mutation so rollback removes both the domain effect and its audit/outbox rows.

`sima_app` may read audit rows through RLS and append through one security-definer procedure; it cannot directly mutate audit or access outbox/inbox tables. `sima_worker` has no direct table grants and can claim leased events, update progress, record an inbox key, complete or fail delivery only through restricted functions. Retry after the bounded attempts is a dead-letter; retrying a dead letter is currently restricted to the migration operator because the product role/permission model is not yet implemented.

The API exposes a bounded one-shot worker contract in `sima.worker.OutboxDispatcher`. A caller supplies a worker-connection factory and an allowlisted mapping from the exact (event_type, event_version) pair to a handler. Claim/lease commits before execution; for each event, handler effects, inbox deduplication and outbox completion share one transaction. Unknown event versions fail closed instead of reaching an older handler. On an exception that transaction rolls back and only a validated stable error code is saved in a separate failure transaction. No exception text or event payload is logged by this contract.

CI uses a synthetic tenant-scoped effect table and command to prove transactional event emission, dispatcher retry after a handler crash, replay deduplication without repeating the effect, fail-closed rejection of an unregistered event version, and refusal to update a foreign-tenant row. [Run 42066982373](https://github.com/Simplkz/SIM/actions/runs/42066982373) passed on code commit `9c3ad75916e6f57b14c5fc6874c4fd137e1ab165`: strict lock/export checks, loopback-only Compose, ephemeral PostgreSQL, Alembic upgrade/downgrade/re-upgrade, readiness, and **47/47 tests**. Local Windows tests were not run.

CP-008 is not a production job system yet: no long-running worker service/scheduler, business-domain tables or handlers, domain API commands, admin dead-letter retry endpoint, queue-error UI or external WORM/archive has been added. The migration-operator-only dead-letter retry remains deliberate until an admin permission model is approved. The audit trigger blocks ordinary updates/deletes, but a database owner can change schema or disable it; this is append-only application storage, not tamper-proof external archival. The technical G1 recheck is limited to the synthetic CP-006–008 contracts; full G0 remains NOT PASSED and real data/pilot/production remain blocked.

## CP-010 tenant catalog (synthetic-only)

Migration `0005_catalog` adds tenant categories/products, controlled UOM seed, typed category attributes, exact numeric package quantities, product-level optional GTIN with checksum, composite tenant keys, and FORCE RLS. Products and categories record immutable, monotonic revisions with archive/restore lifecycle; trusted mutations append a CP-008 audit/outbox event in the same transaction. Physical deletion is blocked.

The API exposes authenticated `GET /v1/catalog/units`, `/v1/catalog/categories`, `/v1/catalog/products` and `/v1/catalog/products/{id}`. Tenant membership is resolved by `SessionStore.tenant_transaction`; query/body tenant values cannot change context. Unknown/cross-tenant product IDs share the same 404. The current `sima_app` role has SELECT only and catalog writes return 403 because an approved role/action matrix does not yet exist. No new roles were added.

GitHub Actions API [run 42084751141](https://github.com/Simplkz/SIM/actions/runs/42084751141) passed lock/export checks, loopback Compose, ephemeral PostgreSQL, migration upgrade/downgrade/re-upgrade, readiness and **60/60 unit/API/SQL tests**. Tests cover RLS, tenant-scoped duplicate constraints, typed values, composite references, package precision, product/category revision immutability, audit events, denied writes and synthetic-fixture cleanup. [Web run 42084751170](https://github.com/Simplkz/SIM/actions/runs/42084751170) passed TypeScript, Playwright 4/4 and production build for the unchanged CP-009 shell.

No local Windows test or hosted Preview was performed. There is no catalog UI/API integration, import, supplier offer, legal-entity link, inventory or procurement. Package and attribute writes are not exposed and do not yet have product-revision snapshot semantics; a separate write contract must define them. GTIN is currently product-level. Legal/retention review and full G0 remain open.

## CP-011 read-only supplier API and web integration

Migrations `0006_supplier_offers` and `0007_supplier_read_api` provide tenant-scoped supplier cards and immutable offer-version reads. `GET /v1/legal-entities` lists only legal entities explicitly scoped to the current user and active tenant. It requires the existing session cookie and `X-SIMA-Tenant-ID`; RLS and query predicates both enforce the scope.

The Next.js workspace uses `GET /v1/auth/session` for available tenants, requires explicit tenant selection, verifies it through `GET /v1/tenant-context`, then requests scoped catalog, supplier and offer data. Responses are checked against the selected tenant before rendering. Offer requests require an explicit supplier and legal-entity selection. Stored price amounts/currencies are rendered unchanged.

Browser requests stay same-origin through the Next rewrite configured by optional server-side `SIMA_API_ORIGIN`. Outside development loopback, the target must use HTTPS and contain only an origin (no path or credentials). No browser cross-origin credential configuration is introduced. The ZITADEL-configurable browser flow is documented in [ZITADEL integration](../../docs/auth/zitadel-integration.md); this branch does not include owner-provided issuer/client settings, so without a verified server session the UI presents no organization or business records.

Security remains read-only: `sima_app` has EXECUTE only on the two fixed-search-path SECURITY DEFINER supplier read functions, no direct supplier-table grants, and `sima_worker` has no supplier grants. Supplier identifiers and all write routes remain unavailable. The legal-entity endpoint uses ordinary SELECT under existing RLS, and the SQL fixture verifies that an unscoped entity in an otherwise authorized tenant is invisible.

GitHub-hosted synthetic validation on web code commit `25b01606329ff3af867561a5f61ef7213759d1d9`: web [run 42227899062: PASS](https://github.com/Simplkz/SIM/actions/runs/42227899062) (TypeScript, Playwright **4/4**, Next.js production build); API [run 42227898735: PASS](https://github.com/Simplkz/SIM/actions/runs/42227898735) (locked dependency/export, loopback-only PostgreSQL, Alembic upgrade/downgrade/re-upgrade, **75/75 unit/API/SQL tests**). Playwright uses route mocks, not a live server session. No local Windows checks, hosted Preview, real records, staging, or production were tested.

## CP-012a1 — bounded in-memory CSV parser (synthetic-only)

The current feature branch adds a standard-library CSV parser core and unit contracts. It accepts UTF-8 (including BOM) by default; Windows-1251 is accepted only when explicitly selected. Delimiter detection is limited to comma, semicolon, tab, and pipe, and fails closed when the sample is ambiguous. Headers must be present, nonblank, and unique after trim/case-fold. Rows must match the header width. Blank rows are skipped. Formula-like cells remain inert strings.

Every call must supply `CsvLimits` (file bytes, data rows, columns, and per-cell characters); the parser defines no product/default upload limits. It rejects values outside those caller-provided bounds, returns stable content-free error codes and positions, and does not echo cell contents. The parser operates on an in-memory byte string only: it has no upload route, temporary or permanent file storage, persistence, domain mapping, or import/apply operation.

Synthetic unit coverage is in `tests/test_csv_parser.py`. GitHub-hosted validation passed on code head `b525da5b172cec71a9f5af6124cfef077c41bc8d`: API [run 42249905214: PASS](https://github.com/Simplkz/SIM/actions/runs/42249905214) completed lock/export verification, loopback-only Compose, the ephemeral PostgreSQL migration cycle, and **95/95 synthetic unit/API/SQL tests** (16 CSV parser tests included). Web [run 42249905353: PASS](https://github.com/Simplkz/SIM/actions/runs/42249905353) completed TypeScript, Playwright **4/4**, and the Next.js production build as regression checks for the existing shell. These runs used GitHub-hosted synthetic CI; no local Windows tests, hosted Preview, or real data were used. This slice does not implement XLSX, file upload, archive inspection, antivirus scanning, retention/deletion, or measured production resource caps. CP-002/CP-003 and full G0 remain open; use synthetic inputs only. No real files, hosted storage, staging, production, or pilot are authorized.


## CP-012a2 — read-only XLSX parser (synthetic-only)

This feature branch adds a pure in-memory XLSX inspection and row iterator. It requires explicit caller-supplied limits for archive bytes/entries, expanded bytes/member size/compression ratio, sheet/row/column/cell counts, shared strings, cell characters, and XML depth. These are test budgets, not product upload limits. There is no upload route, temporary/permanent storage, domain mapping, or import/apply operation.

ZIP members and CRCs are checked without extraction before XML parsing or openpyxl receives the workbook. The preflight rejects encrypted/unsupported/duplicate/traversal ZIP members, missing OOXML parts, external relationships, DTD/entity XML, active/embedded content, and out-of-budget dimensions/cells. Sheet dimensions are derived from validated worksheet cell coordinates rather than trusted from workbook metadata. The caller must select an explicit visible sheet; the parser never chooses one. openpyxl is opened with read_only=True, data_only=False, keep_links=False, and keep_vba=False. Formula cells are returned only as kind="formula" with a null value; cached formula values are discarded. The preflight also bounds the shared-string table and rejects invalid shared-string indexes before openpyxl can index the table. Callers should consume the iterator rather than materialize unbounded rows.

The parser and tests use only synthetic workbooks generated in memory. A 100,000-data-row stress case records CI elapsed time and traced peak memory; 100,000 rows remains a test target, not a production limit. On parser-fix commit `11a0749deb355b6e5001185a6bf82ded1580f4f9`, GitHub-hosted API [run 42262102868: PASS](https://github.com/Simplkz/SIM/actions/runs/42262102868) verified `uv lock --check`, locked sync and hash-pinned export with no diff, loopback-only Compose, ephemeral PostgreSQL migration upgrade/downgrade/re-upgrade, readiness, and **117/117 synthetic unit/API/SQL tests**, including 22 XLSX parser tests. Its stress line was `rows=100001 archive_bytes=1242334 elapsed_ms=27537.8 peak_traced_bytes=14475068`; 100,001 includes the header plus 100,000 synthetic data rows. This is a GitHub-hosted measurement, not a production limit. Web [run 42262102953: PASS](https://github.com/Simplkz/SIM/actions/runs/42262102953) passed TypeScript, existing-shell Playwright 4/4, and the Next.js production build; it is not a browser-based workbook test. Earlier candidate runs 42256121020 (test fixtures) and 42257045461 (duplicate lock entry) failed and were corrected; these final successful runs supersede them. No local Windows run was performed. Full G0 remains NOT PASSED; hosted uploads/storage and real files remain prohibited.

Dependency choice and official-source comparison: see [CP-012 XLSX parser decision](../../docs/domain/CP-012-XLSX-PARSER-DESIGN.md).


## M2 synthetic integration core

An opt-in, in-memory M2 exercise is available only when `SIMA_ENABLE_SYNTHETIC_M2=true` and `SIMA_ENV` is development or test. The flag defaults to false; configuration rejects enabling it in staging/production. Its routes still require the existing authenticated tenant session. The local simulator has synthetic records only and exposes UNKNOWN for installed 1C platform/configuration versions, interface and published object names.

- `POST /v1/synthetic/integration/sync` accepts only `{"mode":"full"}` or `{"mode":"delta"}`; no tenant or source context comes from the body.
- `GET /v1/synthetic/integration/dashboard` returns only M1-normalized records, run/checkpoint metadata and explicit unknown freshness.
- Full snapshots require an explicit complete marker. Missing rows are reported by reconciliation and never delete existing records.
- Delta cursor tokens are opaque and only compared for exact equality. No revision ordering/current-version selection is performed. Records with no source revision fail closed for sync idempotency.
- Retries are bounded simulator retries with no external delay. Checkpoints and idempotency state live only in process memory and disappear on restart; they are not production sync infrastructure.
- No HTTP client, 1C endpoints/object names, database writes, migrations, persistence, real credentials or business data are included. CP-007 remains read-only; M2 runtime adapter remains blocked by evidence gates.
