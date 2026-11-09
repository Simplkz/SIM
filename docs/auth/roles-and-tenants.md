# Identity, roles and tenant boundaries

## Responsibilities

| Concern | Owner |
|---|---|
| Passwords, primary identity, login, MFA methods and ZITADEL browser session | ZITADEL |
| External identity key | Exact `issuer + sub` pair, as already used by SIM identity mapping |
| SIM user row, tenant memberships and legal-entity scopes | SIM database and existing restricted procedures |
| SIM business roles and operation permissions | SIM backend/database; never ZITADEL role claims |
| Tenant context and RLS | SIM API transaction and PostgreSQL RLS |
| UI navigation | Presentation only; it grants no access |

## Browser and API behavior

The browser receives only a random opaque SIM session cookie with HttpOnly, SameSite=Lax, bounded expiry and Secure outside local development/test. No access token or ID token is placed in localStorage. The API resolves the cookie hash to the existing session and memberships. Tenant identifiers from headers/query/payload are untrusted selectors; the backend verifies membership inside the existing tenant transaction. The browser clears stale tenant data on context changes using the existing CP-009 logic.

A valid ZITADEL identity without a SIM membership gets no tenant-scoped data. The UI does not create a tenant automatically, grant membership, translate an external group into a SIM role, or select a legal entity on the user's behalf. Linking or provisioning workflows remain separate decisions.

Existing CP-007 read-only behavior remains in force: allowed members can read only rows in their tenant and confirmed legal-entity scope; unauthorized and cross-tenant requests fail closed. All catalog/provider write operations remain denied. No role, RLS policy, permission, schema, or membership API was added here.

## Membership changes, revocation and expiry

The existing database membership-removal procedure can revoke SIM sessions. Logout revokes the current opaque session before clearing the cookie. The default SIM session TTL is eight hours, bounded to 15 minutes through 24 hours and capped by the verified ID token expiry. ZITADEL revocation or password changes do not currently notify SIM through back-channel logout; the outstanding session is bounded by SIM TTL unless a SIM administrator revokes it through an already-supported database operation.

No new admin role, owner role or tenant role is introduced. Administrative MFA and step-up requirements remain a future identity-policy configuration and must be reviewed against the actual provider plan and SIM role model.
