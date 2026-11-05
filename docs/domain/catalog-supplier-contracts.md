# Catalog and supplier contracts — proposal

**Status:** technical defaults were approved for contract design by the project owner’s instruction on 2026-11-05; no schema or API is implemented. Legal field/retention review remains open under CP-002.  
**Scope:** organization catalog, legal entities, warehouses, suppliers, supplier offers, imports and historical snapshots. No migrations, API handlers or access policies are changed by this document.

Owner confirmed all CP-010 catalog recommendations on 2026-11-05. The contract and synthetic-only read implementation are in [CP-010 catalog contract](CP-010-CATALOG-CONTRACT-PROPOSAL.md) and draft PR #6. Tenant boundaries remain as approved in CP-005. The API is read-only because the current identity schema has no role/action matrix; catalog writes stay denied and no new roles are added. Full G0 remains NOT PASSED.

## Core ownership model

Keep three boundaries explicit:

- **Tenant** is the customer workspace and the isolation boundary. It owns operational records and billing/subscription relationships.
- **Legal entity** is a tenant-owned company that appears on contracts, invoices, import declarations and shipment records. It is not an authentication principal or an independent tenant.
- **Warehouse** is a tenant-owned physical or logical storage location. A warehouse may optionally be assigned to one legal entity only if operations confirm that a warehouse cannot serve multiple entities.

Recommended key shape for tenant-owned rows: globally unique opaque row ID plus `tenant_id`; all parent/child references that cross tables also carry `tenant_id` and use composite foreign keys. When a record is legally entity-specific, include `legal_entity_id` and enforce that it belongs to the same tenant. Do not accept tenant ownership from a request body: derive it from the authenticated principal's active membership, then validate any selected legal entity or warehouse against that tenant.

## Proposed domain contracts

| Contract | Proposed fields and invariants | Open decisions |
| --- | --- | --- |
| Product | Internal stable ID, tenant ID, display name, optional category, base unit, active/archive state, created/updated timestamps. Product identity is never inferred from an invoice SKU. | Is an internal code required? Is uniqueness tenant-wide or scoped to legal entity? |
| Warehouse | Internal ID, tenant ID, human code, name, IANA time zone, active/archive state. A code is unique within a tenant, unless the business chooses an entity-scoped code. | Can multiple legal entities share one warehouse? Which time-zone default and validation list? |
| Supplier | Internal ID, tenant ID, legal name, registration identifiers, address/contact fields, active/archive state. Sensitive identifiers should be minimized, masked in UI where appropriate and excluded from routine logs. | Are suppliers global per tenant or legal-entity-specific? Which Kazakhstan registration identifiers are required, optional or foreign-supplier alternatives? |
| Supplier offer | Tenant ID, supplier ID, product ID, supplier's external SKU, optional product description, quoted price/currency, price unit, package quantity, MOQ/order multiple, validity interval and source. Composite foreign keys ensure supplier and product belong to the same tenant. | Which fields are needed for first release? Price basis, package conversion and MOQ semantics require explicit definitions before calculations. |
| Import row | Import batch ID, tenant ID, row number, raw source identifiers and parsed candidate values, user-confirmed product/warehouse IDs, validation status. Unknown records remain unresolved and are not auto-created. | Import retention period and permitted source formats/size are not set here. |
| Historical document line | Immutable snapshot of the original product label/SKU, supplier offer label, currency, price, unit, quantity and legal entity as entered/confirmed at the time. Optional catalog IDs aid navigation but do not replace the snapshot. | Retention, anonymization and deletion policy need legal/product review. |

### Supplier identifiers and product matching

External SKU belongs to a supplier offer, not to the product. Different suppliers may use different codes for the same product; the same external SKU may also exist at different suppliers. Do not make a tenant-wide unique constraint on supplier SKU. Barcode/GTIN can be an additional identifier only after deciding which standards and duplicate behavior are supported; it must not silently replace the product's internal ID.

Automatic matching may suggest candidates using user-visible evidence, but uncertain matches require confirmation. An import must preserve raw values and surface unmatched rows; it must not create products, suppliers or warehouses implicitly. Confirmed mappings are tenant-scoped and auditable.

## API and authorization contract (proposed)

For a future `/v1` API, define resources around `products`, `warehouses`, `suppliers`, `supplier-offers` and import batches. Tenant context comes from the authenticated identity and verified membership. A requested legal entity or warehouse is an object selector, not authority: the service checks tenant membership, existing object ownership and the existing role/action matrix on every request.

Use consistent failure classes without leaking another tenant's record existence:

- `401 unauthenticated`: no valid identity.
- `403 forbidden`: identity is authenticated but lacks membership or permission.
- `404 not found`: the object is outside the caller-visible tenant scope, returning the same external result as an unknown ID where appropriate.
- `409 conflict`: tenant-scoped business key collision or stale update.
- `422 validation error`: malformed fields or invalid relationship within the caller's scope.

For writes, use explicit schemas, server-side validation, idempotency keys for import submission, and an audit event for business changes. Never expose service credentials to the client. Start with deny-by-default authorization and map existing approved roles; adding roles or permissions is out of scope.

## Database isolation contract (proposed, not SQL)

1. Enable row-level security on every tenant-owned table and use one shared membership predicate derived from the authenticated user.
2. Revoke broad table grants where policies are intended to control writes; expose only required operations.
3. Add composite unique constraints and foreign keys, such as `(tenant_id, supplier_id)` and `(tenant_id, product_id)`, so cross-tenant relationships cannot be constructed even by a privileged application bug.
4. Validate `legal_entity_id` and `warehouse_id` under the same tenant in both the service boundary and database constraints/policies.
5. Keep immutable historical snapshots independent of subsequent catalog edits. Catalog deletion should archive referenced records or be rejected; it must not rewrite existing documents.
6. Do not make application-side filtering the only isolation control. Test authorization and relationships against two tenants with real database roles/RLS.

## Contract-test matrix required before schema implementation

- Tenant A can list/create/update only its products, warehouses, suppliers and offers.
- Tenant A cannot read or mutate Tenant B rows by guessed IDs, query filters, nested references or malformed request payloads.
- A product from Tenant B cannot be linked to a supplier from Tenant A; composite FK/RLS rejection is asserted.
- A legal entity or warehouse from another tenant is rejected with no data leak.
- Existing read-only role cannot write; each write-capable current role follows its approved matrix. No new role is introduced.
- A duplicate external SKU is permitted across different suppliers but duplicate offer identity for the same supplier is rejected according to the confirmed key.
- Unknown import rows remain unresolved until a person confirms a mapping; retrying a batch with the same idempotency key creates no duplicate.
- Catalog rename/archive does not alter historic invoice or shipment snapshots.
- Every permitted write records a tenant-scoped audit event; direct audit mutation is rejected if immutable audit is adopted for SIMA.
- Tests verify fixture cleanup in success and failure paths.

## Decisions to confirm before migrations/API

1. Product internal-code requirement and uniqueness scope (recommended: optional at first; if used, unique per tenant).
2. Legal-entity registration fields and validation for Kazakhstan and foreign suppliers; avoid treating BIN/IIN as universal supplier identifiers.
3. Whether suppliers and offers are tenant-wide or legal-entity-specific.
4. Whether warehouses may serve multiple legal entities and their default time zone.
5. Barcode/GTIN support and duplicate policy.
6. Offer price basis, currency handling, unit conversion, package size, MOQ and validity semantics. Do not calculate from these until confirmed.
7. Import source retention and deletion/anonymization schedule.
8. Existing role-to-action matrix for catalog maintenance and mapping confirmation.
9. Catalog archive/delete behavior and audit retention requirements.
10. Exact authentication subject and membership model after CP-001–003/G0.

This proposal does not define tax, FX, landed-cost, available-stock or replenishment formulas. It does not modify legacy schema or create tables.


## Утверждённые технические defaults CP-005 (2026-11-05)

Пакет CP-001–003/G0 рекомендует: общие для tenant товары со стабильными UUID; внутренний код необязателен и уникален в tenant; общий справочник поставщиков с условиями предложений в контексте legal entity; общие склады tenant с раздельным учётом остатков по legal entity; проверку tenant на сервере, RLS и composite foreign keys; ручное сопоставление неизвестных импортных строк; неизменяемые исходные snapshots документов. Это approved defaults для разработки контракта/схемы по прямому поручению владельца, но не правовая валидация реквизитов или retention. См. [решение владельца](../decisions/G0-CP005-OWNER-RECORD-2026-11-05.md).
