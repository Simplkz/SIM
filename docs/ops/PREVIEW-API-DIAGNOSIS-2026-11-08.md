# Preview API diagnosis and synthetic verification plan

Checked 2026-11-08 from draft PR #47 head `19a235bd4124e7051d111538e96d2e54a06d1c79`. Investigation only; no runtime or configuration changes.

## Confirmed cause

The Preview page is served by the Vercel Next.js project with Root Directory `apps/web`. That project has no environment variables, including no `SIMA_API_ORIGIN`, and no FastAPI service is configured in this Vercel project.

The web client requests relative same-origin endpoints such as `/v1/auth/session`. In `apps/web/next.config.ts`, the server rewrite to `SIMA_API_ORIGIN` is created only when that setting exists; otherwise `rewrites()` returns an empty list. In the current Preview at the checked head, direct navigation to `/v1/auth/session` returned the Next.js 404 page (“This page could not be found”), confirming there is no same-origin API route/backend target.

In `workspace-shell.tsx`, session bootstrap treats only API 401 and 503 as known states; other errors become `unavailable`, which displays “Не удалось связаться с SIM API”. Thus the visible message is a generic fallback for a missing route as well as a network failure. The root cause is missing API routing/service configuration, not evidence of a tenant/RLS denial or bad business data.

The FastAPI code exists under `apps/api`, but it is not deployed by this `apps/web` Vercel project. The API's `GET /v1/auth/session` needs an application session store. Browser OIDC/PKCE is not connected, and no authenticated SIM session exists in Preview.

M2 synthetic integration routes are separately guarded: `SIMA_ENABLE_SYNTHETIC_M2=true` is accepted only when `SIMA_ENV` is `development` or `test`; configuration rejects it for staging/production, and those routes still require a verified tenant session. Do not turn this flag on in a hosted Preview or weaken that guard.

## Safe synthetic-only plan

### 1. CI-only end-to-end verification

Use GitHub Actions, not the hosted Preview, for the first browser-to-API check:

1. Start the existing API test harness with an ephemeral synthetic database/fixture (or the existing in-memory test session adapter) and loopback-only binding.
2. Start the Next.js app in development/test mode with `SIMA_API_ORIGIN=http://127.0.0.1:<ephemeral-port>`; this is permitted by the existing rewrite validation only for non-production loopback.
3. Use Playwright to check that `/v1/*` reaches the synthetic API through the same-origin rewrite, that missing/expired test sessions fail closed, and that a synthetic authorized session can read only its tenant fixtures. Include a foreign-tenant negative case and verify that no write route is exposed.
4. Use ephemeral fixture cleanup even on failure. No credentials, customer data, external service, or network tunnel.

This separates the API/web contract from Vercel hosting while reusing the existing GitHub-hosted API and Web checks. It is a proposed verification increment; it has not been implemented or run in this branch.

### 2. Hosted Preview API — blocked

A browser Preview that reads authenticated data would first need a separate HTTPS FastAPI Preview service and an isolated synthetic store. Vercel Authentication protects the web deployment but is not a SIM OIDC session and does not authorize tenant API requests. Do not bypass CP-007 or add a public synthetic-session shortcut.

Only after separate approval of the hosting/region and secret-handling approach (CP-002/CP-003), plus a valid synthetic test-session strategy, should a Preview-only `SIMA_API_ORIGIN` be configured to that dedicated HTTPS API. Keep Production variables empty and verify the environment/commit before any deployment. OIDC, credentials, real data, staging, and production remain out of scope here.

## Exact limits and status

- No API origin was configured; no backend request reached a database in the observed Preview.
- No API, schema, migration, role, permission, CP-007, OIDC, 1C, or business data was changed or connected.
- Only the authenticated Preview landing/workspace behavior and same-origin 404 were observed; this is not an API integration test.
- PR #47 remains open/draft and unmodified by this branch. Full G0 remains **NOT PASSED**.

## CI-only Next.js/FastAPI loopback acceptance — 2026-11-08

The proposed browser-to-API check is implemented in this feature branch. GitHub Actions starts a test-only FastAPI process bound to 127.0.0.1:4174 and Next.js bound to 127.0.0.1:4173 with the existing same-origin rewrite. A Playwright browser reaches only /v1 through Next.js.

The harness uses a fixed in-memory session map and the checked-in synthetic M2 fixture. It checks anonymous 401 responses, a synthetic tenant-A read, rejection of tenant B under tenant-A's session, an independent empty tenant-B read, and that tenant A's response remains unchanged after the rejected request. Browser cookies are cleared in a finally block; the in-memory API server is owned by Playwright webServer and is terminated when the run ends. No database or temporary persistent fixture is created.

The harness is guarded by SIMA_LOOPBACK_API_E2E=true, uses no OIDC, credentials, real data, or 1C, and is not enabled in hosted Preview. It does not change API runtime, schema, roles, permissions, or CP-007. Implementation SHA bff7aa825f3f55ba5588c2d7c9dd7fbac1f6d7db passed exact-SHA checks: Web [run 42473783540](https://github.com/Simplkz/SIM/actions/runs/42473783540) — TypeScript, browser acceptance (5/5 passed, including the loopback test), and production build; API [run 42473783562](https://github.com/Simplkz/SIM/actions/runs/42473783562) — locked dependency/export checks, loopback Compose/migration cycle, and 224/224 synthetic tests in 36.756s. The final documentation-only commit is checked separately by Web Actions.
