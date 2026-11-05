# Owner checklist for CP-001–003, G0 and CP-005

**Purpose:** help the product owner prepare decisions and evidence required by the SIMA technical brief. This is a working checklist, not legal, tax, accounting or security advice.
**Current owner decisions:** primary segment/R1 (CP-001) and modular-monolith direction (CP-003) confirmed on 2026-11-05.
**Current gate:** CP-002 reviewers are not appointed; G0 remains BLOCKED. No domain schema or API is authorized.
**Data boundary:** use synthetic examples in GitHub. Do not upload customer invoices, personal data, bank details, credentials or secrets.

## Who can be accountable

The owner may take accountability for product scope, data inventory, vendor choices, risk acceptance, and technical coordination. Record the owner by name and date.

The blueprint's CP-002/G0 gate also asks for a Kazakhstan-law review and a finance/tax review of the control cases. If the owner personally has the relevant qualifications, record the scope and basis of that review. Otherwise, self-assigning accountability does not count as an independent specialist review; keep the item open and arrange a qualified review. Do not state that the project complies with Kazakhstan law without that review.

## CP-001 — product scope and measurable value

### Questions to answer

- Is the approved first segment still non-food importers, wholesalers and distributors operating in Kazakhstan? Which customer sizes and business models are included?
- Confirm the exclusions for R1: regulated product categories, ERP/accounting replacement, payment handling, demand forecast, autonomous supplier orders and external AI document processing.
- Which user workflow must SIMA complete first, end to end? Name the actor, input, decision, output and human approval point.
- What is the authoritative source for each field: invoice, supplier offer, user-confirmed value, or a separately approved reference source? How is a correction/version recorded?
- Choose 2–3 pilot measures. For each, record the baseline method, measurement period, sample size, owner and a success threshold. Do not invent a threshold before measuring the baseline.
- For each synthetic control case (domestic KZT purchase, EAEU supply, third-country import), who confirms input assumptions and expected outputs? Keep tax/accounting treatment outside this decision until reviewed.
- Which anonymized sample documents can be supplied later, and who will remove names, bank details, BIN/IIN and other identifying data?

### Materials to collect

- R1 scope with explicit in-scope/out-of-scope features.
- A short workflow map for the first three user journeys.
- Field/source-of-truth table and versioning expectations.
- Baseline and pilot measurement plan.
- Three synthetic acceptance fixtures with independently reviewed expected results.
- If real examples are later needed: sanitized copies kept outside GitHub until the data gate permits them.

## CP-002 — data, privacy and operational obligations

Complete one row per data class. Use “unknown” rather than guessing.

| Data class | Purpose/necessity | Personal or confidential? | System and physical region | Processor/subprocessor | Retention and deletion (including backups) | Roles/access/export | Notice/legal basis to verify | Reviewer/evidence |
|---|---|---|---|---|---|---|---|---|
| Account and membership | | | | | | | | |
| Legal entity and counterparty | | | | | | | | |
| Invoices, line items and attachments | | | | | | | | |
| Catalog, offers and purchase projects | | | | | | | | |
| Inventory snapshots and approvals | | | | | | | | |
| Audit, application logs and support records | | | | | | | | |
| Backups and recovery copies | | | | | | | | |
| AI request/response (disabled by default) | | | | | | | | |

### Questions to answer

- Who is the accountable data owner, and who can approve collection, access, export, deletion and incident response?
- Which fields are actually necessary? Can BIN/IIN, contacts, bank data, invoice attachments or user identifiers be omitted or masked?
- Where are primary DB, Auth, object storage, backups, logs, email, support and monitoring physically processed? For each, collect provider documentation and contract evidence.
- Which vendors and subprocessors receive data? What are their regions, retention, deletion, support-access and breach-notification terms?
- What retention period applies to each class, and how do deletion, immutable audit, legal hold and backup expiry interact? Leave unresolved periods blank; do not invent them.
- Which existing roles may view, create, edit, approve, export and delete each class? Do not create new roles in this gate.
- What data-subject request, correction, export, deletion and incident process is needed?
- Is external AI prohibited for R1? Default in this package: yes, until a separate approved data-processing decision.
- Who reviews current Kazakhstan requirements and records the conclusion, sources, date and limitations?

### Materials to collect

- Completed data map and processing/vendor register.
- Current provider region/contract/security documents for every service in scope.
- Draft retention/deletion matrix including backups and audit.
- Access matrix based on the existing role proposal.
- Incident contact and escalation procedure.
- Written review notes from the data owner and a qualified Kazakhstan-law reviewer.

## CP-003 — architecture, infrastructure and ownership

### Questions to answer

- Confirm the target direction: Next.js/TypeScript web, FastAPI/Python API, PostgreSQL/SQLAlchemy/Alembic, and a worker only when long-running jobs require it. The direction is accepted; this does not choose a vendor or approve deployment.
- Who owns the technical ADR, runtime updates, dependency/license review, security fixes and rollback?
- For each required service (web, API, DB, Auth/OIDC, files, email, queue/cache if justified, logs/monitoring, backups), what provider and physical region are proposed?
- What actual quote supports the expected monthly and annual cost, including storage, backups, bandwidth, logs, support and taxes? What usage assumptions does it use?
- What service guarantees, support hours, availability, failure domains and data-processing terms are documented?
- What RPO/RTO are required, and what backup restore drill will demonstrate them? Define owner, frequency and pass criteria.
- How will dev, test, staging and production be isolated? Which credentials and datasets are allowed in each?
- What monitoring, alert routing, access review, dependency updates, vulnerability handling and disaster recovery are operationally owned?
- Is a queue/cache/object store needed for R1, or should it be deferred until an evidenced workload requires it?

### Materials to collect

- Accepted technical ADR with alternatives and consequences.
- At least one provider quote and official region/SLA/backup documentation; compare another option if practical.
- Cost model with explicit workload assumptions.
- Environment and secret-management diagram (never paste secret values into GitHub).
- Backup/restore runbook with measured RPO/RTO and test evidence.
- Named technical owner and maintenance/incident responsibilities.
- Dependency version and license update policy.

## G0 — sign-off record

G0 may be recorded only after the evidence above is reviewed and unresolved items have an owner, due date and explicit feature block. Record:
- decision date and decision-maker;
- CP-001 scope, source-of-truth choices, metric plan and reviewed test fixtures;
- CP-002 data map, vendor regions, retention, access and written reviewer conclusions;
- CP-003 approved ADR, cost/evidence, technical owner and recovery plan;
- unresolved risks, accepted limitations and features that remain disabled;
- explicit decision whether to proceed to CP-005 contract approval.

If a legal/accounting review has not happened, mark it pending. Do not relabel an owner risk acceptance as expert sign-off.

## CP-005 — catalog and tenant/legal-entity decisions (after G0)

These are not approved by the current owner confirmations. Decide each separately before schema/API work:
1. Tenant is the security boundary; legal entities are children of a tenant. Confirm which records are tenant-wide and which must be scoped to a legal entity.
2. Product internal code: optional or required; uniqueness scope; behavior when code changes.
3. Supplier profile: tenant-wide or legal-entity-specific; which fields are required for Kazakhstan and foreign counterparties.
4. Supplier offers: scope by legal entity; uniqueness and history of external SKU; currency/unit/pack/MOQ semantics.
5. Warehouse: shared across legal entities or entity-specific; inventory snapshots remain separated by legal entity unless explicitly approved otherwise.
6. Product identifiers: whether GTIN/barcode is in R1 and how duplicates are handled. Invoice SKU is not a global product ID.
7. Imports: unknown records require explicit user mapping/creation; define correction and audit behavior.
8. Roles: map existing roles to read/write/approve/export permissions; no new roles without a separate decision.
9. History/deletion: define immutable snapshots, archival, audit retention and correction behavior.
10. Isolation: approve server-derived tenant context, membership authorization, RLS and composite tenant foreign keys as defense in depth; define cross-tenant negative test cases.

### CP-005 evidence

- Approved entity/relationship diagram and field dictionary.
- Example workflows across two tenants and two legal entities.
- Existing role matrix and authorization examples.
- Synthetic import fixtures, including duplicate and unknown identifiers.
- Threat model and cross-tenant denial tests.
- Written owner decision for every uniqueness, scope, retention and role rule.

**Implementation gate:** no domain schema or API until CP-001–003/G0 are complete and each CP-005 decision above is explicitly approved.