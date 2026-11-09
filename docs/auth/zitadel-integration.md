# ZITADEL OIDC integration for SIM

## Status and boundaries

Owner-provided non-secret settings:
- Corrected issuer (2026-11-10): `https://sim-dev-ukf4rh.eu1.zitadel.cloud` — standard Discovery returned HTTP 200 and the metadata `issuer` matched exactly.
- Previously supplied Client ID: `398843507055387737` — accepted by the corrected instance's authorization endpoint for flow initiation.
- Previously supplied callback: `http://127.0.0.1:4173/api/auth/callback/zitadel` — accepted on a synthetic Authorization Code + PKCE request; no callback was completed.
- Previously supplied post-logout URI: `http://127.0.0.1:4173/` — accepted on an unauthenticated end-session request; no authenticated logout was performed.
- SIM API origin: `http://127.0.0.1:8000` — local runtime has not been verified.

The previous issuer `https://simplkz.eu1.zitadel.cloud` returned HTTP 404 on 2026-11-09. The corrected issuer passed read-only Discovery on 2026-11-10. A synthetic authorization request returned HTTP 302 to `/ui/v2/login/login`; an unauthenticated end-session request returned HTTP 302 to `/ui/v2/login/logout`. These responses show flow initiation was accepted, but no account login, token exchange, callback, session, or authenticated logout was completed. ZITADEL documents Discovery at `{issuer}/.well-known/openid-configuration`; the issuer must return metadata whose `issuer` exactly matches the configured value. [Official endpoint reference](https://zitadel.com/docs/apis/openidoauth/endpoints).

The registered callback differs from the original internal FastAPI callback. This branch adds an exact Next.js same-origin rewrite from `/api/auth/callback/zitadel` to `/v1/auth/callback`, and scopes short-lived state/PKCE cookies to the externally registered callback path. The API only accepts the two exact supported callback paths; no wildcard was added.

Full G0 remains **NOT PASSED**, M2 Runtime **BLOCKED**, CP-002/CP-003 are open, CP-007 remains read-only, and only synthetic test accounts/data are allowed. No secret, token, real identity, 1C connection, Preview, staging, or production deployment was used.

This branch implements a local callback alias only. Read-only console review on 2026-11-10 confirms `SIM Web` is application type `Web`, response type `Code`, authentication method `Basic`, with the `Authorization Code` grant. The exact Redirect URI `http://127.0.0.1:4173/api/auth/callback/zitadel` and Post Logout URI `http://127.0.0.1:4173/` were confirmed in Redirect Settings; owner-approved Development Mode is enabled and both loopback HTTP entries display valid. Basic authentication requires a Client Secret at server-side token exchange; none is stored here. Authlib defaults to `client_secret_basic`, and the flow uses PKCE S256. The owner selected EU, but CP-002/CP-003 legal and infrastructure approval remain open. Test-account availability, MFA policy, protected runtime variables, the local API on port 8000, and hosted login remain unverified.


## Runtime flow

1. The browser follows the SIM link to `GET /v1/auth/login`; the same-origin Next.js rewrite forwards that route to FastAPI.
2. FastAPI fetches the issuer's OIDC Discovery document over HTTPS (loopback HTTP is allowed only in development/test), with a short timeout, no redirects, a 64 KiB response cap, exact issuer comparison, and same-origin validation for the authorization, token, JWKS, and logout endpoints.
3. FastAPI creates the existing one-time database challenge. Authlib creates an Authorization Code request with `openid`, a fresh state and nonce, and PKCE S256. An encrypted, short-lived, HttpOnly, SameSite=Lax cookie holds state and the PKCE verifier; a separate existing challenge cookie binds the callback to the server challenge.
4. ZITADEL returns to the exact configured URI. For the owner-supplied local URI `http://127.0.0.1:4173/api/auth/callback/zitadel`, Next.js rewrites that single path to FastAPI `/v1/auth/callback`. Flow/state cookies use the registered callback path, so the browser sends them on callback. SIM accepts exactly one bounded code and state, checks the encrypted cookie state in constant time, and exchanges the code server-to-server with the same redirect URI and PKCE verifier. Synthetic tests assert exact URI reuse and cookie paths; the ZITADEL allowlist itself was separately checked in the console on 2026-11-10.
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
OIDC_ISSUER=https://sim-dev-ukf4rh.eu1.zitadel.cloud
OIDC_CLIENT_ID=398843507055387737
OIDC_REDIRECT_URI=http://127.0.0.1:4173/api/auth/callback/zitadel
OIDC_POST_LOGOUT_REDIRECT_URI=http://127.0.0.1:4173/
# Required for the confirmed Web + Basic client. Set only in protected local runtime; never commit or share.
SESSION_SECRET=<generate-locally-at-least-32-bytes>
```
Run the web process with `SIMA_API_ORIGIN=http://127.0.0.1:8000`; open SIM consistently at `http://127.0.0.1:4173`. The one exact callback rewrite is enabled only when that API origin is configured. Keep `.env` untracked. Generate the session secret locally and do not paste it into chat, GitHub, or CI. For this confirmed Web + Basic ZITADEL app, keep the client secret in protected local API runtime; do not commit or share it.

The corrected issuer passes standard Discovery with an exact issuer match. The prior issuer returned HTTP 404. The exact callback and post-logout allowlists and owner-approved Development Mode were confirmed in the console on 2026-11-10. Local synthetic testing on worktree `fcb58d5` (not the PR head) passed the fail-closed callback/rewrite and tenant/session Playwright cases 3/3; no hosted login, token exchange, or authenticated SIM session was performed. The actual API origin on port 8000, test-account availability, and a working persistent session store remain unverified. CP-002/CP-003 must be resolved before hosted identity use.

These checks cannot establish legal approval, data residency, a hosted browser login, MFA enforcement, or production readiness.


## Verification status

Synthetic API and browser tests cover the owner-supplied callback path, callback cookie scope, and fail-closed same-origin rewrite. On implementation SHA `a2f1770a321ab20ceb069877850f3c3e60e13da5`, API run [42615238662](https://github.com/Simplkz/SIM/actions/runs/42615238662) and Web run [42615238360](https://github.com/Simplkz/SIM/actions/runs/42615238360) concluded failure before any job step (`steps: []`). One retry of each run ended the same way; job log downloads returned `404 BlobNotFound`. Local synthetic tests on the current working tree pass: `test_config.py` 12/12 and `test_oidc_browser.py` 14/14. No real account login or token exchange has run. See [implementation status](../implementation-status.md).

## Owner work still required

- Confirmed in console: application type Web, response type Code, authentication method Basic, grant Authorization Code. Server-side token exchange requires a Client Secret; it is not present in chat or repository. The exact redirect/post-logout allowlists and local synthetic callback/rewrite are verified; no complete ZITADEL login, token exchange, or authenticated session has been performed. The actual API origin on port 8000, test account, MFA, and protected runtime variables remain unverified.
- In the existing app, verify Authorization Code + PKCE S256, the exact callback `http://127.0.0.1:4173/api/auth/callback/zitadel`, and post-logout URI `http://127.0.0.1:4173/`. Keep the browser hostname as `127.0.0.1`.
- Start and migrate the local synthetic API/session store on `127.0.0.1:8000`, and run the web app at `127.0.0.1:4173`. These ports refused connections during this check, so no local or hosted sign-in has been tested.
- Set a fresh `SESSION_SECRET` locally (at least 32 bytes). Set `OIDC_CLIENT_SECRET` only if the existing app is confidential; never send either value to chat or commit either value.
- Use only the synthetic account and SIM membership for the first real browser check. Confirm login, tenant membership enforcement, and logout before any wider use.
- Owner selected EU as target provider region. CP-002 qualified legal/privacy review and CP-003 infrastructure/processor controls remain open; this is not approval for hosted identity use.

The user has provided a corrected issuer. Do not request it again. If the Client ID or redirect registrations differ in the corrected instance, request only the public non-secret values; never request client or session secrets in chat.
