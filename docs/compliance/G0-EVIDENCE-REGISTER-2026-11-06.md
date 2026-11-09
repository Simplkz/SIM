# G0 evidence register and factual service map

> **Brand context:** this register is a 2026-11-06 snapshot, when the product/repository used the name SIMA. The owner renamed the product and repository to SIM on 2026-11-07; the snapshot's historical findings are unchanged.

**Snapshot date:** 2026-11-06  
**Scope:** SIMA repository and supplied G0 evidence packet; source inspection only. This is not a legal, tax, security or infrastructure audit. A configuration in GitHub is not proof that a service is running or that a vendor contract exists.

## Evidence status

| Gate | Source-verified status | Missing evidence | Result |
|---|---|---|---|
| CP-001 finance | Canonical synthetic arithmetic set v1.0.0 is recorded in the CP-001 case document; API unit tests use Decimal. Three product metrics and the high-level source-of-truth direction were owner-confirmed earlier. | Signed qualified review of KZ-01/EA-01/IM-01, applicable-date/rule conclusions, rounding convention, metric baseline/targets and detailed field-level source/version rules. | Arithmetic regression only; expert review NOT VERIFIED |
| CP-002 legal/data | Repository documents a proposed data map; the G0 packet identifies only GitHub development and synthetic fixtures as evidenced. | Named/qualified RK counsel; actual purposes/fields/data subjects; legal basis; processors/subprocessors, physical regions, contracts/DPA, retention/deletion, incident and subject-request process. | NOT VERIFIED |
| CP-003 infrastructure | Source configuration includes a local API and PostgreSQL Compose stack bound to 127.0.0.1; GitHub Actions workflow files specify hosted runner labels. | Actual hosting/database/Auth/storage/email/observability/backup vendor; dated offers, regions, DPA/SLA, total cost, support and operational ownership. CI runner labels do not establish customer-data hosting regions. | Provider NOT SELECTED |
| DR | A runbook and candidate RPO 15 min / RTO 4 h exist as proposals only. | Approved achievable targets, active backup, backup identifier/logs, isolated restore execution, integrity checks, measured times, defects and signed witness protocol. | NOT TESTED |
| G0 | Owner-approved LIMITED GO covers only synthetic feature-branch work. | Completed CP-001/002/003 evidence, accountable-owner identity/authority record, professional sign-offs and new dated owner decision. | FULL G0 NOT PASSED |

## Source-based service map

| Component | Verified in repository | Runtime / contract facts not established |
|---|---|---|
| Source and CI | Private GitHub repository; PR-based feature work; API workflow is labelled ubuntu-24.04, web workflow ubuntu-latest; tests use synthetic data and an ephemeral CI database. | Physical processing region for Actions, account-level retention, artifact/log retention settings, DPA review and support terms. Do not infer a data region from the runner label. |
| Web | Next.js/TypeScript source; API proxy accepts optional server-only SIMA_API_ORIGIN. | No deployed SIMA site or hosted Preview is evidenced in this snapshot; no deployment provider, domain, region, TLS config or contract selected. |
| API and database | FastAPI source; local compose.yaml specifies PostgreSQL 16.15 and API/DB ports bound to loopback, with a named local volume. This is source configuration, not proof a local service was running during this review. | No managed/hosted database, physical region, PITR plan, DPA, SLA or operating account confirmed. |
| Identity | Provider-neutral OIDC verification/session code and empty configuration slots exist. | No identity vendor/tenant, authorization-code browser flow, MFA/recovery configuration, region or DPA confirmed. |
| File processing/storage | Approved CP-012 baseline describes a future restricted CSV/XLSX parser. No production parser/storage integration is evidenced. | No object-storage provider, quarantine, malware scanning, retention, deletion or download contract. Real files remain prohibited. |
| Email/support | No configured operational service is evidenced in the reviewed source snapshot. | Vendor, region, contracts, retention and support workflow. |
| Application observability | API request IDs and defensive headers exist; GitHub Actions supplies CI logs. | Hosted log/metrics/error-monitoring vendor, region, access, retention and alert ownership. GitHub account log-retention settings were not inspected. |
| Backup/restore | Documentation contains a candidate runbook. | No verified backup service/job, backup evidence, restore test or measured RPO/RTO. |
| External AI | Excluded from R1 and not part of the reviewed client data path. | No external AI processor is approved. Keep disabled. |

## Decision and ownership record

- No infrastructure proposals were included in the evidence package or repository snapshot; therefore no provider is selected here. Obtain comparable, dated proposals before recording an ADR.
- RPO 15 minutes and RTO 4 hours remain candidates. Do not present them as service commitments until a selected provider supports them and an isolated restore test measures them.
- The project owner accepted coordination/accountability in the conversation and is recorded as owner in project notes. The evidence pack does not contain the owner's legal name/authority or signature; no qualified legal or tax reviewer is identified, and no backup technical/on-call contact is named.
- The three product metrics are confirmed, but their baselines and success thresholds are not established in the evidence set.
- The owner G0 decision form remains a draft. Preserve the existing LIMITED GO record; do not edit it to say FULL PASS.

## Actions required to revise G0

1. Obtain the professional evidence listed for CP-001 and CP-002.
2. Obtain vendor proposals and complete CP-003 provider, region, cost and support comparison.
3. Approve achievable RPO/RTO with the selected service, configure backup, then run and document an isolated synthetic restore rehearsal.
4. Record the owner's identity/authority, named reviewers and operational backup contact; finalize metric baselines and thresholds.
5. Create a new dated G0 owner decision only after the register contains the required evidence and all blocking findings have an explicit disposition.

## CI evidence

On code/docs commit 3d9b384eb54ee8e6194531d82121a1705a2e15ae, API run [42232704907](https://github.com/Simplkz/SIM/actions/runs/42232704907) passed lock/export checks, loopback-only Compose, PostgreSQL migration cycle and 79/79 unit/API/SQL tests. Web run [42232704962](https://github.com/Simplkz/SIM/actions/runs/42232704962) passed TypeScript, Playwright 4/4 and Next.js production build. These synthetic CI results do not replace expert sign-offs, service contracts or a DR restore test.
