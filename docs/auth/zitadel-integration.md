# ZITADEL OIDC integration for SIM

## Status and boundaries

This branch adds a provider-neutral browser flow configured for ZITADEL Cloud. The owner reports (2026-11-09) that a ZITADEL Cloud instance and SIM OIDC application have been created. That setup has not been independently inspected: no exact issuer, client ID, registered redirect/post-logout URI, MFA policy, test-account evidence, or protected runtime configuration is available to this GitHub-only workflow. The actual allowlist match and hosted browser flow therefore remain **unverified**; no credentials were read or written to GitHub.

Full G0 remains **NOT PASSED** and M2 Runtime remains **BLOCKED**. Real identities and customer data must not use this integration until CP-002 and CP-003 reviews are complete. ZITADEL Cloud Free currently lists data residency in the EU, US, Switzerland, and Australia, not Kazakhstan. This is an unresolved data-location issue for a Kazakhstan product, not a legal conclusion. See [owner setup](zitadel-owner-setup.md) and [official pricing](https://zitadel.com/pricing).

## Runtime flow

1. The browser follows the SIM link to `GET /v1/auth/login`; the same-origin Next.js rewrite forwards that route to FastAPI.
2. FastAPI fetches the issuer's OIDC Discovery document over HTTPS (loopback HTTP is allowed only in development/test), with a short timeout, no redirects, a 64 KiB response cap, exact issuer comparison, and same-origin validation for the authorization, token, JWKS, and logout endpoints.
3. FastAPI creates the existing one-time database challenge. Authlib creates an Authorization Code request with `openid`, a fresh state and nonce, and PKCE S256. An encrypted, short-lived, HttpOnly, SameSite=Lax cookie holds state and the PKCE verifier; a separate existing challenge cookie binds the callback to the server challenge.
4. ZITADEL returns to the fixed `/v1/auth/callback` URI. SIM accepts exactly one bounded code and state, checks the encrypted cookie state in constant time, and exchanges the code server-to-server with the original redirect URI and PKCE verifier. The exact `OIDC_REDIRECT_URI` setting is sent in both authorization and token-exchange requests; synthetic tests assert the strings are identical. This does not prove the external ZITADEL allowlist matches.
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

1. Create a local `.env` from `.env.example`; do not commit it.
2. Set the issuer and Client ID from an owner-created ZITADEL test application. Leave the secret blank for a public PKCE app; for the recommended server-side Web application, place the generated secret only in a protected local environment variable.
3. Register exactly `http://localhost:4173/v1/auth/callback` and `http://localhost:4173/` as local redirect and post-logout URIs, with ZITADEL's development-mode HTTP exception enabled. Use the exact browser hostname consistently.
4. Set `SESSION_SECRET` to a fresh random value of at least 32 bytes outside GitHub. It encrypts the short-lived PKCE transaction cookie and must be stable across API replicas.
5. Start the loopback-only API/database stack and complete the identity migration. Run the web app with `SIMA_API_ORIGIN=http://127.0.0.1:8000` so the existing same-origin rewrite reaches FastAPI.
6. Open `http://localhost:4173`, sign in, confirm the callback returns to `/workspace`, and verify that an identity without a SIM membership receives no tenant data. Logout should revoke the SIM session before redirecting to ZITADEL.

Use only synthetic accounts and test organizations. The owner reports the instance/app created, but exact non-secret issuer/client/callback metadata and access to the protected runtime variables are still unavailable here. Hosted ZITADEL testing remains blocked until those values can be safely configured and CP-002/CP-003 permit the test.

## Verification status

Automated tests are authored against synthetic metadata, a fake OAuth client, and an in-memory session-store contract. They do not prove the owner's ZITADEL tenant, configured client, MFA policy, hosted availability, legal basis, or browser flow against ZITADEL Cloud. For implementation SHA `5d1a89b77e7235205be6acbdd104b37e00f82947`, API run [42522000218](https://github.com/Simplkz/SIM/actions/runs/42522000218) and Web run [42522000391](https://github.com/Simplkz/SIM/actions/runs/42522000391) both failed before job steps; the tests/typecheck/build were not executed. See [implementation status](../implementation-status.md).

## Owner work still required

The owner reports that the test instance and OIDC app exist. Supply only non-secret safe metadata to the setup record: issuer URL, client ID, registered callback and post-logout URIs, application type/auth method, and check date. Store any client secret and the session secret only in a protected runtime; never put them in GitHub or chat. Confirm the registered callback exactly equals `OIDC_REDIRECT_URI`. Review Free plan residency and limits, select an acceptable MFA policy, and obtain qualified CP-002/CP-003 approval before testing real identities.
