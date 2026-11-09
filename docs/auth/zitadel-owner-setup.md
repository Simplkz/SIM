# ZITADEL Cloud owner setup checklist

The owner previously supplied issuer `https://simplkz.eu1.zitadel.cloud` and, on 2026-11-10, corrected it to `https://sim-dev-ukf4rh.eu1.zitadel.cloud`. A read-only request to the corrected issuer's standard Discovery URL returned HTTP 200 and its `issuer` field matched exactly. A synthetic Authorization Code + PKCE request with the previously supplied Client ID `398843507055387737` and callback `http://127.0.0.1:4173/api/auth/callback/zitadel` returned HTTP 302 to the login UI; an unauthenticated end-session request with post-logout URI `http://127.0.0.1:4173/` returned HTTP 302 to the logout UI. These probes did not complete a login, token exchange, callback, or logout. The previous issuer returned HTTP 404. The local API origin `http://127.0.0.1:8000` and app type/client authentication method are not verified. No secret is stored here.

## 1. Resolve the regional/legal gate first

The ZITADEL Cloud Free pricing page lists data residency choices as EU, US, Switzerland, and Australia; it does not list Kazakhstan. It also lists 100 Daily Active Users. The same public page says “all security features” but the detailed feature table does not establish the exact MFA policies available to this particular instance. This is a **technical procurement fact**, not a legal conclusion.

Before inviting real people or sending production identity data, obtain qualified Kazakhstan privacy/legal review under CP-002, review the current terms and subprocessors, decide whether one of the offered regions is legally and contractually acceptable, and record the result. If KZ-only residency is required, Free hosted ZITADEL does not meet that requirement based on its published region list. Do not upgrade or pay automatically; compare self-hosting or another provider only as a separately approved decision. Full G0 remains NOT PASSED.

## 2. Verify the owner-created synthetic test application

1. Sign in to the ZITADEL Management Console using the owner's account.
2. Confirm the existing organization/project/app are dedicated to synthetic testing. Do not create duplicates or use a SIM customer organization.
3. Locate the owner-created SIM OIDC application and verify its exact application type and authentication method; SIM requires Authorization Code with PKCE S256.
4. Keep any client secret server-side only if the selected Web app requires one. Never copy it into chat, GitHub, or this worksheet.
5. Verify the issuer's standard Discovery endpoint and check the returned issuer exactly matches the configured issuer.
6. Confirm the owner-reported local test URIs in the existing app configuration:
   - Redirect URI: `http://127.0.0.1:4173/api/auth/callback/zitadel`
   - Post-logout redirect URI: `http://127.0.0.1:4173/`
   Enable the console's development-mode exception for loopback HTTP if required. Open the web app on this exact host and port; do not mix `localhost` and `127.0.0.1`.
7. Do not add wildcard redirect URIs. The feature branch remains excluded from Vercel Preview; no Preview callback is authorized.
8. The corrected issuer `https://sim-dev-ukf4rh.eu1.zitadel.cloud` passes Discovery with an exact issuer match. A read-only Authorization Code + PKCE request using Client ID `398843507055387737` and callback `http://127.0.0.1:4173/api/auth/callback/zitadel` returned HTTP 302 to the ZITADEL login UI. A no-session end-session request using the registered post-logout URI returned HTTP 302 to the logout UI. These probes confirm the provider accepted the public client/redirect parameters for flow initiation, but do not complete a login, token exchange, or logout. Verify app type and whether token exchange needs a Client Secret in the console.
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

Generate `SESSION_SECRET` locally with a trusted cryptographic random generator, for example Python's `secrets.token_urlsafe(48)`; never write its output into GitHub. The Client Secret may be blank for a public PKCE client. The session secret is required for browser flow in all environments.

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

The corrected issuer and unauthenticated authorization/logout redirect parameters are verified as described above. App type, token-exchange client authentication, and local API origin still need confirmation. After checking the console, provide only the remaining safe metadata:
- application type and authentication method;
- confirmation that the registered redirect and post-logout URIs exactly match the values above;
- synthetic test-account availability without account names or emails;
- observed MFA configuration and plan limits;
- date of the check and any non-confidential official evidence link.

Do not put Client Secret, user passwords, recovery codes, ID/access/refresh tokens, private keys, personal data, or confidential contract material in GitHub. A protected deployment secret store and Preview/OIDC plan would require a separate owner-approved task; this branch does not configure one.

## 6. Current blockers

- Issuer Discovery and unauthenticated authorization/logout redirect initiation are verified. App type, token exchange, actual browser callback/session, and local API remain unverified.
- No local synthetic ZITADEL end-to-end run has been performed.
- Free-plan residency does not include Kazakhstan on the published page; CP-002 remains open.
- CP-003 infrastructure, protected secret-store, edge logging, backup and recovery decisions remain open.
- Full G0 is **NOT PASSED**; M2 Runtime is **BLOCKED**.
