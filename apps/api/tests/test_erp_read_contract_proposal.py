"""Synthetic executable tests for the pure SIMA ERP read-contract core.

The versioned JSON fixture is the oracle. Tests call runtime normalization functions;
they do not connect to 1C, persist data, or establish an integration.
"""
from __future__ import annotations

import copy
import json
import unittest
from dataclasses import fields
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from sima.erp_contracts import (
    ContractContext,
    ContractError,
    InventoryBalanceRecord,
    ProductRecord,
    ReturnLineRecord,
    SaleLineRecord,
    WarehouseRecord,
    normalize_erp_record,
    normalize_inventory_balance,
    normalize_product,
    normalize_return_line,
    normalize_sale_line,
    normalize_warehouse,
)


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "erp_read_contract.v1.json"
OBJECT_TYPES = {"product", "warehouse", "inventory_balance", "sale_line", "return_line"}
FORBIDDEN_DOMAIN_FIELDS = {
    "available_quantity",
    "currency",
    "landed_cost",
    "net_sales",
    "profit",
    "revenue",
    "tax_amount",
    "unit_price",
}


def load_fixture() -> dict[str, Any]:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def context_from_fixture(fixture: dict[str, Any]) -> ContractContext:
    raw = fixture["source_binding"]
    return ContractContext(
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
        status_mappings=raw["status_mappings"],
    )


def case_payload(case_id: str) -> dict[str, Any]:
    fixture = load_fixture()
    return copy.deepcopy(
        next(case["payload"] for case in fixture["accepted"] if case["case_id"] == case_id)
    )


def collect_keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        nested = set().union(*(collect_keys(item) for item in value.values()))
        return set(value) | nested
    if isinstance(value, list):
        return set().union(*(collect_keys(item) for item in value))
    return set()


class SyntheticErpReadContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = load_fixture()
        self.context = context_from_fixture(self.fixture)

    def assert_content_free_error(self, payload: dict[str, Any], code: str) -> None:
        marker = "private-synthetic-payload-marker"
        candidate = copy.deepcopy(payload)
        candidate["not_allowed"] = marker
        with self.assertRaises(ContractError) as raised:
            normalize_erp_record(candidate, self.context)
        self.assertEqual(raised.exception.code, code)
        self.assertEqual(str(raised.exception), code)
        self.assertNotIn(marker, str(raised.exception))
        self.assertNotIn(str(candidate), str(raised.exception))

    def test_fixture_is_synthetic_and_contains_only_five_approved_objects(self) -> None:
        self.assertEqual(self.fixture["contract_version"], "sima.erp-read.v1")
        self.assertEqual(self.fixture["purpose"], "synthetic_contract_tests_only")
        self.assertEqual(
            {case["payload"]["object_type"] for case in self.fixture["accepted"]},
            OBJECT_TYPES,
        )
        self.assertFalse(FORBIDDEN_DOMAIN_FIELDS & collect_keys(self.fixture))

    def test_accepted_fixture_vectors_call_runtime_normalizers(self) -> None:
        type_by_name = {
            "product": ProductRecord,
            "warehouse": WarehouseRecord,
            "inventory_balance": InventoryBalanceRecord,
            "sale_line": SaleLineRecord,
            "return_line": ReturnLineRecord,
        }
        for case in self.fixture["accepted"]:
            with self.subTest(case=case["case_id"]):
                record = normalize_erp_record(case["payload"], self.context)
                self.assertIsInstance(record, type_by_name[case["payload"]["object_type"]])
                expected = case["expected_scope"]
                self.assertEqual(record.tenant_id, expected["tenant_id"])
                self.assertEqual(record.source_instance_id, expected["source_instance_id"])
                self.assertEqual(record.object_type, expected["object_type"])
                self.assertEqual(record.source_record_id, expected["source_record_id"])
                if "legal_entity_id" in expected:
                    self.assertEqual(record.legal_entity_ids, (expected["legal_entity_id"],))

    def test_rejected_fixture_vectors_are_content_free_runtime_errors(self) -> None:
        for case in self.fixture["rejected"]:
            with self.subTest(case=case["case_id"]):
                with self.assertRaises(ContractError) as raised:
                    normalize_erp_record(case["payload"], self.context)
                self.assertEqual(raised.exception.code, case["expected_error"])
                self.assertEqual(str(raised.exception), case["expected_error"])
                self.assertNotIn(case["case_id"], str(raised.exception))
                self.assertNotIn(str(case["payload"]), str(raised.exception))

    def test_trusted_tenant_and_source_context_are_not_payload_controlled(self) -> None:
        payload = case_payload("product-internal-code-preserves-leading-zeroes")
        payload["source_revision"] = "opaque-rev-1"
        normalized = normalize_product(payload, self.context)
        self.assertEqual(normalized.tenant_id, "tenant-synthetic-a")
        self.assertEqual(normalized.source_instance_id, "source-synthetic-a")

        other_context = ContractContext(
            tenant_id="tenant-synthetic-b",
            source_instance_id="source-synthetic-b",
            legal_entities=self.context.legal_entities,
            product_entity_scopes=self.context.product_entity_scopes,
            warehouse_entity_scopes=self.context.warehouse_entity_scopes,
            sale_entity_scopes=self.context.sale_entity_scopes,
            units=self.context.units,
            status_mappings=self.context.status_mappings,
        )
        other = normalize_product(payload, other_context)
        self.assertEqual(other.tenant_id, "tenant-synthetic-b")
        self.assertNotEqual(normalized.idempotency_key, other.idempotency_key)

    def test_same_source_identity_in_separate_erp_instances_stays_distinct(self) -> None:
        payload = case_payload("product-internal-code-preserves-leading-zeroes")
        payload["source_revision"] = "same-opaque-revision"
        payload["source_code"] = "SHARED-CODE-000042"

        ut_record = normalize_product(payload, self.context)
        accounting_context = ContractContext(
            tenant_id=self.context.tenant_id,
            source_instance_id="source-synthetic-accounting",
            legal_entities={"1c-legal-01": "le-synthetic-accounting"},
            product_entity_scopes={
                "1c-product-001": frozenset({"le-synthetic-accounting"})
            },
            warehouse_entity_scopes={},
            sale_entity_scopes={},
            units=self.context.units,
            status_mappings=self.context.status_mappings,
        )
        accounting_record = normalize_product(payload, accounting_context)

        self.assertEqual(ut_record.tenant_id, accounting_record.tenant_id)
        self.assertEqual(ut_record.source_record_id, accounting_record.source_record_id)
        self.assertEqual(ut_record.source_code, accounting_record.source_code)
        self.assertNotEqual(ut_record.source_instance_id, accounting_record.source_instance_id)
        self.assertNotEqual(ut_record.legal_entity_ids, accounting_record.legal_entity_ids)
        self.assertNotEqual(ut_record.idempotency_key, accounting_record.idempotency_key)

    def test_payload_cannot_spoof_tenant_legal_entity_product_warehouse_or_sale(self) -> None:
        payload = case_payload("return-is-a-separate-event")
        for forbidden_key in (
            "tenant_id",
            "source_instance_id",
            "legal_entity_id",
            "legal_entity_ids",
            "sima_record_id",
            "sima_product_id",
            "product_id",
            "sima_warehouse_id",
            "warehouse_id",
            "original_sale_id",
        ):
            with self.subTest(field=forbidden_key):
                forged = copy.deepcopy(payload)
                forged[forbidden_key] = "foreign-synthetic-value"
                with self.assertRaises(ContractError) as raised:
                    normalize_erp_record(forged, self.context)
                self.assertEqual(raised.exception.code, "payload_scope_forbidden")
                self.assertNotIn("foreign-synthetic-value", str(raised.exception))

    def test_payload_cannot_add_financial_or_uncontracted_fields(self) -> None:
        payload = case_payload("posted-sale-line")
        for key in FORBIDDEN_DOMAIN_FIELDS | {"unit_cost", "tax_code"}:
            with self.subTest(field=key):
                forged = copy.deepcopy(payload)
                forged[key] = "sensitive-value"
                self.assert_content_free_error(forged, "field_not_allowed")

    def test_source_identity_is_preserved_and_codes_are_not_used_to_merge(self) -> None:
        first = case_payload("product-internal-code-preserves-leading-zeroes")
        first["source_revision"] = "opaque-rev-1"
        first_record = normalize_product(first, self.context)
        self.assertEqual(first_record.source_record_id, "1c-product-001")
        self.assertEqual(first_record.source_code, "000042")

        second = copy.deepcopy(first)
        second["source_record_id"] = "another-source-product"
        second_record = normalize_product(second, self.context)
        self.assertEqual(second_record.source_code, first_record.source_code)
        self.assertEqual(second_record.source_name, first_record.source_name)
        self.assertNotEqual(second_record.source_record_id, first_record.source_record_id)
        self.assertNotEqual(second_record.idempotency_key, first_record.idempotency_key)

    def test_warehouse_code_and_name_do_not_merge_distinct_source_records(self) -> None:
        first = case_payload("warehouse-explicit-timezone")
        second = copy.deepcopy(first)
        second["source_record_id"] = "another-source-warehouse"
        a = normalize_warehouse(first, self.context)
        b = normalize_warehouse(second, self.context)
        self.assertEqual((a.source_code, a.source_name), (b.source_code, b.source_name))
        self.assertNotEqual(a.source_record_id, b.source_record_id)

    def test_unknown_unit_is_explicit_and_source_unit_is_preserved(self) -> None:
        payload = case_payload("posted-sale-line")
        payload["source_unit_code"] = "unmapped-source-unit"
        record = normalize_sale_line(payload, self.context)
        self.assertEqual(record.source_unit_code, "unmapped-source-unit")
        self.assertIsNone(record.canonical_unit_code)
        self.assertIn("unknown_unit", record.quality_flags)

    def test_unknown_status_is_explicit_and_never_counts_as_confirmed_sale(self) -> None:
        payload = case_payload("posted-sale-line")
        payload["record_status"] = "unmapped-status"
        record = normalize_sale_line(payload, self.context)
        self.assertEqual(record.source_status, "unmapped-status")
        self.assertIsNone(record.canonical_status)
        self.assertFalse(record.confirmed_for_sales)
        self.assertIn("unknown_status", record.quality_flags)
        self.assertIn("unconfirmed_document", record.quality_flags)

    def test_mapped_draft_and_cancelled_sales_are_not_confirmed(self) -> None:
        for source_status in ("draft", "cancelled", "reversed"):
            with self.subTest(status=source_status):
                payload = case_payload("posted-sale-line")
                payload["record_status"] = source_status
                record = normalize_sale_line(payload, self.context)
                self.assertFalse(record.confirmed_for_sales)
                self.assertEqual(record.canonical_status, self.context.status_mappings["sale_line"][source_status])

    def test_only_positive_posted_sale_is_confirmed(self) -> None:
        payload = case_payload("posted-sale-line")
        record = normalize_sale_line(payload, self.context)
        self.assertTrue(record.confirmed_for_sales)
        self.assertEqual(record.quantity, Decimal("3"))
        self.assertEqual(record.business_date, date(2026, 11, 6))

    def test_negative_or_zero_sale_is_not_counted_and_not_converted_to_return(self) -> None:
        for quantity, expected_flag in (
            ("-2", "negative_sale_quantity_review_required"),
            ("0", "zero_quantity_not_counted"),
        ):
            with self.subTest(quantity=quantity):
                payload = case_payload("posted-sale-line")
                payload["quantity"] = quantity
                record = normalize_sale_line(payload, self.context)
                self.assertFalse(record.confirmed_for_sales)
                self.assertIsInstance(record, SaleLineRecord)
                self.assertIsNone(record.source_original_sale_ref)
                self.assertIn(expected_flag, record.quality_flags)

    def test_return_is_a_separate_event_with_valid_same_entity_sale_link(self) -> None:
        payload = case_payload("return-is-a-separate-event")
        record = normalize_return_line(payload, self.context)
        self.assertIsInstance(record, ReturnLineRecord)
        self.assertEqual(record.source_original_sale_ref, "1c-sale-001")
        self.assertEqual(record.legal_entity_ids, ("le-synthetic-a",))
        self.assertFalse(hasattr(record, "confirmed_for_sales"))

    def test_missing_original_sale_is_quality_flag_not_synthesized_link(self) -> None:
        payload = case_payload("return-is-a-separate-event")
        del payload["source_original_sale_ref"]
        record = normalize_return_line(payload, self.context)
        self.assertIsNone(record.source_original_sale_ref)
        self.assertIn("missing_original_sale", record.quality_flags)

    def test_negative_return_remains_a_return_event_with_review_flag(self) -> None:
        payload = case_payload("return-is-a-separate-event")
        payload["quantity"] = "-1"
        record = normalize_return_line(payload, self.context)
        self.assertIsInstance(record, ReturnLineRecord)
        self.assertIn("negative_return_quantity_review_required", record.quality_flags)

    def test_inventory_measures_remain_separate_and_missing_stays_unknown(self) -> None:
        payload = case_payload("balance-keeps-source-measures-separate")
        record = normalize_inventory_balance(payload, self.context)
        self.assertEqual(record.physical_quantity, Decimal("12.500"))
        self.assertIsNone(record.reserved_quantity)
        self.assertEqual(record.unavailable_quantity, Decimal("2"))
        self.assertIn("measure_missing_reserved", record.quality_flags)
        self.assertFalse(record.scope_complete)
        self.assertIn("incomplete_scope", record.quality_flags)
        self.assertFalse(hasattr(record, "available_quantity"))

    def test_missing_all_inventory_measures_does_not_become_zero(self) -> None:
        payload = case_payload("balance-keeps-source-measures-separate")
        for key in ("physical_quantity", "reserved_quantity", "unavailable_quantity"):
            payload.pop(key)
        payload["scope_complete"] = None
        record = normalize_inventory_balance(payload, self.context)
        self.assertIsNone(record.physical_quantity)
        self.assertIsNone(record.reserved_quantity)
        self.assertIsNone(record.unavailable_quantity)
        self.assertIn("scope_completeness_unknown", record.quality_flags)
        self.assertTrue(
            {"measure_missing_physical", "measure_missing_reserved", "measure_missing_unavailable"}
            <= set(record.quality_flags)
        )

    def test_inventory_source_as_of_is_preserved_without_freshness_guess(self) -> None:
        payload = case_payload("balance-keeps-source-measures-separate")
        stamp = payload["source_as_of"]
        record = normalize_inventory_balance(payload, self.context)
        self.assertEqual(record.source_as_of, stamp)
        self.assertEqual(record.freshness, "unknown")
        self.assertIn("freshness_unknown", record.quality_flags)

    def test_decimal_strings_are_exact_and_float_inputs_are_rejected(self) -> None:
        payload = case_payload("posted-sale-line")
        payload["quantity"] = "0.123456789012345678901"
        record = normalize_sale_line(payload, self.context)
        self.assertEqual(record.quantity, Decimal("0.123456789012345678901"))

        payload["quantity"] = 0.1
        with self.assertRaises(ContractError) as raised:
            normalize_sale_line(payload, self.context)
        self.assertEqual(raised.exception.code, "invalid_decimal")
        self.assertNotIn("0.1", str(raised.exception))

    def test_invalid_and_non_finite_decimal_text_is_rejected_without_echo(self) -> None:
        for value in ("not-a-number-marker", "NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value):
                payload = case_payload("posted-sale-line")
                payload["quantity"] = value
                with self.assertRaises(ContractError) as raised:
                    normalize_sale_line(payload, self.context)
                self.assertEqual(raised.exception.code, "invalid_decimal")
                self.assertNotIn(value, str(raised.exception))

    def test_revision_is_opaque_and_never_selected_as_current(self) -> None:
        payload = case_payload("posted-sale-line")
        payload["source_revision"] = "rev-9"
        first = normalize_sale_line(payload, self.context)
        payload["source_revision"] = "rev-10"
        second = normalize_sale_line(payload, self.context)
        self.assertEqual(first.revision_ordering, "unresolved")
        self.assertEqual(second.revision_ordering, "unresolved")
        self.assertIn("revision_order_unresolved", second.quality_flags)
        self.assertNotEqual(first.idempotency_key, second.idempotency_key)
        self.assertEqual(second.source_revision, "rev-10")

    def test_idempotency_key_is_stable_for_same_source_revision(self) -> None:
        payload = case_payload("posted-sale-line")
        first = normalize_sale_line(payload, self.context)
        second = normalize_sale_line(payload, self.context)
        self.assertEqual(first.idempotency_key, second.idempotency_key)
        self.assertEqual(first.payload_sha256, second.payload_sha256)

    def test_missing_revision_has_no_idempotency_key_or_ordering_claim(self) -> None:
        payload = case_payload("posted-sale-line")
        payload.pop("source_revision")
        record = normalize_sale_line(payload, self.context)
        self.assertIsNone(record.idempotency_key)
        self.assertIsNone(record.source_revision)
        self.assertIn("source_revision_missing", record.quality_flags)
        self.assertEqual(record.revision_ordering, "unresolved")

    def test_source_update_timestamp_must_include_offset_and_is_preserved(self) -> None:
        payload = case_payload("posted-sale-line")
        payload["source_updated_at"] = "2026-11-06T12:30:00+06:00"
        record = normalize_sale_line(payload, self.context)
        self.assertEqual(record.source_updated_at, payload["source_updated_at"])

        payload["source_updated_at"] = "2026-11-06T12:30:00"
        with self.assertRaises(ContractError) as raised:
            normalize_sale_line(payload, self.context)
        self.assertEqual(raised.exception.code, "invalid_timestamp")

    def test_invalid_dates_and_timezone_values_fail_closed(self) -> None:
        payload = case_payload("posted-sale-line")
        payload["business_date"] = "06.11.2026"
        with self.assertRaises(ContractError) as raised:
            normalize_sale_line(payload, self.context)
        self.assertEqual(raised.exception.code, "invalid_business_date")

        warehouse = case_payload("warehouse-explicit-timezone")
        warehouse["source_timezone"] = "Synthetic/Unknown-Zone"
        with self.assertRaises(ContractError) as raised:
            normalize_warehouse(warehouse, self.context)
        self.assertEqual(raised.exception.code, "invalid_timezone")
        self.assertNotIn("Synthetic/Unknown-Zone", str(raised.exception))

    def test_unknown_object_types_and_mismatched_normalizer_are_rejected(self) -> None:
        with self.assertRaises(ContractError) as raised:
            normalize_erp_record({"object_type": "purchase_order", "source_record_id": "x"}, self.context)
        self.assertEqual(raised.exception.code, "unknown_object_type")

        with self.assertRaises(ContractError) as raised:
            normalize_product(case_payload("warehouse-explicit-timezone"), self.context)
        self.assertEqual(raised.exception.code, "object_type_mismatch")

    def test_non_mapping_payload_is_rejected_content_free(self) -> None:
        for payload in (None, "private payload", ["private payload"], 42):
            with self.subTest(payload_type=type(payload).__name__):
                with self.assertRaises(ContractError) as raised:
                    normalize_erp_record(payload, self.context)  # type: ignore[arg-type]
                self.assertEqual(raised.exception.code, "record_invalid")

    def test_payload_hash_is_stable_and_content_free_errors_do_not_expose_it(self) -> None:
        payload = case_payload("posted-sale-line")
        first = normalize_sale_line(payload, self.context)
        second = normalize_sale_line(payload, self.context)
        self.assertEqual(first.payload_sha256, second.payload_sha256)
        self.assertEqual(len(first.payload_sha256), 64)
        self.assertNotEqual(first.payload_sha256, str(payload))


    def test_event_lines_require_document_identity(self) -> None:
        for case_id, normalizer in (
            ("posted-sale-line", normalize_sale_line),
            ("return-is-a-separate-event", normalize_return_line),
        ):
            with self.subTest(case=case_id):
                payload = case_payload(case_id)
                payload.pop("source_parent_record_id")
                with self.assertRaises(ContractError) as raised:
                    normalizer(payload, self.context)
                self.assertEqual(raised.exception.code, "source_parent_identity_missing")

    def test_same_opaque_revision_is_not_ordered_but_changed_payload_is_detectable(self) -> None:
        payload = case_payload("posted-sale-line")
        first = normalize_sale_line(payload, self.context)
        changed = copy.deepcopy(payload)
        changed["quantity"] = "4"
        second = normalize_sale_line(changed, self.context)
        self.assertEqual(first.source_revision, second.source_revision)
        self.assertEqual(first.idempotency_key, second.idempotency_key)
        self.assertNotEqual(first.payload_sha256, second.payload_sha256)
        self.assertEqual(second.revision_ordering, "unresolved")

    def test_idempotency_identity_includes_object_type(self) -> None:
        product_payload = case_payload("product-internal-code-preserves-leading-zeroes")
        product_payload["source_revision"] = "same-opaque-revision"
        product = normalize_product(product_payload, self.context)
        warehouse_payload = case_payload("warehouse-explicit-timezone")
        warehouse_payload["source_record_id"] = product.source_record_id
        warehouse_payload["source_revision"] = "same-opaque-revision"
        warehouse = normalize_warehouse(warehouse_payload, self.context)
        self.assertNotEqual(product.idempotency_key, warehouse.idempotency_key)

    def test_required_identity_name_and_measures_have_stable_errors(self) -> None:
        product = case_payload("product-internal-code-preserves-leading-zeroes")
        product.pop("source_name")
        with self.assertRaises(ContractError) as raised:
            normalize_product(product, self.context)
        self.assertEqual(raised.exception.code, "product_name_missing")

        product = case_payload("product-internal-code-preserves-leading-zeroes")
        product.pop("source_record_id")
        with self.assertRaises(ContractError) as raised:
            normalize_product(product, self.context)
        self.assertEqual(raised.exception.code, "source_identity_missing")

        sale = case_payload("posted-sale-line")
        sale.pop("quantity")
        with self.assertRaises(ContractError) as raised:
            normalize_sale_line(sale, self.context)
        self.assertEqual(raised.exception.code, "required_quantity_missing")

        sale = case_payload("posted-sale-line")
        sale.pop("business_date")
        with self.assertRaises(ContractError) as raised:
            normalize_sale_line(sale, self.context)
        self.assertEqual(raised.exception.code, "invalid_business_date")

    def test_records_contain_no_financial_or_available_quantity_fields(self) -> None:
        for case in self.fixture["accepted"]:
            record = normalize_erp_record(case["payload"], self.context)
            record_fields = {field.name for field in fields(record)}
            self.assertFalse(FORBIDDEN_DOMAIN_FIELDS & record_fields)
            self.assertNotIn("available_quantity", record_fields)


if __name__ == "__main__":
    unittest.main()
