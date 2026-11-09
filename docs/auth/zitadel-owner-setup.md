# ZITADEL Cloud owner setup checklist

The owner previously supplied issuer `https://simplkz.eu1.zitadel.cloud` and, on 2026-11-10, corrected it to `https://sim-dev-ukf4rh.eu1.zitadel.cloud`. A read-only request to the corrected issuer's standard Discovery URL returned HTTP 200 and its `issuer` field matched exactly. A synthetic Authorization Code + PKCE request with the previously supplied Client ID `398843507055387737` and callback `http://127.0.0.1:4173/api/auth/callback/zitadel` returned HTTP 302 to the login UI; an unauthenticated end-session request with post-logout URI `http://127.0.0.1:4173/` returned HTTP 302 to the logout UI. These probes did not complete a login, token exchange, callback, or logout. The previous issuer returned HTTP 404. The exact Redirect URI `http://127.0.0.1:4173/api/auth/callback/zitadel` and Post Logout URI `http://127.0.0.1:4173/` were confirmed in Redirect Settings on 2026-11-10. After owner approval, Development Mode is enabled for `SIM Web`; both loopback HTTP URI rows display valid. The actual API origin `http://127.0.0.1:8000` remains untested. No secret is stored here.

## 1. Resolve the regional/legal gate first

The owner selected the EU region for the provider instance. This records a target-region preference, not CP-002 legal approval or CP-003 infrastructure acceptance. Before hosted identity use, obtain qualified Kazakhstan privacy/legal review and assess applicable processing terms, subprocessors, transfer/residency, retention, security, backups, and operational controls. Full G0 remains NOT PASSED.

## 2. Verify the owner-created synthetic test application

1. Sign in to the ZITADEL Management Console using the owner's account.
2. Confirm the existing organization/project/app are dedicated to synthetic testing. Do not create duplicates or use a SIM customer organization.
3. The existing `SIM Web` application was checked read-only on 2026-11-10: Application Type `Web`, Response Type `Code`, Authentication Method `Basic`, Grant Type `Authorization Code`. The SIM client requests PKCE S256. Do not change application settings as part of this verification.
4. This Basic-authenticated Web client requires a Client Secret for token exchange. Store it only in protected local API runtime; never copy it into chat, GitHub, or this worksheet.
5. Verify the issuer's standard Discovery endpoint and check the returned issuer exactly matches the configured issuer.
6. Confirm the owner-reported local test URIs in the existing app configuration:
   - Redirect URI: `http://127.0.0.1:4173/api/auth/callback/zitadel`
   - Post-logout redirect URI: `http://127.0.0.1:4173/`
   Development Mode was enabled for `SIM Web` on 2026-11-10 after owner approval so these exact loopback HTTP URIs validate. Open the web app on this exact host and port; do not mix `localhost` and `127.0.0.1`.
7. Do not add wildcard redirect URIs. The feature branch remains excluded from Vercel Preview; no Preview callback is authorized.
8. The corrected issuer `https://sim-dev-ukf4rh.eu1.zitadel.cloud` passes Discovery with an exact issuer match. A read-only Authorization Code + PKCE request using Client ID `398843507055387737` and callback `http://127.0.0.1:4173/api/auth/callback/zitadel` returned HTTP 302 to the ZITADEL login UI. A no-session end-session request using the registered post-logout URI returned HTTP 302 to the logout UI. These probes show flow initiation only; they do not complete a login, token exchange, callback, or logout. The console confirms Web + Basic + Authorization Code, so token exchange needs a server-side Client Secret.
9. Set a synthetic test user and MFA policy in the test project. Verify available MFA controls directly in the console and on the current Free plan; do not assume an admin-specific step-up policy is enforced by SIM.

Official console guidance: [create an OIDC application](https://zitadel.com/docs/guides/integrate/login/oidc/login-users), [recommended OIDC flows](https://zitadel.com/docs/guides/integrate/login/oidc/oauth-recommended-flows), and [logout](https://zitadel.com/docs/guides/integrate/login/oidc/logout).

## 3. Configure only local protected variables

Keep values in an untracked `.env` or the local shell. Never paste secrets into chat, GitHub, issue comments, CI output, or a tracked file.

```dotenv
SIMA_ENV=development
OIDC_ISSUER=https://sim-dev-ukf4rh.eu1.zitadel.cloud
OIDC_CLIENT_ID=398843507055387737
OIDC_CLIENT_SECRET=
OIDC_REDIRECT_URI=http://127.0.0.1:4173/api/auth/callback/zitadel
OIDC_POST_LOGOUT_REDIRECT_URI=http://127.0.0.1:4173/
SESSION_SECRET=<fresh-random-secret-of-at-least-32-bytes>
```

Generate `SESSION_SECRET` locally with a trusted cryptographic random generator, for example Python's `secrets.token_urlsafe(48)`; never write its output into GitHub. For this confirmed Web + Basic application, `OIDC_CLIENT_SECRET` is required for server-side token exchange. The session secret is required for browser flow in all environments.

For local web development, start Next with `SIMA_API_ORIGIN=http://127.0.0.1:8000` in its environment; this enables the exact callback rewrite to FastAPI. Compose passes OIDC values into the loopback-only API container. Run the existing migration before login so the server challenge and session procedures/tables exist.

## 4. Validate the synthetic flow

- Discovery issuer and all advertised endpoints match the exact issuer origin.
- Sign in through ZITADEL and check the browser returns to `/workspace`.
- Confirm only the opaque `sima_session` cookie exists; no tokens appear in localStorage.
- Confirm a synthetic identity without SIM membership receives no tenant data.
- Confirm an approved synthetic membership sees only its own tenant and allowed legal-entity scope.
- Confirm wrong issuer/audience/signature, expired token, wrong nonce/state and repeated callback fail closed.
- Log out and confirm the SIM session is revoked even if ZITADEL is temporarily unavailable.
- Verify the ZITADEL session ends and the browser returns only to the configured post-logout URI.
- Test MFA manually in the test tenant and record precisely what the Free plan lets the owner configure.

These checks need actual owner-created test infrastructure and must be reported separately from mocked CI unit tests. No live test has been run yet.

## 5. Safe metadata for the repository record

The corrected issuer, application type, token-endpoint authentication method, and exact redirect/post-logout allowlists are verified as described above. The local API origin and synthetic account/MFA details remain open. Provide only safe metadata:
- whether a synthetic test account is available (no name/email);
- synthetic test-account availability without account names or emails;
- observed MFA configuration and plan limits;
- date of the check and any non-confidential official evidence link.

Do not put Client Secret, user passwords, recovery codes, ID/access/refresh tokens, private keys, personal data, or confidential contract material in GitHub. A protected deployment secret store and Preview/OIDC plan would require a separate owner-approved task; this branch does not configure one.

## 6. Current blockers

- Issuer Discovery, application type, response type, authentication method, grant type, and unauthenticated flow initiation are verified. Token exchange, actual browser callback/session, and local API remain untested.
- No hosted ZITADEL sign-in, token exchange, callback, SIM session, or authenticated logout has been performed. The separate local synthetic callback/rewrite and tenant/session Playwright suite passed 3/3 on worktree `fcb58d5` (not the PR head), with OIDC unset; it verifies fail-closed behavior only.
- Owner selected EU. CP-002 still needs qualified legal/privacy review of the actual processing terms and data flows.
- CP-003 infrastructure, protected secret-store, edge logging, backup and recovery decisions remain open.
- Full G0 is **NOT PASSED**; M2 Runtime is **BLOCKED**.
