# Owner decision: KZ-only baseline for a SIMA test OIDC provider

**Decision date:** 2026-11-06  
**Decision owner:** SIMA project owner  
**Status:** Confirmed as a temporary engineering restriction; not a legal opinion, provider selection, or approval for a hosted deployment.

## Confirmed baseline

For any future hosted OIDC test that stores SIMA personal data, use a provider and deployment region confirmed to be in Kazakhstan. Until a qualified Kazakhstan legal reviewer confirms the applicable requirements and the provider's processing terms, do not permit cross-border processing.

Hosted testing is limited to synthetic test identities. Do not use customer data, real supplier or shipment records, actual identity documents, real personal contact fields, or production credentials. The provider must not receive production or pilot data.

If the provider cannot demonstrate the applicable Kazakhstan region and disclose relevant subprocessors and locations for identity storage, logs, backups, email, telemetry, and support, do not configure hosted OIDC. Continue only with local synthetic OIDC tests until the legal and infrastructure checks are complete.

## Conditions before a hosted test

Before creating a provider tenant or client, record evidence for:

1. The physical/contractual region of the identity service and related storage, backups, logs, support, email, and telemetry.
2. The provider's data-processing terms, DPA (where applicable), subprocessor list, deletion process, breach notification terms, and any cross-border access or transfer.
3. The exact synthetic data fields collected and the purpose for each field. Avoid real email, phone, name, and profile attributes; use only a synthetic subject and required protocol claims where the provider permits.
4. Retention and deletion for test accounts, sessions, security logs, and backups.
5. HTTPS redirect/callback URLs restricted to the test application origin, with no wildcard redirects.
6. Secret handling in protected environment settings; no client secret or signing material in GitHub source or chat.
7. An isolated non-production database and application, with synthetic membership fixtures and no connection to production.

The provider's collection of IP addresses, device/session metadata, authentication events, and support telemetry must be included in the data map even when the test user identity is synthetic.

## What this decision does not authorize

- It does not choose Cognito, Keycloak, Auth0, or another provider.
- It does not authorize a hosted test before provider region, contract, and subprocessors are verified.
- It does not authorize real personal, supplier, financial, shipment, or customer data.
- It does not close CP-002 or G0, establish legal compliance, or authorize pilot/production.
- It does not change API behavior, database schema, RLS, or authentication configuration.

The official Kazakhstan personal-data statute must be reviewed by qualified counsel for current text, transition provisions, applicability to each data category, localization, and transfer rules: [Law of the Republic of Kazakhstan No. 94-V](https://adilet.zan.kz/rus/docs/Z1300000094). This engineering baseline is intentionally stricter while that review is pending.

## Review and next gate

An independent PR reviewer has **not** been appointed; the owner chose to defer reviewer assignment. Before hosted OIDC is configured, a qualified Kazakhstan legal reviewer must review the provider and processing conditions, and the infrastructure owner must verify the actual regions and subprocessors.