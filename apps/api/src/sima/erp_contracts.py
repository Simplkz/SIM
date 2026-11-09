"""Pure, provider-neutral normalization for the approved SIMA ERP read contract.

This module has no database, API, I/O, synchronization, or 1C dependencies.
Callers must supply a trusted tenant/source binding and explicit source mappings.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Literal, TypeAlias, TypeVar
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


ObjectType: TypeAlias = Literal[
    "product", "warehouse", "inventory_balance", "sale_line", "return_line"
]
CanonicalStatus: TypeAlias = str


class ContractError(ValueError):
    """A content-free rejection with a stable machine-readable code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class ContractContext:
    """Trusted tenant and explicit source mappings supplied by the caller."""

    tenant_id: str
    source_instance_id: str
    legal_entities: Mapping[str, str]
    product_entity_scopes: Mapping[str, frozenset[str]]
    warehouse_entity_scopes: Mapping[str, frozenset[str]]
    sale_entity_scopes: Mapping[str, str]
    units: Mapping[str, str]
    status_mappings: Mapping[str, Mapping[str, CanonicalStatus]]


@dataclass(frozen=True)
class RecordEnvelope:
    tenant_id: str
    source_instance_id: str
    object_type: ObjectType
    source_record_id: str
    source_parent_record_id: str | None
    source_revision: str | None
    source_updated_at: str | None
    source_as_of: str | None
    source_legal_entity_ref: str | None
    legal_entity_ids: tuple[str, ...]
    source_product_ref: str | None
    source_warehouse_ref: str | None
    source_original_sale_ref: str | None
    source_unit_code: str | None
    canonical_unit_code: str | None
    idempotency_key: str | None
    revision_ordering: Literal["unresolved"]
    freshness: Literal["unknown"]
    quality_flags: tuple[str, ...]
    payload_sha256: str


@dataclass(frozen=True)
class ProductRecord(RecordEnvelope):
    source_code: str | None
    source_name: str
    source_category: str | None
    source_status: str | None
    canonical_status: CanonicalStatus | None


@dataclass(frozen=True)
class WarehouseRecord(RecordEnvelope):
    source_code: str
    source_name: str
    source_timezone: str | None


@dataclass(frozen=True)
class InventoryBalanceRecord(RecordEnvelope):
    physical_quantity: Decimal | None
    reserved_quantity: Decimal | None
    unavailable_quantity: Decimal | None
    scope_complete: bool | None


@dataclass(frozen=True)
class SaleLineRecord(RecordEnvelope):
    source_status: str | None
    canonical_status: CanonicalStatus | None
    business_date: date
    quantity: Decimal

    @property
    def confirmed_for_sales(self) -> bool:
        return self.canonical_status == "posted" and self.quantity > 0


@dataclass(frozen=True)
class ReturnLineRecord(RecordEnvelope):
    source_status: str | None
    canonical_status: CanonicalStatus | None
    business_date: date
    quantity: Decimal


NormalizedRecord: TypeAlias = (
    ProductRecord
    | WarehouseRecord
    | InventoryBalanceRecord
    | SaleLineRecord
    | ReturnLineRecord
)


_SCOPE_FIELDS = frozenset(
    {
        "tenant_id",
        "source_instance_id",
        "legal_entity_id",
        "legal_entity_ids",
        "sima_record_id",
        "sima_product_id",
        "sima_warehouse_id",
        "product_id",
        "warehouse_id",
        "original_sale_id",
    }
)
_COMMON_FIELDS = frozenset(
    {
        "object_type",
        "source_record_id",
        "source_parent_record_id",
        "source_revision",
        "source_updated_at",
    }
)
_ALLOWED_FIELDS: dict[str, frozenset[str]] = {
    "product": _COMMON_FIELDS
    | {
        "source_code",
        "source_name",
        "source_category",
        "source_status",
        "source_unit_code",
    },
    "warehouse": _COMMON_FIELDS
    | {"source_code", "source_name", "source_timezone"},
    "inventory_balance": _COMMON_FIELDS
    | {
        "source_as_of",
        "source_legal_entity_ref",
        "source_product_ref",
        "source_warehouse_ref",
        "source_unit_code",
        "physical_quantity",
        "reserved_quantity",
        "unavailable_quantity",
        "scope_complete",
    },
    "sale_line": _COMMON_FIELDS
    | {
        "source_legal_entity_ref",
        "source_product_ref",
        "source_warehouse_ref",
        "source_unit_code",
        "record_status",
        "business_date",
        "quantity",
    },
    "return_line": _COMMON_FIELDS
    | {
        "source_legal_entity_ref",
        "source_product_ref",
        "source_warehouse_ref",
        "source_original_sale_ref",
        "source_unit_code",
        "record_status",
        "business_date",
        "quantity",
    },
}
_TYPE_NAMES = frozenset(_ALLOWED_FIELDS)
TRecord = TypeVar("TRecord", bound=RecordEnvelope)


def _text(value: object, missing_code: str, invalid_code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractError(missing_code if value is None else invalid_code)
    return value


def _optional_text(
    value: object, invalid_code: str = "invalid_text"
) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ContractError(invalid_code)
    return value


def _validate_timestamp(value: object, required: bool = False) -> str | None:
    if value is None:
        if required:
            raise ContractError("required_timestamp_missing")
        return None
    if not isinstance(value, str):
        raise ContractError("invalid_timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ContractError("invalid_timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ContractError("invalid_timestamp")
    return value


def _validate_date(value: object) -> date:
    if not isinstance(value, str):
        raise ContractError("invalid_business_date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ContractError("invalid_business_date") from None
    if parsed.isoformat() != value:
        raise ContractError("invalid_business_date")
    return parsed


def _decimal(value: object, required: bool) -> Decimal | None:
    if value is None:
        if required:
            raise ContractError("required_quantity_missing")
        return None
    if not isinstance(value, str):
        raise ContractError("invalid_decimal")
    try:
        parsed = Decimal(value)
    except InvalidOperation:
        raise ContractError("invalid_decimal") from None
    if not parsed.is_finite():
        raise ContractError("invalid_decimal")
    return parsed


def _canonical(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, tuple):
        return [_canonical(item) for item in value]
    if isinstance(value, list):
        return [_canonical(item) for item in value]
    if isinstance(value, Mapping):
        return {str(key): _canonical(value[key]) for key in sorted(value)}
    return value


def _seal(record: TRecord) -> TRecord:
    values = asdict(record)
    values["payload_sha256"] = ""
    canonical_json = json.dumps(
        _canonical(values), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    digest = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
    return replace(record, payload_sha256=digest)


def _idempotency_key(
    tenant_id: str,
    source_instance_id: str,
    object_type: str,
    source_record_id: str,
    revision: str | None,
) -> str | None:
    if revision is None:
        return None
    identity = [
        tenant_id,
        source_instance_id,
        object_type,
        source_record_id,
        revision,
    ]
    serialized = json.dumps(identity, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _source_scope(
    mapping: Mapping[str, str],
    source_reference: object,
    missing_code: str,
) -> tuple[str, str]:
    source_ref = _text(source_reference, missing_code, "invalid_source_reference")
    mapped = mapping.get(source_ref)
    if mapped is None:
        raise ContractError("legal_entity_mapping_unresolved")
    return source_ref, mapped


def _mapped_unit(
    source_unit: str | None,
    mappings: Mapping[str, str],
    quality: set[str],
) -> str | None:
    if source_unit is None:
        quality.add("unknown_unit")
        return None
    mapped = mappings.get(source_unit)
    if not isinstance(mapped, str) or not mapped.strip():
        quality.add("unknown_unit")
        return None
    return mapped


def _status(
    object_type: str,
    source_status: str | None,
    context: ContractContext,
    quality: set[str],
) -> CanonicalStatus | None:
    if source_status is None:
        quality.add("unknown_status")
        return None
    mapped = context.status_mappings.get(object_type, {}).get(source_status)
    if not isinstance(mapped, str) or not mapped.strip():
        quality.add("unknown_status")
        return None
    return mapped


def _common(
    payload: Mapping[str, Any],
    context: ContractContext,
    object_type: ObjectType,
    quality: set[str],
    *,
    legal_entity_ids: tuple[str, ...] = (),
    source_legal_entity_ref: str | None = None,
    source_product_ref: str | None = None,
    source_warehouse_ref: str | None = None,
    source_original_sale_ref: str | None = None,
    source_unit_code: str | None = None,
    canonical_unit_code: str | None = None,
    source_as_of: str | None = None,
) -> dict[str, Any]:
    tenant = _text(context.tenant_id, "trusted_tenant_missing", "trusted_tenant_invalid")
    source = _text(
        context.source_instance_id,
        "trusted_source_instance_missing",
        "trusted_source_instance_invalid",
    )
    record_id = _text(
        payload.get("source_record_id"),
        "source_identity_missing",
        "source_identity_invalid",
    )
    parent = _optional_text(payload.get("source_parent_record_id"))
    revision = _optional_text(payload.get("source_revision"))
    updated_at = _validate_timestamp(payload.get("source_updated_at"))
    if revision is None:
        quality.add("source_revision_missing")
    quality.add("revision_order_unresolved")
    quality.add("freshness_unknown")
    flags = tuple(sorted(quality))
    return {
        "tenant_id": tenant,
        "source_instance_id": source,
        "object_type": object_type,
        "source_record_id": record_id,
        "source_parent_record_id": parent,
        "source_revision": revision,
        "source_updated_at": updated_at,
        "source_as_of": source_as_of,
        "source_legal_entity_ref": source_legal_entity_ref,
        "legal_entity_ids": legal_entity_ids,
        "source_product_ref": source_product_ref,
        "source_warehouse_ref": source_warehouse_ref,
        "source_original_sale_ref": source_original_sale_ref,
        "source_unit_code": source_unit_code,
        "canonical_unit_code": canonical_unit_code,
        "idempotency_key": _idempotency_key(
            tenant, source, object_type, record_id, revision
        ),
        "revision_ordering": "unresolved",
        "freshness": "unknown",
        "quality_flags": flags,
        "payload_sha256": "",
    }


def _product_scopes(source_id: str, context: ContractContext, quality: set[str]) -> tuple[str, ...]:
    scopes = context.product_entity_scopes.get(source_id)
    if not scopes:
        quality.add("legal_entity_scope_unresolved")
        return ()
    known_entities = frozenset(context.legal_entities.values())
    if not scopes.issubset(known_entities):
        raise ContractError("legal_entity_mapping_unresolved")
    return tuple(sorted(scopes))


def _warehouse_scopes(
    source_id: str, context: ContractContext, quality: set[str]
) -> tuple[str, ...]:
    scopes = context.warehouse_entity_scopes.get(source_id)
    if not scopes:
        quality.add("legal_entity_scope_unresolved")
        return ()
    known_entities = frozenset(context.legal_entities.values())
    if not scopes.issubset(known_entities):
        raise ContractError("legal_entity_mapping_unresolved")
    return tuple(sorted(scopes))


def _transaction_scope(
    payload: Mapping[str, Any],
    context: ContractContext,
    object_type: str,
) -> tuple[str, str, str, str, str]:
    entity_ref, entity_id = _source_scope(
        context.legal_entities,
        payload.get("source_legal_entity_ref"),
        "legal_entity_reference_missing",
    )
    product_ref = _text(
        payload.get("source_product_ref"),
        "product_reference_missing",
        "invalid_source_reference",
    )
    warehouse_ref = _text(
        payload.get("source_warehouse_ref"),
        "warehouse_reference_missing",
        "invalid_source_reference",
    )
    product_scopes = context.product_entity_scopes.get(product_ref)
    warehouse_scopes = context.warehouse_entity_scopes.get(warehouse_ref)
    if product_scopes is None or entity_id not in product_scopes:
        raise ContractError("source_reference_unresolved")
    if warehouse_scopes is None or entity_id not in warehouse_scopes:
        raise ContractError("source_reference_unresolved")
    original_sale_ref = ""
    if object_type == "return_line":
        raw_sale_ref = payload.get("source_original_sale_ref")
        if raw_sale_ref is not None:
            original_sale_ref = _text(
                raw_sale_ref,
                "original_sale_reference_invalid",
                "original_sale_reference_invalid",
            )
            if context.sale_entity_scopes.get(original_sale_ref) != entity_id:
                raise ContractError("original_sale_reference_unresolved")
    return entity_ref, entity_id, product_ref, warehouse_ref, original_sale_ref


def normalize_product(
    payload: Mapping[str, Any], context: ContractContext
) -> ProductRecord:
    return _normalize_expected(payload, context, "product")  # type: ignore[return-value]


def normalize_warehouse(
    payload: Mapping[str, Any], context: ContractContext
) -> WarehouseRecord:
    return _normalize_expected(payload, context, "warehouse")  # type: ignore[return-value]


def normalize_inventory_balance(
    payload: Mapping[str, Any], context: ContractContext
) -> InventoryBalanceRecord:
    return _normalize_expected(payload, context, "inventory_balance")  # type: ignore[return-value]


def normalize_sale_line(
    payload: Mapping[str, Any], context: ContractContext
) -> SaleLineRecord:
    return _normalize_expected(payload, context, "sale_line")  # type: ignore[return-value]


def normalize_return_line(
    payload: Mapping[str, Any], context: ContractContext
) -> ReturnLineRecord:
    return _normalize_expected(payload, context, "return_line")  # type: ignore[return-value]


def normalize_erp_record(
    payload: Mapping[str, Any], context: ContractContext
) -> NormalizedRecord:
    """Normalize one canonical record. No I/O, persistence, or version selection."""
    if not isinstance(payload, Mapping):
        raise ContractError("record_invalid")
    raw_type = payload.get("object_type")
    if not isinstance(raw_type, str) or raw_type not in _TYPE_NAMES:
        raise ContractError("unknown_object_type")
    return _normalize_expected(payload, context, raw_type)  # type: ignore[arg-type,return-value]


def _normalize_expected(
    payload: Mapping[str, Any], context: ContractContext, expected_type: str
) -> NormalizedRecord:
    if not isinstance(payload, Mapping):
        raise ContractError("record_invalid")
    if _SCOPE_FIELDS.intersection(payload.keys()):
        raise ContractError("payload_scope_forbidden")
    raw_type = payload.get("object_type")
    if not isinstance(raw_type, str) or raw_type not in _TYPE_NAMES:
        raise ContractError("unknown_object_type")
    if raw_type != expected_type:
        raise ContractError("object_type_mismatch")
    allowed = _ALLOWED_FIELDS[expected_type]
    if not payload.keys() <= allowed:
        raise ContractError("field_not_allowed")

    quality: set[str] = set()
    source_id = _text(
        payload.get("source_record_id"),
        "source_identity_missing",
        "source_identity_invalid",
    )

    if expected_type == "product":
        name = _text(payload.get("source_name"), "product_name_missing", "product_name_invalid")
        code = _optional_text(payload.get("source_code"))
        if code is None:
            quality.add("source_code_missing")
        source_unit = _optional_text(payload.get("source_unit_code"))
        canonical_unit = _mapped_unit(source_unit, context.units, quality)
        scopes = _product_scopes(source_id, context, quality)
        source_status = _optional_text(payload.get("source_status"))
        canonical_status = _status("product", source_status, context, quality)
        base = _common(
            payload,
            context,
            "product",
            quality,
            legal_entity_ids=scopes,
            source_unit_code=source_unit,
            canonical_unit_code=canonical_unit,
        )
        return _seal(
            ProductRecord(
                **base,
                source_code=code,
                source_name=name,
                source_category=_optional_text(payload.get("source_category")),
                source_status=source_status,
                canonical_status=canonical_status,
            )
        )

    if expected_type == "warehouse":
        name = _text(payload.get("source_name"), "warehouse_name_missing", "warehouse_name_invalid")
        code = _text(payload.get("source_code"), "warehouse_code_missing", "warehouse_code_invalid")
        timezone_value = _optional_text(
            payload.get("source_timezone"), "invalid_timezone"
        )
        if timezone_value is None:
            quality.add("warehouse_timezone_unknown")
        else:
            try:
                ZoneInfo(timezone_value)
            except (ZoneInfoNotFoundError, ValueError):
                raise ContractError("invalid_timezone") from None
        scopes = _warehouse_scopes(source_id, context, quality)
        base = _common(payload, context, "warehouse", quality, legal_entity_ids=scopes)
        return _seal(
            WarehouseRecord(
                **base,
                source_code=code,
                source_name=name,
                source_timezone=timezone_value,
            )
        )

    entity_ref, entity_id, product_ref, warehouse_ref, original_sale_ref = _transaction_scope(
        payload, context, expected_type
    )
    source_unit = _optional_text(payload.get("source_unit_code"))
    canonical_unit = _mapped_unit(source_unit, context.units, quality)
    legal_entity_ids = (entity_id,)

    if expected_type == "return_line" and not original_sale_ref:
        quality.add("missing_original_sale")

    if expected_type == "inventory_balance":
        source_as_of = _validate_timestamp(payload.get("source_as_of"), required=True)
        assert source_as_of is not None
        if "scope_complete" not in payload or payload.get("scope_complete") is None:
            scope_complete = None
            quality.add("scope_completeness_unknown")
        elif isinstance(payload.get("scope_complete"), bool):
            scope_complete = payload["scope_complete"]
            if not scope_complete:
                quality.add("incomplete_scope")
        else:
            raise ContractError("invalid_scope_completeness")
        measures: dict[str, Decimal | None] = {}
        for field in (
            "physical_quantity",
            "reserved_quantity",
            "unavailable_quantity",
        ):
            if field not in payload or payload[field] is None:
                measures[field] = None
                quality.add(f"measure_missing_{field.removesuffix('_quantity')}")
            else:
                measures[field] = _decimal(payload[field], required=False)
        base = _common(
            payload,
            context,
            "inventory_balance",
            quality,
            legal_entity_ids=legal_entity_ids,
            source_legal_entity_ref=entity_ref,
            source_product_ref=product_ref,
            source_warehouse_ref=warehouse_ref,
            source_unit_code=source_unit,
            canonical_unit_code=canonical_unit,
            source_as_of=source_as_of,
        )
        return _seal(
            InventoryBalanceRecord(
                **base,
                physical_quantity=measures["physical_quantity"],
                reserved_quantity=measures["reserved_quantity"],
                unavailable_quantity=measures["unavailable_quantity"],
                scope_complete=scope_complete,
            )
        )

    if expected_type in {"sale_line", "return_line"}:
        _text(
            payload.get("source_parent_record_id"),
            "source_parent_identity_missing",
            "source_parent_identity_invalid",
        )
        business_date = _validate_date(payload.get("business_date"))
        quantity = _decimal(payload.get("quantity"), required=True)
        assert quantity is not None
        source_status = _optional_text(payload.get("record_status"))
        canonical_status = _status(expected_type, source_status, context, quality)
        if canonical_status != "posted":
            quality.add("unconfirmed_document")
        if quantity < 0:
            quality.add(
                "negative_sale_quantity_review_required"
                if expected_type == "sale_line"
                else "negative_return_quantity_review_required"
            )
        elif quantity == 0:
            quality.add("zero_quantity_not_counted")
        base = _common(
            payload,
            context,
            expected_type,  # type: ignore[arg-type]
            quality,
            legal_entity_ids=legal_entity_ids,
            source_legal_entity_ref=entity_ref,
            source_product_ref=product_ref,
            source_warehouse_ref=warehouse_ref,
            source_original_sale_ref=original_sale_ref or None,
            source_unit_code=source_unit,
            canonical_unit_code=canonical_unit,
        )
        if expected_type == "sale_line":
            return _seal(
                SaleLineRecord(
                    **base,
                    source_status=source_status,
                    canonical_status=canonical_status,
                    business_date=business_date,
                    quantity=quantity,
                )
            )
        return _seal(
            ReturnLineRecord(
                **base,
                source_status=source_status,
                canonical_status=canonical_status,
                business_date=business_date,
                quantity=quantity,
            )
        )

    raise ContractError("unknown_object_type")
