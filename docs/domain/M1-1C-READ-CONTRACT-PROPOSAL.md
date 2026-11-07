
# M1 Contract Foundation — synthetic 1C read-contract proposal

> **Brand note (2026-11-07):** the current product name is SIM. Remaining `SIMA` wording in this contract identifies the prior source baseline, not a separate runtime or tenant.

**Status:** owner approved the recommended synthetic baseline on 2026-11-07; reference tests only, not a production implementation.  
**Date:** 2026-11-07.  
**Base:** M0 audit in PR #15 (authored under the former SIMA name), head b72c45062748c3c695271205040a8ab087cb3857.  
**Scope:** canonical read contract for product master, warehouses, stock facts, posted sales and returns. Examples below are synthetic.  
**Guardrails:** no live 1C, real data, file transfer, hosted storage, provider, AI, API, schema migration, permission or role change. Existing 0001–0007 migrations and formulas remain untouched. Full G0 is NOT PASSED.

This contract deliberately does not guess 1C release, object names, register names, cursor semantics or status values. The future adapter must map an explicitly approved 1C:УТ Kazakhstan version into this logical contract. Exact field mapping requires a named 1C technical owner and a synthetic test database.

## 1. Proposed ownership and scope

| Data | Authoritative owner proposed | SIM responsibility | Required scope |
|---|---|---|---|
| Product master facts (name, source code, source unit, source category/status) | Configured 1C source instance | Stable opaque SIM product UUID, explicit source mapping, quality and freshness metadata | Product identity is tenant-scoped per source instance. Legal-entity visibility is an explicit scope mapping; it is never inferred from SKU or name |
| Warehouse master facts | Configured 1C source instance | Stable opaque SIM warehouse UUID and explicit mapping | Tenant-scoped per source instance, with an explicit set of legal-entity scopes. Whether a warehouse can serve more than one legal entity requires owner confirmation |
| Stock facts | 1C source register/snapshot chosen by the adapter | Preserve source measures and as-of time; expose quality/freshness | Legal entity + warehouse + product + source as-of. Missing mapping blocks the row |
| Posted sales lines | 1C posted sales source | Preserve source document/line identity, status and measures | Legal entity mandatory; warehouse and product must resolve within the same tenant and authorized entity scope |
| Returns | 1C return source | Preserve as a separate event and original-sale reference when supplied | Legal entity mandatory; original-sale reference is validated in the same tenant/entity when present |

**Tenant context is server-owned.** The authenticated server session selects a tenant and a registered source instance belonging to it. The incoming source payload cannot set or switch tenant_id. A source legal-entity reference must resolve through an explicit tenant-owned mapping to SIM legal_entity_id. Unknown or cross-tenant mappings are rejected/quarantined without revealing whether the target exists.

SIM owns its internal IDs, source-identity mappings, sync-run metadata, quality/freshness states and later derived signals. In this R1 read-only contract, SIM does not write business records back to 1C. External identifiers stay server-side and are excluded from ordinary client responses and routine logs, consistent with the current CP-011 read matrix.

**No fuzzy merges:** SKU, supplier SKU, product name, warehouse code, BIN or matching text is not a canonical identity. Two source references are not merged unless an owner-approved mapping explicitly joins them. Identical source IDs from separate tenants or source instances remain separate.

## 1a. Cross-check against the M0 legacy register

The table below cross-checks each proposed contract against [M0 audit §10](../decisions/SIMA-3.0-M0-AUDIT-2026-11-06.md#10-расширенный-реестр-costpilot--sima-30-github-only-2026-11-07). These are source-system comparisons, not proof that CostPilot values originated in 1C.

| Contract | M0 legacy evidence | What cannot be ported directly |
|---|---|---|
| Products / nomenclature | CostPilot has an organization-scoped shared catalog and shipment-to-catalog links (migrations 202611080001 and 202611110001); SIM CP schema has catalog products/revisions in Alembic 0005. CostPilot also imports invoice rows and links them manually. | Organization IDs, manually matched invoice SKU, supplier SKU, name, and legacy product UUID are not 1C identity. Do not merge on code/name or copy records; source-instance identity and explicit legal-entity mapping are required. |
| Warehouses | CostPilot stores organization warehouses and uses them to scope imported and published stock snapshots; SIM M0 has no 1C warehouse adapter. | A legacy warehouse ID/code, its inferred timezone, or its prior organization link cannot establish 1C identity or legal-entity access. Require explicit source and legal-entity mappings. |
| Inventory balances | CostPilot migrations 202611070001 and 202611090001 support manual snapshot import, review, versioned publication and compensation. It is an operator-provided snapshot workflow, not a 1C register feed. | Do not port publication semantics as an ERP completeness guarantee, infer zero/delete from an omitted row, or adopt an available-stock calculation. Preserve source physical/reserved/unavailable measures separately and require an explicit completeness scope. |
| Sales | M0 confirms CostPilot shipment lines describe purchased/inbound shipment calculations; SIMA has no canonical 1C sales ledger or sales API. | A CostPilot shipment, invoice row, procurement draft, or replenishment need is not a customer sale. Do not use these records as demand, revenue, or sales history. |
| Returns | M0 has no canonical ERP return-event source in SIMA; prior CostPilot flows do not establish a 1C return contract. | Do not infer a return from a negative shipment/sale quantity, net it against sales, or synthesize an original-sale relation. Preserve an explicit source return event and validate any source link within tenant/legal-entity scope. |

M0 identifies the legacy catalog/inventory/replenishment behaviors as “adapt later”, not “copy”. Costing formulas, tax/FX values, approvals, roles, RLS and legacy migrations are outside this contract. CostPilot’s current CI also has known E2E failures, so the legacy branch is not a passing behavioral replacement. No legacy data, IDs, formulas or migrations are imported by this proposal.

## 2. Common record envelope

The normalized internal envelope proposed for all five object types:

| Field | Rule |
|---|---|
| contract_version | Required literal version, initially sima.erp-read.v1 |
| tenant_id | Required internal scope, injected from the authenticated source-instance configuration; never trusted from payload |
| source_instance_id | Required SIM-owned opaque ID, registered to exactly one tenant |
| object_type | product, warehouse, inventory_balance, sale_line or return_line |
| source_record_id | Required opaque upstream reference; internal only, never a display key |
| source_parent_record_id | Optional source document/register parent reference, same tenant and source instance |
| sima_record_id | Stable SIM UUID after an explicit mapping exists; not created by a parser from a code/name |
| legal_entity_id | SIM UUID after explicit mapping; required for transactions and balances; master records may be shared only through explicit scope mapping |
| source_revision | Source revision/version if the selected 1C interface provides one |
| source_updated_at | Source timestamp with offset, nullable only with a quality flag |
| source_as_of | Business effective/as-of instant for snapshots or business date for documents |
| extracted_at / received_at | Separate UTC timestamps assigned by the adapter/SIMA; never substituted for source time |
| ingest_sequence | Monotonic sequence assigned within a source instance for replay ordering |
| idempotency_key | Server-generated from tenant_id + source_instance_id + object_type + source_record_id + source_revision. It is not supplied by a user |
| payload_hash | Hash of canonicalized normalized fields, used to detect conflicting replay; do not log raw payload |
| record_status | Explicit source-mapped status; unknown values remain unknown and are not treated as posted/active |
| quality_flags | Zero or more stable, content-free codes from the list below |
| sync_run_id / scope_complete | Links the synthetic/real future extraction run; completeness is explicitly asserted, never inferred from missing rows |

The envelope is an internal contract, not an HTTP request format. Existing API session and membership checks remain the security boundary. No new client-provided tenant selector or write permission is introduced.

## 3. Object-specific contract

| Object | Required normalized facts | Identity and version rule | Reject/quarantine conditions |
|---|---|---|---|
| Product | SIM product UUID if mapped; source name; source code as an attribute; source unit code; source category/status when supplied | Source identity is (tenant, source_instance, object_type, source_record_id). Revisions append; current projection never drops source history | Duplicate identity mapped to two SIM products, missing required name/reference, unresolved legal-entity visibility, unknown unit when quantity normalization is requested |
| Warehouse | SIMA warehouse UUID if mapped; source code/name; optional source timezone; explicit legal-entity scope mapping | Same source identity tuple as product; codes are not unique without source scope | Unknown entity scope, ambiguous warehouse mapping, invalid supplied timezone, or duplicate source identity |
| Inventory balance | Product/warehouse/entity refs; source as-of; raw physical, reserved and unavailable quantities separately; source unit code; register/balance kind | Prefer source row ID + revision. Snapshot fallback identity is (source instance, entity, warehouse, product, register, source_as_of). Repeated same key/hash is a no-op | Invalid decimal, missing required entity/warehouse/product mapping, unknown unit, incomplete snapshot represented as complete, conflicting duplicate at same revision |
| Sale line | Source document and line refs; explicit posted/cancelled/reversed/unknown state; business date; legal entity; product/warehouse refs; source quantity and unit | Document ID + line ID + source revision; corrections/cancellations are explicit revisions, not silent overwrites | Unposted/unknown status is not counted as a confirmed sale; invalid date/quantity; foreign-tenant reference; ambiguous unit |
| Return line | Return document/line refs; separate return status/date; legal entity; product/warehouse refs; source quantity/unit; optional original sale document/line ref | Distinct return identity; validate original-sale link in same tenant/entity when supplied | Never infer a return from a negative sale line; never net it against sales in M1. Missing original reference gets a quality flag; cross-tenant original reference is rejected |

The first contract version excludes sales money, landed cost, gross margin and tax fields. Those require an approved CP-001 finance/tax contract and an explicit source definition for discounts, taxes, returns and accounting basis. The contract carries quantities and source statuses only; it performs no FX conversion, cost calculation or net-sales arithmetic.

### Stock semantics

The contract preserves **physical_quantity**, **reserved_quantity** and **unavailable_quantity** as separate source values. Each may be null only when the source does not provide that measure and the absence is flagged; null is not converted to zero. There is no available_quantity field and no available-stock formula.

An extract may declare complete scope only if the adapter supplies an explicit scope manifest/complete marker. A missing product row never means zero stock, deletion or inactivity. A partial run cannot replace a complete prior scope. No default snapshot time or warehouse scope is guessed.

### Exact numeric and unit representation

Quantities are decimal strings at source precision, plus source unit code. No binary float conversion, hidden rounding or package conversion. A normalized unit code is set only after a controlled mapping; unknown units remain unresolved and block comparisons. A source date/time preserves its offset and is converted to UTC only as a separate normalized instant. No local timezone default is guessed.

## 4. Version, idempotency, replay and freshness

1. If 1C exposes a documented revision or update sequence, preserve it verbatim with the adapter version.
2. If it does not, a candidate synthetic fallback is source_updated_at + canonical payload hash. If both are absent, mark revision unknown and do not use last-write-wins; owner must approve an object-specific rule before implementing it.
3. Same source identity + same revision + same hash is an idempotent replay. Same identity + same revision + different hash is a conflict and is quarantined; it never overwrites silently.
4. Preserve source revisions as opaque values unless the selected 1C interface documents a stable ordering. A distinct revision is appended, but it does not become the active/current projection solely because its text sorts later. Without a documented order, active-version selection is unresolved and no last-write-wins rule is applied. Deletion/archive is accepted only as an explicit source tombstone/status.
5. Stock snapshots are versioned by source as-of and explicit scope; repeated delivery of the same snapshot is idempotent. The active/latest projection rule must be agreed separately and may not combine legal entities or source registers implicitly.
6. Record source_updated_at, source_as_of, extracted_at, received_at and the last successful sync watermark separately.
7. Freshness thresholds are **not set in this proposal**. Until per-domain thresholds and clock-skew rules are approved, freshness is unknown; the UI must not label the data fresh. Staleness never mutates source values.

Suggested content-free quality codes: unmapped_legal_entity, unmapped_product, unmapped_warehouse, unknown_unit, source_revision_missing, stale_source, unknown_status, unposted_document, missing_original_sale, incomplete_scope, invalid_decimal, invalid_timestamp, duplicate_identity, revision_conflict, source_tombstone, and source_mapping_ambiguous. Messages and logs contain codes and internal correlation IDs, not raw business payloads.

## 5. Synthetic negative contract cases

After owner approval, add synthetic-only tests for:

1. Tenant A source instance cannot create/read a row under tenant B, even if external IDs match.
2. A body-supplied or forged tenant_id is ignored/rejected; context comes from the authenticated source instance.
3. A source instance registered to A cannot claim B’s legal entity; return a content-free authorization/mapping error.
4. A sale/return/stock row referencing another tenant’s product or warehouse is rejected.
5. A member lacking the legal-entity scope cannot read the entity’s product identifiers, stock, sales or returns; existing permissions remain unchanged.
6. Duplicate delivery with the same identity/revision/hash has no second effect.
7. Same identity/revision but different content is a conflict, not last-write-wins.
8. Identical SKU/name/code across two sources does not auto-merge canonical products or warehouses.
9. Missing legal-entity/product/warehouse mapping and unknown unit produce unresolved quality state and no normalized business projection.
10. An incomplete balance snapshot does not zero or delete omitted rows; absent source measures remain null, not zero.
11. A return remains distinct from sale; a foreign original-sale reference is rejected.
12. Unknown or unposted document status is not silently counted as confirmed.
13. Out-of-order older revision cannot replace a newer one; missing source version does not invent an ordering.
14. Invalid numeric text, timestamps and timezone values fail closed without returning the original payload in errors.

The baseline was approved by the owner on 2026-11-07. Initial M1-1 synthetic vectors used a test-only reference oracle. In M1-2, `apps/api/tests/test_erp_read_contract_proposal.py` was changed to exercise the pure runtime normalizers in `apps/api/src/sima/erp_contracts.py`; this is still not evidence of a working 1C integration, authorization path, API or RLS enforcement. It does not change the current read-only matrix.

## 6. Migration and rollback plan

**This proposal does not change the database.** Migrations 0001–0007 stay immutable; no grants, roles, RLS policies or endpoints change.

M1-2 implements the proposed pure normalization/validation code with synthetic tests against the versioned JSON fixture. It adds no connector, upload, persistent sync tables or raw payload storage. Revert the code commit to roll it back; it has no database side effects. M2 remains gated on the version-specific source mappings, test instance and CP-002/003/G0 evidence in §9.

Any future persistence requires a separate decision and additive Alembic revision after the existing head, with composite tenant/entity foreign keys and tests under existing app/migrator roles. Do not rewrite old migration files. Before real records are allowed, define retention, deletion, backup/restore, conflict resolution and a tested rollback; a Git revert is not a database restore. Full G0 and CP-002/CP-003 remain NOT PASSED.

## 7. Owner decisions requested

Recommended baseline for confirmation:

1. **1C scope:** choose exact 1С:УТ KZ release/configuration and the technical owner who can document its export objects/status/revision semantics; until then this is a logical contract only.
2. **Master-data identity:** canonical product/warehouse IDs are tenant-scoped; source IDs are scoped by tenant + source instance + object type; SKU/code/name never defines identity.
3. **Entity visibility:** master data is tenant-owned with explicit legal-entity scope mappings; balances, sales and returns require one explicit legal entity. Confirm whether one warehouse/product can be shared by multiple legal entities and who authorizes that mapping.
4. **Snapshots:** only explicitly complete source scopes may be labeled complete; omitted rows in partial/unknown runs are not zero/deleted. Confirm the selected 1C balance register and its scope before implementation.
5. **Versions:** use documented source revision when available; otherwise pause and approve an object-specific fallback. Confirm whether source tombstones are available; do not guess.
6. **Freshness:** approve per-domain thresholds and clock-skew handling later; until then show unknown age, not fresh.
7. **Sales/returns:** keep line-level sales and returns separate, exclude unknown/unposted records, and do not net them in M1. Monetary fields and netting await CP-001 professional review.
8. **Units/retention:** no automatic unit conversion; unknown units are unresolved. Data retention and raw-payload policy remain blocked on CP-002 and G0.

The owner confirmed the recommended synthetic baseline on 2026-11-07. Remaining decisions are listed above and must be closed before mapping an actual 1C release, selecting production freshness behavior, or implementing persistence/integration.

## 8. Contract-test evidence

Historical M1-1 evidence on test commit `7c0407d0270ea3fe2e70a27de0b11269228628a8`: API [run 42291210220: PASS](https://github.com/Simplkz/SIM/actions/runs/42291210220), 145/145 synthetic tests (then 28 reference-vector tests); Web [run 42291704572: PASS](https://github.com/Simplkz/SIM/actions/runs/42291704572), TypeScript, Playwright 4/4 and production build. At that commit, tests used a separate test-only oracle and did not exercise runtime code. M1-2 now updates that test module to call the runtime functions; see §9. Neither stage tests a real 1C adapter or runtime API/RLS.


## 9. M1-2 — чистое ядро контракта (synthetic-only)

Feature branch `codex/sima-3.0-m1-2-erp-contract-core-20261107` основана на M1 head `f04dff6134cff1b98f4285bb0632228b621358f8`. В `apps/api/src/sima/erp_contracts.py` реализованы чистые функции нормализации пяти типов: `product`, `warehouse`, `inventory_balance`, `sale_line` и `return_line`. Используются только уже имеющиеся стандартные библиотеки Python; новой зависимости нет.

### Граница доверия и проверки

- Tenant и source instance берутся из переданного сервером `ContractContext`. Идентификаторы tenant, legal entity, SIM product/warehouse и оригинальной продажи из payload отвергаются; остальные незаданные поля также запрещены.
- Доступные source legal entity, product, warehouse и sale references сверяются только с явными mapping-ами данного контекста. Для строки остатка/продажи/возврата товар и склад должны относиться к одной явной legal entity; ссылка возврата на исходную продажу, если передана, должна быть в той же entity.
- Внутренние и внешние коды, имена и SKU остаются атрибутами; они не объединяют записи. Неизвестные единицы и статусы дают quality flags без догадки/конвертации.
- Source IDs, коды, revision tokens, source timestamps/as-of values и units сохраняются как получены; даты операции валидируются как ISO date. Offset-bearing timestamps обязательны там, где timestamp передан. Freshness остаётся `unknown`; версии остаются `revision_ordering="unresolved"`. Активная/последняя версия не выбирается и строки не сохраняются.
- Idempotency key строится только при наличии source revision из tenant + source instance + тип записи + source ID + opaque revision. Совпадение ключа не является решением о порядке ревизий; fingerprint оставляет возможность обнаружить конфликт содержимого.
- Остаток хранит только независимые physical/reserved/unavailable меры. Отсутствующие меры остаются `None` и получают quality flags; полнота scope неизвестна, если не передана явно. Поля/формулы available quantity нет.
- Строка продажи подтверждена для дальнейшего подсчёта только когда явно mapped status равен `posted` и quantity положительно. Неподтверждённый, неизвестный, нулевой или отрицательный случай не принимается за продажу. Возврат — отдельный тип события, не выводится из продажи; отсутствующая ссылка на исходную продажу помечается `missing_original_sale`, чужая ссылка отклоняется.
- Ошибки содержат только стабильный machine-readable code. Не включаются исходный payload, значение поля, имя/код товара или причина библиотеки.

### Fixture и тесты

`apps/api/tests/fixtures/erp_read_contract.v1.json` остаётся версионированным синтетическим эталоном; его mapping-ы единиц и статусов объявлены явно. `apps/api/tests/test_erp_read_contract_proposal.py` вызывает настоящие runtime-нормализаторы и проверяет принятые/отклонённые fixture-векторы, tenant/source binding, legal entity scope, чужие product/warehouse/sale references, неизвестные статусы/единицы, точные Decimal, даты и timestamp, независимые остатки, отдельные продажи/возвраты, idempotency и content-free ошибки.

Это **чистая типизация и проверка данных**, не интеграция. Здесь нет адаптера 1С, OIDC/auth middleware, tenant authorization, API/маршрута, DB session, записи, синхронизации, outbox, RLS изменений или runtime-подключения. Владелец `ContractContext` обязан получить его после реальной серверной авторизации; этот модуль не проверяет членство сам.

GitHub Actions checked PR #16 source head `86abedbc03c5f4e069d4b231fd985c1eaf1f732a`:
- API [run 42295291474: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291474): pinned dependency lock/sync/export, loopback-only Compose, ephemeral PostgreSQL migration upgrade → downgrade → upgrade, readiness and **151/151 total tests**, including **34 M1-2 contract tests**.
- Web [run 42295291385: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291385): TypeScript, Playwright **4/4**, Next.js production build.
- Earlier API run [42294973733: FAIL](https://github.com/Simplkz/SIM/actions/runs/42294973733) on the pre-fix candidate had one test assertion comparing two absent idempotency keys; the assertion was corrected to use explicit source revisions and the final API run passed. Earlier Web run [42294973567: PASS](https://github.com/Simplkz/SIM/actions/runs/42294973567) also completed.
These checks run against the PR head (Actions checks out its merge candidate); the source head SHA above is exact. No local execution was performed. Full G0 остаётся **NOT PASSED**; реальные данные, 1С, hosted services, Preview, staging и production вне допуска.

### Перед M2 — 1С адаптером

Нужны конкретный release/build и настройки 1С:УТ Казахстан; технический владелец и документация/синтетическая тестовая база; проверенные соответствия объектов и статусов, register/scope семантика остатков, идентификаторы и mappings источников; документированные revision/cursor/tombstone semantics и правило replay; согласованные freshness thresholds/clock skew; решения CP-002 по legal basis, регионам, хранению и доступу; CP-003 выбор инфраструктуры, backup/restore и RPO/RTO. До закрытия этих пунктов контракт не позволяет строить adapter и тем более читать реальные данные.


## 10. M1-3 — source-instance identity isolation (synthetic contract)

A focused runtime contract test was added in apps/api/tests/test_erp_read_contract_proposal.py. It normalizes the same synthetic product payload twice under distinct trusted contexts representing 1C:УТ and 1С:Бухгалтерия instances. Tenant, source record ID, source code, and opaque revision are held constant; source-instance ID and explicit legal-entity mapping differ. The test requires the resulting canonical legal-entity scope and idempotency key to remain distinct. This prevents a future implementation from treating matching external IDs/codes/revisions as proof that two source records are one identity.

This is a pure-function test only. It does not establish actual 1C product semantics, source authorization, adapter behavior, persistence constraints, or safe cross-source reconciliation. No mappings are inferred by code, name, or SKU; a shared canonical product may only be introduced later through a separately reviewed explicit mapping contract. No schema, API, permissions, migrations, formulas, or runtime integrations changed. Synthetic fixture only; Full G0 remains **NOT PASSED**.


### M1-3 CI evidence

On PR source head `462f22eb9c78d2425fc6fce1aeca05f41cee6508`, GitHub Actions passed: API [run 42358201959](https://github.com/Simplkz/SIM/actions/runs/42358201959) completed lock/sync/export checks, loopback-only Compose, ephemeral PostgreSQL migration cycle and **152/152 synthetic unit/API/SQL tests**; Web [run 42358201870](https://github.com/Simplkz/SIM/actions/runs/42358201870) passed TypeScript, Playwright **4/4**, and Next.js production build. The API suite includes 35 M1 contract tests (34 previous M1-2 tests plus this M1-3 source-instance case). This evidence is GitHub-hosted CI for the PR head, not a real 1C connection or runtime integration. Draft PR [#18](https://github.com/Simplkz/SIM/pull/18) remains unmerged; Full G0 remains NOT PASSED.


## 11. M1-4 — proposed manual product-link contract (pure and synthetic)

### Purpose and boundary

A manual link may state that one normalized product record from a trusted 1C:УТ source instance and one normalized product record from a separate trusted 1С:Бухгалтерия source instance refer to an explicitly selected SIM canonical product. This is a reviewed relationship; it does not merge, overwrite, or replace either source record. No match is inferred from SKU, code, name, barcode, revision, or equal payload values.

The pure model is in apps/api/src/sima/source_mappings.py. It has no I/O, database, API, authorization, or 1C dependency. The caller supplies trusted SourceProductRef values, canonical product ID, actor reference, event timestamp, and a mapping from each source instance/legal-entity pair to a shared canonical legal-entity scope. That context is required; it is not authenticated by this module. Missing or unequal legal-entity scopes fail closed.

### Contract shape and invariants

- SourceProductRef retains tenant ID, source-instance ID, source record ID, opaque source revision and the full legal-entity scope. The source identity key is tenant + source instance + source record ID; revision is retained as the decision evidence and does not create a second product identity.
- ManualProductMapping carries an explicitly supplied mapping ID and canonical product ID, both source snapshots, tenant, and the shared canonical legal-entity scope. Exactly two different source instances are linked.
- MappingEvent is an in-memory append-only contract: linked and revoked events retain the same mapping snapshot, event ID, timestamp, actor reference, and a reason code for revocation. A correction appends a revoke event and then, if appropriate, a new mapping ID/event. The original link and both source revisions remain in history.
- One active mapping may claim a given source identity. A source identity already used by an active link cannot be attached to another canonical product or source record. Revocation releases that identity for a new explicit mapping, while old events remain unchanged.
- Duplicate mapping IDs, event IDs, replayed/malformed history, same-instance pairs, cross-tenant pairs, missing legal-entity aliases, unequal canonical entity scopes, and inactive/unknown revocations return stable content-free codes.
- This test model does not define permission to create/revoke, reviewer approval, retention, persistence transactions, concurrency locking, canonical product lifecycle, source revision reconciliation, or how authorized legal-entity aliases are established. Those require separate decisions and a database/API design before production use.

### Synthetic verification

apps/api/tests/test_manual_source_mappings.py checks explicit links, preservation of distinct source IDs and revisions, cross-tenant/entity rejection, active source-identity conflicts (including changed revisions), duplicate IDs, offset-bearing timestamps, append-only revocation, correction after revocation and malformed history. Tests use hand-authored synthetic values only. The contract does not interact with or change the M1-2 normalizer records. GitHub Actions evidence will be recorded after CI finishes for the branch head. Full G0 remains NOT PASSED.


### M1-4 GitHub Actions evidence

On source head `71e3b0b92ff4b82dc25779908b2823d449feda2c`, API [run 42360183989: PASS](https://github.com/Simplkz/SIM/actions/runs/42360183989): dependency lock/sync/export, loopback-only Compose, ephemeral PostgreSQL migration cycle, and **166/166 synthetic unit/API/SQL tests**. Web [run 42360183983: PASS](https://github.com/Simplkz/SIM/actions/runs/42360183983): TypeScript, Playwright **4/4**, and Next.js production build. The API test log confirms 166 tests and OK. These are GitHub-hosted synthetic checks; no local run or 1C integration occurred. Draft PR #19 remains unmerged; Full G0 remains NOT PASSED.


## 12. M1-5 — conflicting and repeated manual-link decisions

The prior create operation rejected a second link when that link was evaluated against history already containing the first. Review found a gap: two individually valid decisions created from the same stale history snapshot could later be combined, and replay did not re-check active source-identity uniqueness. The M1-5 pure replay now rejects a history that activates either source identity in more than one link, using the content-free code history_source_identity_conflict. This is a history validation invariant, not a concurrency control mechanism.

Synthetic tests cover conflict on the left and right source, two competing decisions built against the same empty snapshot, and two competing corrections built against the same revoked history. Each candidate remains independently valid; their combined ordered event history is rejected. Revocation tests assert the prior link event and its source revision snapshots remain unchanged while the revoke event is appended. This demonstrates the pure contract behavior only. It cannot serialize simultaneous writes or guarantee uniqueness under concurrent persistence; any future DB implementation must add an atomic uniqueness/transaction design and tests. No DB/API/auth/adapter, schema, permissions or 1C connection was added. Full G0 remains NOT PASSED.

M1-4 Web CI check for exact source SHA 02a4c0d0ff9dffc9d66933ca01d50c28aaf5025f: [run 42360391238](https://github.com/Simplkz/SIM/actions/runs/42360391238) status was checked and its final result is recorded in the follow-up implementation status.


### M1-5 GitHub Actions evidence

On source head `93722abdf34dcb3a22bea3d40e69b6186797010b`, API [run 42360864986: PASS](https://github.com/Simplkz/SIM/actions/runs/42360864986) completed dependency lock/sync/export, loopback-only Compose, ephemeral PostgreSQL migration cycle, and **169/169 synthetic unit/API/SQL tests**. Web [run 42360865016: PASS](https://github.com/Simplkz/SIM/actions/runs/42360865016) passed TypeScript, Playwright **4/4**, and Next.js production build. M1-4 Web CI for requested SHA `02a4c0d0ff9dffc9d66933ca01d50c28aaf5025f` also completed successfully: [run 42360391238](https://github.com/Simplkz/SIM/actions/runs/42360391238). GitHub-hosted tests only; no local or live 1C validation. Draft PR #20 remains unmerged; Full G0 remains NOT PASSED.


## 13. M1-6 — manual mapping confirmation and audit design (proposal only)

This section specifies a future human workflow for a pure mapping decision. It does not grant write permissions, authenticate a person, persist events, or change the existing read-only CP-007 baseline. The current M1-4/5 pure functions accept actor references as input and must not be treated as an authorization boundary.

### Proposed create flow

1. The operator explicitly selects one already normalized source product from each of two distinct source instances and an existing canonical SIMA product. No auto-match or preselected target is allowed. The two source records stay separate.
2. Before confirmation, show a review summary with tenant, mapped canonical legal-entity scope, source type/instance, source record IDs, source revision tokens, and selected canonical product ID. Require both source scopes to resolve through approved explicit aliases to exactly the same non-empty entity scope. A missing mapping, changed source revision, archived/unknown target, or active-source conflict blocks the action.
3. The operator performs one explicit confirmation action against that exact summary. A preview fingerprint plus expected mapping-history version is bound to the command. At commit time a future server must recompute/recheck the preview; if any identity, revision, scope, target, or active mapping state changed, reject as stale and require a fresh review.
4. The future server derives actor identity from its authenticated session, records a server UTC timestamp, and appends a link event. It never accepts actor identity or event time as trusted client fields. Record a stable command ID: retrying the same ID with the same request returns the same decision; reusing it with different content fails closed.

### Proposed revoke/correction flow

1. Display the active mapping and its source references/revision snapshots and canonical target before revocation.
2. Require a controlled reason code and a separate explicit confirmation of the exact mapping ID. Recommended initial codes: wrong_source_pair, wrong_legal_entity_scope, duplicate_source_mapping, source_identity_corrected, and other. Free-text notes are omitted until CP-002 approves purpose, access and retention.
3. Append a revoke event with mapping ID and immutable prior mapping snapshot, actor from trusted server session, server timestamp, command ID and reason code. Never edit/delete the original link event. A correction, when appropriate, uses a new mapping/event ID and receives a fresh preview/confirmation; do not make revocation plus relink one silent replacement.

### Duplicate and competition controls for future persistence

- Enforce one active link per source identity on either endpoint, where source identity is tenant + source instance + source record ID; source revision remains evidence, not a uniqueness escape hatch.
- Make link/revoke commands idempotent by command ID and payload digest; reject same command ID with a different digest.
- Recheck both endpoints and the expected history version inside one atomic transaction. Use a database uniqueness invariant/locking or equivalent serialization so simultaneous valid previews cannot both commit. Return a stable conflict/stale-preview result and require the losing operator to refresh and reconfirm.
- Keep decision event ID unique and mapping IDs non-reusable. Append-only audit records carry actor reference, action, timestamp, source references/revisions, tenant/entity scope, canonical target, reason code, command ID and contract/policy version. Exact audit retention and actor pseudonymization remain CP-002 decisions.

### Decisions still open before any write implementation

- CP-007 is currently read-only. Which existing user(s)/future permissions may create and revoke mappings? No role or grant is introduced here.
- Is one explicit operator confirmation sufficient, or must a second person approve links across legal entities or source systems? No reviewer role or two-person flow is assumed.
- Who may define/approve source-to-canonical legal-entity aliases and canonical product targets?
- Confirm the reason-code vocabulary, whether evidence references are needed, actor identifier pseudonymization, audit visibility and retention under CP-002.
- Define the persistent concurrency/version primitive and user-facing stale-preview resolution before schema/API work.

This is a design only; no code, test, API, database, migration, authorization, 1C integration or storage was added in M1-6. The M1-4/5 synthetic contract tests remain the only behavior evidence. Full G0 remains NOT PASSED.


## 14. M1-7 — synthetic confirmation command contract (no write path)

The pure module apps/api/src/sima/mapping_confirmation_contract.py defines a future command-validation contract only. A preview fingerprint binds the explicit mapping snapshot (tenant, both source instances/IDs/revisions, legal-entity scope, canonical target) to an opaque history version. Confirmation payload is restricted to command ID, preview fingerprint, and expected history version. A changed history/preview is stale; an active source identity conflict is rejected.

A prior synthetic receipt makes a retry with the same command ID and same payload digest return the prior outcome marker; reusing that command ID with changed content is rejected. Actor reference and offset-bearing server timestamp are passed as a separate trusted attribution value, never accepted in the untrusted payload. The module does not authenticate or prove that this separate value is trusted. The result is only an immutable ConfirmationIntent; no event is applied, no mapping is changed, and no receipt is written. Tests use only synthetic values. This is not an API, transaction, authorization, database, or enabled write flow. CP-007 remains read-only.

CI result will be recorded when GitHub Actions complete for the new feature head. Full G0 remains NOT PASSED.


### M1-7 GitHub Actions evidence

On source head `9503ed445891f456c299a5717a1dc898ded494cb`, API [run 42373811476: PASS](https://github.com/Simplkz/SIM/actions/runs/42373811476) completed pinned lock/sync/export, loopback-only Compose, ephemeral PostgreSQL migration cycle, and **177/177 synthetic unit/API/SQL tests**. Web [run 42373811459: PASS](https://github.com/Simplkz/SIM/actions/runs/42373811459) passed TypeScript, Playwright **4/4**, and Next.js production build. Initial API run [42373658250](https://github.com/Simplkz/SIM/actions/runs/42373658250) failed because a test helper contained a literal backslash-n sequence and raised SyntaxError; corrected in the next commit. No local/live 1C or persistence validation. Full G0 remains NOT PASSED.
