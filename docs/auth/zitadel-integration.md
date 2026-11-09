# ZITADEL OIDC integration for SIM

## Status and boundaries

Owner-provided non-secret settings (2026-11-09):
- Issuer: `https://simplkz.eu1.zitadel.cloud`
- Client ID: `398843507055387737`
- Registered callback: `http://127.0.0.1:4173/api/auth/callback/zitadel`
- Registered post-logout URI: `http://127.0.0.1:4173/`
- SIM API origin: `http://127.0.0.1:8000`

These values are owner-reported and have not yet been verified against the ZITADEL console. On 2026-11-09 the supplied issuer's standard Discovery URL returned HTTP 404, while the local API (ports 8000) and web app (4173) refused connections from this execution environment. No hosted login or local application flow was completed. ZITADEL documents Discovery at `{issuer}/.well-known/openid-configuration`; the issuer must return metadata whose `issuer` exactly matches the configured value. [Official endpoint reference](https://zitadel.com/docs/apis/openidoauth/endpoints).

The registered callback differs from the original internal FastAPI callback. This branch adds an exact Next.js same-origin rewrite from `/api/auth/callback/zitadel` to `/v1/auth/callback`, and scopes short-lived state/PKCE cookies to the externally registered callback path. The API only accepts the two exact supported callback paths; no wildcard was added.

Full G0 remains **NOT PASSED**, M2 Runtime **BLOCKED**, CP-002/CP-003 are open, CP-007 remains read-only, and only synthetic test accounts/data are allowed. No secret, token, real identity, 1C connection, Preview, staging, or production deployment was used.

This branch implements a local callback alias only; it does not establish that the issuer, client, redirect allowlist, app type, test account, MFA, or protected runtime variables are correct. The ZITADEL Cloud Free region and CP-002/CP-003 review remain independent blockers for hosted identity use.


## Runtime flow

1. The browser follows the SIM link to `GET /v1/auth/login`; the same-origin Next.js rewrite forwards that route to FastAPI.
2. FastAPI fetches the issuer's OIDC Discovery document over HTTPS (loopback HTTP is allowed only in development/test), with a short timeout, no redirects, a 64 KiB response cap, exact issuer comparison, and same-origin validation for the authorization, token, JWKS, and logout endpoints.
3. FastAPI creates the existing one-time database challenge. Authlib creates an Authorization Code request with `openid`, a fresh state and nonce, and PKCE S256. An encrypted, short-lived, HttpOnly, SameSite=Lax cookie holds state and the PKCE verifier; a separate existing challenge cookie binds the callback to the server challenge.
4. ZITADEL returns to the exact configured URI. For the owner-supplied local URI `http://127.0.0.1:4173/api/auth/callback/zitadel`, Next.js rewrites that single path to FastAPI `/v1/auth/callback`. Flow/state cookies use the registered callback path, so the browser sends them on callback. SIM accepts exactly one bounded code and state, checks the encrypted cookie state in constant time, and exchanges the code server-to-server with the same redirect URI and PKCE verifier. Synthetic tests assert exact URI reuse and cookie paths; they do not verify the ZITADEL allowlist.
5. The existing PyJWT verifier validates the ID token signature (RS256, issuer JWKS), issuer, client audience, expiry, issued-at, subject, nonce, and authorized party where applicable. The existing database procedure atomically consumes the challenge and replay digest, resolves identity by `issuer + sub`, and issues a random opaque SIM session.
6. Only the opaque SIM session is returned in a HttpOnly cookie. Raw ID/access/refresh tokens are not persisted in the browser or SIM database; the existing replay defense stores a one-way ID-token digest. The client does not use the ID token as an API credential.
7. Session and tenant APIs remain the source of application access. The UI does not receive organization or role claims as authorization.

Callback failures return a generic error redirect. Discovery/start failures return a content-free HTTP 503; provider error text, codes, tokens, and exception details are not included in user-facing messages. Uvicorn access logs are disabled because callback query strings contain one-time values.

## Session and logout behavior

The existing server-side session store remains authoritative. Session lifetime is bounded by both the ID token expiry and `SIMA_SESSION_TTL_SECONDS` (default 8 hours; configurable 15 minutes–24 hours). Membership changes and explicit SIM logout use the existing server revocation behavior. With browser OIDC enabled, logout first requires a matching Origin header (or a same-origin Referer when Origin is absent); invalid or missing origin is rejected before session state changes. Logout then revokes the SIM session, clears its cookie, and optionally returns the browser to the registered ZITADEL end-session endpoint. If discovery is unavailable, local logout still completes.

No ID token is retained for `id_token_hint`; the logout redirect uses the configured client ID and exact registered post-logout URI. Provider-initiated back-channel logout is not implemented. Revocation at ZITADEL does not currently invalidate an already-issued SIM session until SIM revokes it, membership is removed, or the SIM session expires.

## Roles, tenant and legal-entity scope

Authentication proves an external identity; SIM owns memberships, business roles, permissions, tenant selection, legal-entity scope, and RLS. Identity mapping remains `issuer + sub`. ZITADEL role or organization claims do not grant SIM access. A client-supplied tenant identifier remains untrusted and is validated by existing server/database checks. See [roles and tenants](roles-and-tenants.md).

No new schema, migration, roles, permissions, tenant policy, or CP-007 write grant is introduced. Catalog reads remain subject to existing RLS; writes remain prohibited.

## Runtime dependencies

- Authlib 1.9.5 supplies the OAuth 2 authorization-code client and PKCE S256 handling.
- HTTPX2 2.16.0 supplies bounded, asynchronous HTTPS requests for discovery and token exchange with redirects and environment proxy discovery disabled.
- PyJWT remains the SIM ID-token signature and claims verifier. Its accepted algorithm remains RS256 only.
- All direct and transitive runtime dependencies are pinned in `apps/api/pyproject.toml`, `uv.lock`, and the hash-pinned `requirements.txt`.

No dependency was added for browser token storage or client-side authentication.

## Local synthetic configuration

Use only the synthetic ZITADEL test account and synthetic SIM membership. The owner supplied these non-secret values:
```dotenv
SIMA_ENV=development
OIDC_ISSUER=https://simplkz.eu1.zitadel.cloud
OIDC_CLIENT_ID=398843507055387737
OIDC_REDIRECT_URI=http://127.0.0.1:4173/api/auth/callback/zitadel
OIDC_POST_LOGOUT_REDIRECT_URI=http://127.0.0.1:4173/
# OIDC_CLIENT_SECRET is blank for a public PKCE client; set only in protected local env if required.
SESSION_SECRET=<generate-locally-at-least-32-bytes>
```
Run the web process with `SIMA_API_ORIGIN=http://127.0.0.1:8000`; open SIM consistently at `http://127.0.0.1:4173`. The one exact callback rewrite is enabled only when that API origin is configured. Keep `.env` untracked. Generate the session secret locally and do not paste it into chat, GitHub, or CI. If the ZITADEL app is confidential, keep its client secret in a protected local runtime; do not commit it.

The supplied issuer returned HTTP 404 at its standard Discovery URL during the check on 2026-11-09, and local ports 8000/4173 were not listening from the execution environment. Correct/confirm the exact issuer URL in the ZITADEL console and start the local API and web stack before attempting a browser flow. The API must have its required identity migration and a working session store before login. Continue to verify that only membership-authorized tenant data appears and that logout revokes the SIM session.

These checks cannot establish legal approval, data residency, a hosted browser login, MFA enforcement, or production readiness.


## Verification status

Synthetic API and browser tests now cover the owner-supplied callback path, callback cookie scope, and fail-closed same-origin rewrite. On implementation SHA `a2f1770a321ab20ceb069877850f3c3e60e13da5`, API run [42615238662](https://github.com/Simplkz/SIM/actions/runs/42615238662) and Web run [42615238360](https://github.com/Simplkz/SIM/actions/runs/42615238360) concluded failure before any job step (`steps: []`). One retry of each run ended the same way; the GitHub connector returned `404 BlobNotFound` for job logs. Therefore unit tests, typecheck, Playwright, and production build were not executed and are not claimed as passing. See [implementation status](../implementation-status.md).

## Owner work still required

- Confirm the exact base issuer from the ZITADEL console. The supplied value `https://simplkz.eu1.zitadel.cloud` returned HTTP 404 at its standard OIDC Discovery URL in the 2026-11-09 check; do not proceed until the discovery response returns an exact matching `issuer`.
- In the existing app, verify Authorization Code + PKCE S256, the exact callback `http://127.0.0.1:4173/api/auth/callback/zitadel`, and post-logout URI `http://127.0.0.1:4173/`. Keep the browser hostname as `127.0.0.1`.
- Start and migrate the local synthetic API/session store on `127.0.0.1:8000`, and run the web app at `127.0.0.1:4173`. These ports refused connections during this check, so no local or hosted sign-in has been tested.
- Set a fresh `SESSION_SECRET` locally (at least 32 bytes). Set `OIDC_CLIENT_SECRET` only if the existing app is confidential; never send either value to chat or commit either value.
- Use only the synthetic account and SIM membership for the first real browser check. Confirm login, tenant membership enforcement, and logout before any wider use.
- Obtain the still-open qualified CP-002 and infrastructure CP-003 reviews before hosted real-identity use; Free-plan regional suitability remains unresolved.

The user has already provided the non-secret issuer/client/callback/post-logout/API metadata recorded above. Do not request those values again; only report a corrected issuer or other non-secret discrepancies after checking the console.
