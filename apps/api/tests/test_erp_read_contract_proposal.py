"""Synthetic M1 acceptance vectors for the proposed read-only ERP contract.

This module is intentionally test-only. It does not import or exercise SIMA runtime
code, connect to 1C, persist records, or establish a production integration.
"""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any


OBJECT_TYPES = {
    "product",
    "warehouse",
    "inventory_balance",
    "sale_line",
    "return_line",
}


class ContractError(ValueError):
    """Content-free contract rejection carrying a stable code only."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class SourceBinding:
    tenant_id: str
    source_instance_id: str
    # Synthetic mappings from source references into this source/tenant scope.
    legal_entities: dict[str, str]
    # Each reference is explicitly scoped to the mapped SIMA legal entity/entities.
    product_entity_scopes: dict[str, frozenset[str]]
    warehouse_entity_scopes: dict[str, frozenset[str]]
    sale_entity_scopes: dict[str, str]
    units: dict[str, str]


def normalize_scope(payload: dict[str, Any], binding: SourceBinding) -> dict[str, str]:
    """Test oracle: inject scope from the trusted binding; never trust payload scope."""
    if any(key in payload for key in ("tenant_id", "source_instance_id", "sima_record_id")):
        raise ContractError("payload_scope_forbidden")
    object_type = payload.get("object_type")
    source_record_id = payload.get("source_record_id")
    if object_type not in OBJECT_TYPES:
        raise ContractError("unknown_object_type")
    if not isinstance(source_record_id, str) or not source_record_id.strip():
        raise ContractError("source_identity_missing")

    result = {
        "tenant_id": binding.tenant_id,
        "source_instance_id": binding.source_instance_id,
        "object_type": object_type,
        "source_record_id": source_record_id,
    }
    if object_type in {"inventory_balance", "sale_line", "return_line"}:
        source_entity_ref = payload.get("source_legal_entity_ref")
        legal_entity_id = binding.legal_entities.get(source_entity_ref)
        if legal_entity_id is None:
            raise ContractError("legal_entity_mapping_unresolved")
        result["legal_entity_id"] = legal_entity_id
        source_product = payload.get("source_product_ref")
        if legal_entity_id not in binding.product_entity_scopes.get(source_product, frozenset()):
            raise ContractError("source_reference_unresolved")
        source_warehouse = payload.get("source_warehouse_ref")
        if legal_entity_id not in binding.warehouse_entity_scopes.get(source_warehouse, frozenset()):
            raise ContractError("source_reference_unresolved")
        if object_type == "return_line":
            original_sale = payload.get("source_original_sale_ref")
            if original_sale is not None and binding.sale_entity_scopes.get(original_sale) != legal_entity_id:
                raise ContractError("original_sale_reference_unresolved")
    return result


def identity_tuple(
    tenant_id: str, source_instance_id: str, object_type: str, source_record_id: str
) -> tuple[str, str, str, str]:
    return tenant_id, source_instance_id, object_type, source_record_id


def idempotency_key(
    tenant_id: str,
    source_instance_id: str,
    object_type: str,
    source_record_id: str,
    source_revision: str,
) -> str:
    identity = [
        tenant_id,
        source_instance_id,
        object_type,
        source_record_id,
        source_revision,
    ]
    canonical = json.dumps(identity, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def replay_decision(
    stored_revision: str | None,
    stored_hash: str,
    incoming_revision: str | None,
    incoming_hash: str,
) -> str:
    """Opaque source revisions are compared for equality, never lexicographically."""
    if incoming_revision is None:
        return "ordering_unknown"
    if stored_revision == incoming_revision:
        return "noop" if stored_hash == incoming_hash else "revision_conflict"
    return "append_version_order_unresolved"


def quantity(value: str | None) -> Decimal | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ContractError("invalid_decimal")
    try:
        parsed = Decimal(value)
    except InvalidOperation as exc:
        raise ContractError("invalid_decimal") from exc
    if not parsed.is_finite():
        raise ContractError("invalid_decimal")
    return parsed


def confirmed_sale(status: str) -> bool:
    return status == "posted"


def resolve_unit(source_unit: str, unit_mapping: dict[str, str]) -> tuple[str | None, str | None]:
    mapped = unit_mapping.get(source_unit)
    return (mapped, None) if mapped is not None else (None, "unknown_unit")


def revision_fingerprint(
    source_revision: str | None, source_updated_at: str | None, payload_hash: str | None
) -> tuple[str, ...] | None:
    if source_revision is not None:
        return ("source_revision", source_revision)
    if source_updated_at is not None and payload_hash is not None:
        return ("fallback_candidate", source_updated_at, payload_hash)
    return None


def freshness_state(source_as_of: str, now: datetime, threshold_seconds: int | None) -> str:
    if threshold_seconds is None:
        return "unknown"
    try:
        instant = datetime.fromisoformat(source_as_of.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ContractError("invalid_timestamp") from exc
    if instant.tzinfo is None:
        raise ContractError("invalid_timestamp")
    age = (now.astimezone(timezone.utc) - instant.astimezone(timezone.utc)).total_seconds()
    return "stale" if age > threshold_seconds else "fresh"


def inferred_deletions_from_snapshot_absence(
    prior_ids: set[str], present_ids: set[str]
) -> set[str]:
    """Absence is never a tombstone; deletion requires an explicit source event."""
    del prior_ids, present_ids
    return set()


def load_contract_fixture() -> dict[str, Any]:
    fixture_path = Path(__file__).parent / "fixtures" / "erp_read_contract.v1.json"
    return json.loads(fixture_path.read_text(encoding="utf-8"))


def binding_from_fixture(fixture: dict[str, Any]) -> SourceBinding:
    raw = fixture["source_binding"]
    return SourceBinding(
        tenant_id=raw["tenant_id"],
        source_instance_id=raw["source_instance_id"],
        legal_entities=raw["legal_entities"],
        product_entity_scopes={
            key: frozenset(value) for key, value in raw["product_entity_scopes"].items()
        },
        warehouse_entity_scopes={
            key: frozenset(value) for key, value in raw["warehouse_entity_scopes"].items()
        },
        sale_entity_scopes=raw["sale_entity_scopes"],
        units=raw["units"],
    )


class SyntheticErpReadContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.binding_a = SourceBinding(
            tenant_id="tenant-a",
            source_instance_id="source-a",
            legal_entities={
                "1c-entity-a": "sima-entity-a",
                "1c-entity-other": "sima-entity-other",
            },
            product_entity_scopes={
                "1c-product-a": frozenset({"sima-entity-a"}),
                "1c-product-other": frozenset({"sima-entity-other"}),
            },
            warehouse_entity_scopes={
                "1c-warehouse-a": frozenset({"sima-entity-a"}),
                "1c-warehouse-other": frozenset({"sima-entity-other"}),
            },
            sale_entity_scopes={
                "1c-sale-a": "sima-entity-a",
                "1c-sale-other": "sima-entity-other",
            },
            units={"piece": "EA"},
        )
        self.fixture = load_contract_fixture()
        self.fixture_binding = binding_from_fixture(self.fixture)

    def test_versioned_fixture_covers_all_five_objects_without_financial_fields(self) -> None:
        fixture = self.fixture
        self.assertEqual(fixture["contract_version"], "sima.erp-read.v1")
        self.assertEqual(fixture["purpose"], "synthetic_contract_tests_only")
        self.assertEqual(
            {case["payload"]["object_type"] for case in fixture["accepted"]},
            OBJECT_TYPES,
        )
        forbidden_keys = {
            "available_quantity",
            "currency",
            "landed_cost",
            "net_sales",
            "profit",
            "revenue",
            "tax_amount",
            "unit_price",
        }

        def collect_keys(value: Any) -> set[str]:
            if isinstance(value, dict):
                return set(value) | set().union(*(collect_keys(item) for item in value.values()))
            if isinstance(value, list):
                return set().union(*(collect_keys(item) for item in value))
            return set()

        self.assertFalse(forbidden_keys & collect_keys(fixture))

    def test_accepted_versioned_fixture_vectors_match_server_scope(self) -> None:
        for case in self.fixture["accepted"]:
            with self.subTest(case=case["case_id"]):
                normalized = normalize_scope(case["payload"], self.fixture_binding)
                self.assertEqual(normalized, case["expected_scope"])

    def test_rejected_versioned_fixture_vectors_fail_with_content_free_codes(self) -> None:
        for case in self.fixture["rejected"]:
            with self.subTest(case=case["case_id"]):
                with self.assertRaises(ContractError) as error:
                    normalize_scope(case["payload"], self.fixture_binding)
                self.assertEqual(error.exception.code, case["expected_error"])
                self.assertEqual(str(error.exception), case["expected_error"])
                self.assertNotIn(case["case_id"], str(error.exception))

    def test_contract_covers_only_the_five_approved_read_objects(self) -> None:
        self.assertEqual(
            OBJECT_TYPES,
            {"product", "warehouse", "inventory_balance", "sale_line", "return_line"},
        )
        for object_type in sorted(OBJECT_TYPES):
            payload = {"object_type": object_type, "source_record_id": "synthetic-1"}
            if object_type in {"inventory_balance", "sale_line", "return_line"}:
                payload.update(
                    {
                        "source_legal_entity_ref": "1c-entity-a",
                        "source_product_ref": "1c-product-a",
                        "source_warehouse_ref": "1c-warehouse-a",
                    }
                )
                if object_type == "return_line":
                    payload["source_original_sale_ref"] = "1c-sale-a"
            normalized = normalize_scope(payload, self.binding_a)
            self.assertEqual(normalized["tenant_id"], "tenant-a")
            self.assertEqual(normalized["source_instance_id"], "source-a")

    def test_tenant_and_source_instance_are_injected_not_payload_controlled(self) -> None:
        for forged in (
            {"tenant_id": "tenant-b"},
            {"source_instance_id": "source-b"},
            {"sima_record_id": "foreign-internal-id"},
        ):
            with self.subTest(forged=forged):
                with self.assertRaises(ContractError) as error:
                    normalize_scope(
                        {
                            "object_type": "product",
                            "source_record_id": "synthetic-1",
                            **forged,
                        },
                        self.binding_a,
                    )
                self.assertEqual(error.exception.code, "payload_scope_forbidden")

    def test_foreign_or_unmapped_product_and_warehouse_references_fail_closed(self) -> None:
        for field, value in (
            ("source_product_ref", "tenant-b-product"),
            ("source_warehouse_ref", "tenant-b-warehouse"),
        ):
            with self.subTest(field=field):
                payload = {
                    "object_type": "sale_line",
                    "source_record_id": "sale-line-1",
                    "source_legal_entity_ref": "1c-entity-a",
                    "source_product_ref": "1c-product-a",
                    "source_warehouse_ref": "1c-warehouse-a",
                    field: value,
                }
                with self.assertRaises(ContractError) as error:
                    normalize_scope(payload, self.binding_a)
                self.assertEqual(error.exception.code, "source_reference_unresolved")

    def test_same_tenant_but_unscoped_product_or_warehouse_fails(self) -> None:
        cases = (
            # Product A is valid only for entity A; warehouse is valid for entity B.
            ("1c-product-a", "1c-warehouse-other"),
            # Product B is valid for entity B; warehouse A is valid only for entity A.
            ("1c-product-other", "1c-warehouse-a"),
        )
        for product_ref, warehouse_ref in cases:
            with self.subTest(product_ref=product_ref, warehouse_ref=warehouse_ref):
                with self.assertRaises(ContractError) as error:
                    normalize_scope(
                        {
                            "object_type": "inventory_balance",
                            "source_record_id": "balance-other-entity",
                            "source_legal_entity_ref": "1c-entity-other",
                            "source_product_ref": product_ref,
                            "source_warehouse_ref": warehouse_ref,
                        },
                        self.binding_a,
                    )
                self.assertEqual(error.exception.code, "source_reference_unresolved")

    def test_return_cannot_link_to_a_sale_in_another_legal_entity(self) -> None:
        with self.assertRaises(ContractError) as error:
            normalize_scope(
                {
                    "object_type": "return_line",
                    "source_record_id": "return-entity-a",
                    "source_legal_entity_ref": "1c-entity-a",
                    "source_product_ref": "1c-product-a",
                    "source_warehouse_ref": "1c-warehouse-a",
                    "source_original_sale_ref": "1c-sale-other",
                },
                self.binding_a,
            )
        self.assertEqual(error.exception.code, "original_sale_reference_unresolved")

    def test_return_cannot_link_to_a_foreign_or_unmapped_sale(self) -> None:
        with self.assertRaises(ContractError) as error:
            normalize_scope(
                {
                    "object_type": "return_line",
                    "source_record_id": "return-1",
                    "source_legal_entity_ref": "1c-entity-a",
                    "source_product_ref": "1c-product-a",
                    "source_warehouse_ref": "1c-warehouse-a",
                    "source_original_sale_ref": "tenant-b-sale",
                },
                self.binding_a,
            )
        self.assertEqual(error.exception.code, "original_sale_reference_unresolved")

    def test_unmapped_unit_is_unresolved_and_never_converted(self) -> None:
        self.assertEqual(resolve_unit("piece", self.binding_a.units or {}), ("EA", None))
        self.assertEqual(resolve_unit("mystery-unit", self.binding_a.units or {}), (None, "unknown_unit"))

    def test_timestamp_hash_fallback_is_a_candidate_not_an_ordering_rule(self) -> None:
        fallback = revision_fingerprint(None, "2026-11-07T10:00:00Z", "hash-a")
        self.assertEqual(fallback, ("fallback_candidate", "2026-11-07T10:00:00Z", "hash-a"))
        self.assertIsNone(revision_fingerprint(None, None, "hash-a"))
        self.assertEqual(revision_fingerprint("opaque-r2", None, None), ("source_revision", "opaque-r2"))

    def test_same_external_id_is_isolated_by_tenant_and_source_instance(self) -> None:
        a = identity_tuple("tenant-a", "source-a", "product", "same-1c-id")
        b = identity_tuple("tenant-b", "source-b", "product", "same-1c-id")
        self.assertNotEqual(a, b)

    def test_identity_includes_object_type(self) -> None:
        product = identity_tuple("tenant-a", "source-a", "product", "42")
        warehouse = identity_tuple("tenant-a", "source-a", "warehouse", "42")
        self.assertNotEqual(product, warehouse)

    def test_idempotency_key_is_stable_and_scoped(self) -> None:
        key = idempotency_key("tenant-a", "source-a", "sale_line", "doc/1", "rev-1")
        self.assertEqual(
            key,
            idempotency_key("tenant-a", "source-a", "sale_line", "doc/1", "rev-1"),
        )
        self.assertNotEqual(
            key,
            idempotency_key("tenant-b", "source-b", "sale_line", "doc/1", "rev-1"),
        )
        self.assertNotEqual(
            key,
            idempotency_key("tenant-a", "source-a", "sale_line", "doc/1", "rev-2"),
        )

    def test_same_revision_and_hash_is_an_idempotent_noop(self) -> None:
        self.assertEqual(replay_decision("r1", "h1", "r1", "h1"), "noop")

    def test_same_revision_with_different_hash_is_a_conflict(self) -> None:
        self.assertEqual(
            replay_decision("r1", "h1", "r1", "h2"),
            "revision_conflict",
        )

    def test_opaque_revisions_are_not_ordered_lexicographically(self) -> None:
        self.assertEqual(
            replay_decision("10", "h10", "2", "h2"),
            "append_version_order_unresolved",
        )

    def test_missing_revision_does_not_create_an_order(self) -> None:
        self.assertEqual(
            replay_decision("r1", "h1", None, "h2"),
            "ordering_unknown",
        )

    def test_sku_and_name_are_not_canonical_identity(self) -> None:
        first = {"source_record_id": "id-a", "source_code": "00042", "name": "Widget"}
        second = {"source_record_id": "id-b", "source_code": "00042", "name": "Widget"}
        first_identity = identity_tuple("tenant-a", "source-a", "product", first["source_record_id"])
        second_identity = identity_tuple("tenant-a", "source-a", "product", second["source_record_id"])
        self.assertNotEqual(first_identity, second_identity)

    def test_unmapped_or_foreign_legal_entity_fails_closed(self) -> None:
        for source_entity in ("unknown-entity", "tenant-b-entity"):
            with self.subTest(source_entity=source_entity):
                with self.assertRaises(ContractError) as error:
                    normalize_scope(
                        {
                            "object_type": "inventory_balance",
                            "source_record_id": "balance-1",
                            "source_legal_entity_ref": source_entity,
                        },
                        self.binding_a,
                    )
                self.assertEqual(error.exception.code, "legal_entity_mapping_unresolved")

    def test_balance_measures_remain_separate_and_null_is_not_zero(self) -> None:
        physical = quantity("12.500")
        reserved = quantity(None)
        unavailable = quantity("2")
        self.assertEqual(physical, Decimal("12.500"))
        self.assertIsNone(reserved)
        self.assertNotEqual(reserved, Decimal("0"))
        self.assertEqual(unavailable, Decimal("2"))
        self.assertNotIn("available_quantity", {
            "physical_quantity": physical,
            "reserved_quantity": reserved,
            "unavailable_quantity": unavailable,
        })

    def test_decimal_precision_is_preserved_without_float_conversion(self) -> None:
        value = quantity("100000000000000000000.0001")
        self.assertEqual(str(value), "100000000000000000000.0001")
        self.assertIsInstance(value, Decimal)

    def test_invalid_decimal_rejection_is_content_free(self) -> None:
        with self.assertRaises(ContractError) as error:
            quantity("secret-payload-value")
        self.assertEqual(str(error.exception), "invalid_decimal")
        self.assertNotIn("secret-payload-value", str(error.exception))

    def test_snapshot_absence_does_not_imply_zero_or_deletion(self) -> None:
        self.assertEqual(
            inferred_deletions_from_snapshot_absence({"product-1"}, set()),
            set(),
        )

    def test_only_explicitly_posted_sales_are_confirmed(self) -> None:
        for status in ("draft", "cancelled", "reversed", "unknown"):
            self.assertFalse(confirmed_sale(status))
        self.assertTrue(confirmed_sale("posted"))

    def test_return_is_a_separate_object_and_not_inferred_from_negative_sale(self) -> None:
        sale = {"object_type": "sale_line", "source_record_id": "sale-1", "quantity": "-2"}
        return_event = {
            "object_type": "return_line",
            "source_record_id": "return-1",
            "quantity": "2",
        }
        self.assertNotEqual(sale["object_type"], return_event["object_type"])
        self.assertNotEqual(sale["source_record_id"], return_event["source_record_id"])

    def test_freshness_remains_unknown_until_a_threshold_is_approved(self) -> None:
        self.assertEqual(
            freshness_state("2026-11-07T10:00:00Z", datetime.now(timezone.utc), None),
            "unknown",
        )

    def test_invalid_timestamp_is_reported_without_echoing_input(self) -> None:
        with self.assertRaises(ContractError) as error:
            freshness_state("sensitive-invalid-value", datetime.now(timezone.utc), 60)
        self.assertEqual(str(error.exception), "invalid_timestamp")
        self.assertNotIn("sensitive-invalid-value", str(error.exception))


if __name__ == "__main__":
    unittest.main()
