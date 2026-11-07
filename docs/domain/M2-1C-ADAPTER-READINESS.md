# M2 — readiness checklist for a 1C:УТ Kazakhstan adapter

**Status:** preparation only; M2 adapter is NOT STARTED.  
**Branch:** `codex/sima-3.0-m2-1c-readiness-20261107`, stacked on the unmerged M1-2 draft PR.  
**Baseline:** SIMA 3.0 Master TZ v1.0 and owner-approved synthetic M1 read contract.  
**Data boundary:** no live 1C, real/customer exports, credentials, uploads, hosted processing, persistence or synchronisation. Full G0 remains **NOT PASSED**.

This is an evidence/intake worksheet. Blank cells mean **unknown**, never a default. Fill only from version-specific vendor documentation or a named technical owner. Do not commit secrets or actual business records to GitHub.

## 1. Gate summary

| Gate | Current status | Evidence needed before M2 implementation |
|---|---|---|
| M1 logical contract | Synthetic baseline approved; pure normalizers and contract tests exist | Review M1-2 contract/test result; no runtime authorization implied |
| Exact 1C:УТ source | **Unknown** | Configuration name, release/build, localization and deployed extensions/customizations |
| Technical owner and test instance | **Not recorded** | Named accountable 1C technical contact and isolated synthetic/test instance |
| Source interface and objects | **Unknown** | Version-specific, supported read interface and object/register documentation |
| CP-002 legal/data review | **Open** | Dated Kazakhstan legal/privacy review, purpose, data classes, region, processors, retention and deletion |
| CP-003 infrastructure/DR | **Open** | Provider/region decision, security controls, backup/restore evidence and approved/achieved RPO/RTO |
| G0 | **NOT PASSED** | Owner decision backed by the full evidence register; no real data or pilot before closure |

A green software test cannot close legal, infrastructure, data-owner, or G0 gates.

## 2. Source-system facts to collect

| Fact | Owner / evidence | Value |
|---|---|---|
| 1C:УТ Kazakhstan configuration name and exact release/build | Vendor/technical owner; dated evidence | **Unknown** |
| Platform/runtime version and deployment model | Technical owner; version-specific source | **Unknown** |
| Country localization and enabled accounting/warehouse modules | Technical owner | **Unknown** |
| Extensions, customizations and modified objects | Technical owner/configuration comparison | **Unknown** |
| Test environment owner, refresh/isolation policy and synthetic fixture reset | Technical owner | **Unknown** |
| Supported read interface(s), version and lifecycle/support status | Official documentation for the exact release | **Unknown** |
| Least-privilege read-only principal and granted object scope | Security/technical owner | **Unknown** |
| Network path, hosting region and any processors/subprocessors | CP-002/003 evidence | **Unknown** |
| Source clock, timezone and clock-skew behavior | Technical owner | **Unknown** |

Do not assume OData, HTTP services, direct SQL, exchange plans, scheduled exports, or a particular 1C release. Select a mechanism only after verifying support for the exact deployment and threat model.

## 3. Per-domain source mapping worksheet

Complete one row for each actual source object and each legal-entity variant. Keep source IDs scoped by trusted tenant + source instance + object type. No source code, SKU, name, or warehouse code is identity.

| Contract type | Exact 1C object/register and version reference | Source identity fields | Legal entity / warehouse / product links | Status mapping | Unit mapping | Revision / deletion semantics | Evidence owner |
|---|---|---|---|---|---|---|---|
| Nomenclature (`product`) | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unassigned** |
| Warehouse (`warehouse`) | **Unknown** | **Unknown** | **Unknown** | **Unknown** | n/a | **Unknown** | **Unassigned** |
| Balances (`inventory_balance`) | **Unknown** | **Unknown** | **Unknown** | n/a | **Unknown** | **Unknown** | **Unassigned** |
| Sales (`sale_line`) | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unassigned** |
| Returns (`return_line`) | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unassigned** |

For each mapping, attach a version-specific documentation citation or a synthetic test case. If the source cannot provide an explicit relationship or an unambiguous status mapping, mark it unresolved and do not project that row as canonical.

### Required balance semantics

Document the exact register and its grain: balance dimensions, legal entity, warehouse, product, unit, register/balance kind, and source as-of timestamp. Specify how the source asserts complete scope. Missing rows, omitted measures, partial extracts, and unknown scope must not be converted to zero or interpreted as deletion. Preserve physical, reserved and unavailable measures separately; do not introduce available-stock arithmetic.

### Required event semantics

For sales and returns, document source document and line IDs, business date, explicit posting/status lifecycle, correction/cancellation behavior, quantity and unit. A sale is eligible only under the explicitly approved posted-state mapping. Returns remain separate events; never infer returns from negative sales. When a return references an original sale, resolve it within the same trusted source instance, tenant and legal entity.

## 4. Tenant and legal-entity mapping evidence

Before any adapter code, prepare synthetic mappings with explicit owners and prove each mapping is scoped to one source instance:

| Mapping | Required evidence | Current status |
|---|---|---|
| 1C source instance → SIMA tenant | Approved source registration and owner | **Unknown** |
| Source legal entity → SIMA legal entity | Explicit mapping and authorization owner | **Unknown** |
| Source product → SIMA product | Explicit source identity and authorized entity scope; no SKU/name matching | **Unknown** |
| Source warehouse → SIMA warehouse | Explicit source identity, legal-entity scope and timezone evidence | **Unknown** |
| Return source reference → original sale | Same-source, same-tenant and same-legal-entity proof | **Unknown** |

Negative acceptance cases must include unknown source instance; tenant A referencing tenant B product/warehouse/sale; same-tenant but unauthorized legal entity; product/warehouse belonging to different entities; ambiguous duplicate mapping; and a foreign original-sale reference. All rejected errors remain content-free.

## 5. Versions, replay, consistency and freshness

Record evidence for each source object separately; do not infer common semantics across 1C registers or document types.

| Question | Required resolution | Current status |
|---|---|---|
| Is there a stable source revision/sequence? Is its order officially defined? | Exact source field and documented ordering, or explicit unresolved stop | **Unknown** |
| How is incremental extraction resumed? | Documented cursor/window and inclusive/exclusive boundary | **Unknown** |
| What defines a repeated delivery? | Stable source identity/revision and content-conflict behavior | **Unknown** |
| Are tombstones/archives explicit? | Exact status/event and effective time | **Unknown** |
| Can paging or extraction observe a mixed-time snapshot? | Transaction/consistency guarantee and reconciliation plan | **Unknown** |
| What is the per-domain freshness threshold? | Approved threshold, clock source and skew tolerance | **Unknown** |
| How are gaps, duplicates, corrections and out-of-order records reconciled? | Synthetic scenarios and operator-visible quality states | **Unknown** |

Until evidence and a decision are recorded, keep revision ordering unresolved, freshness unknown, and current-version selection disabled. Do not use lexicographic version ordering or last-write-wins.

## 6. Evidence package (no secrets or real records)

For a future M2 proposal, collect only safe references and synthetic artifacts:

1. Versioned official 1C documentation links and access dates for the exact release/interface.
2. A sanitized object/register schema description reviewed for personal, commercial and confidential fields; no production payload.
3. Synthetic export vectors for all five contract types, including each status, unit, legal-entity mapping, missing field, correction and rejection case.
4. A traceable mapping register with owner, reviewer, source version, decision date and unresolved items.
5. A least-privilege access review and test-instance isolation/cleanup procedure; credentials stay in an approved secret manager, never in repository or chat.
6. CP-002 and CP-003 evidence register references; do not copy legal conclusions into code as assumptions.

## 7. M2 entry criteria and acceptance plan

M2 implementation remains blocked until all of these are evidenced and approved:

- Exact 1C:УТ Kazakhstan release/build, extensions, supported interface and technical owner.
- Isolated synthetic test instance with a documented read-only principal.
- Version-specific mappings for all five contract types, including explicit entity/warehouse/product/sale links.
- Documented revision, cursor, tombstone, snapshot completeness and freshness semantics—or an explicit product decision to defer a domain.
- CP-002 legal/privacy review and CP-003 hosting/security/DR decisions sufficient for the proposed processing path.
- Approved negative tests and test-data reset/cleanup ownership.

Once admitted, the M2 proposal should begin with an adapter behind a source-neutral protocol and synthetic fixture. Acceptance must cover read-only grants, tenant/entity isolation, replay and conflict detection, partial extraction, stale/unknown age, corrections and safe shutdown. It must not write back to 1C, calculate finance/taxes, derive available stock, infer demand, or trigger orders. Operational persistence and raw-payload retention require separate CP-002/003 approval.

## 8. Rollback and stop procedure

This worksheet has no runtime or database effect. If an eventual adapter fails validation, disable its feature/configuration gate, stop scheduled reads, retain only the minimum approved diagnostic metadata, and reconcile synthetic test state. Do not delete or mutate source-system data. Any persistence schema, retention, or replay rollback requires a separate reviewed migration and recovery plan before implementation.

## 9. Decision record

| Decision | Status | Decision owner | Evidence/date |
|---|---|---|---|
| Exact 1C:УТ KZ release and configuration | Open | Project owner + 1C technical owner not yet recorded | — |
| Interface and permitted source objects | Open | Project owner + 1C technical owner not yet recorded | — |
| CP-002 legal/data processing | Open | Project owner; qualified reviewer not yet recorded | — |
| CP-003 hosting, security and recovery | Open | Project owner; infrastructure proposal absent | — |
| Permission to begin M2 implementation | **Not granted by this worksheet** | Project owner after entry criteria | — |

**Current status:** M2 readiness preparation only. No adapter or 1C connection exists. No customer data is permitted. Full G0 remains **NOT PASSED**.
