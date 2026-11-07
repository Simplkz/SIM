"""Pure contracts for a future manual-mapping confirmation flow.

No authorization, persistence, API, or side effect is implemented here. Trusted
preview, current-state, receipt, and attribution values must be supplied by a
future server boundary; this module does not establish their trust.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sima.source_mappings import ManualProductMapping, SourceProductRef


class ConfirmationContractError(ValueError):
    """Stable content-free contract rejection."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class MappingPreview:
    mapping: ManualProductMapping
    history_version: str
    fingerprint: str


@dataclass(frozen=True)
class TrustedAuditContext:
    """Placeholder for server-derived attribution; not an auth/session object."""

    actor_ref: str
    occurred_at: str


@dataclass(frozen=True)
class ConfirmationIntent:
    """Validated intent only; it does not create or persist a mapping."""

    command_id: str
    payload_digest: str
    mapping: ManualProductMapping
    actor_ref: str
    occurred_at: str


@dataclass(frozen=True)
class CommandReceipt:
    """Synthetic prior-outcome evidence passed to pure retry validation."""

    command_id: str
    payload_digest: str
    outcome_id: str


@dataclass(frozen=True)
class ConfirmationEvaluation:
    status: Literal["ready", "replayed"]
    intent: ConfirmationIntent | None
    prior_outcome_id: str | None


def _required_text(value: object, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfirmationContractError(code)
    return value


def _ref_data(ref: SourceProductRef) -> dict[str, object]:
    return {
        "tenant_id": ref.tenant_id,
        "source_instance_id": ref.source_instance_id,
        "source_record_id": ref.source_record_id,
        "source_revision": ref.source_revision,
        "legal_entity_ids": sorted(ref.legal_entity_ids),
    }


def _mapping_data(mapping: ManualProductMapping) -> dict[str, object]:
    return {
        "mapping_id": mapping.mapping_id,
        "tenant_id": mapping.tenant_id,
        "canonical_product_id": mapping.canonical_product_id,
        "left": _ref_data(mapping.left),
        "right": _ref_data(mapping.right),
        "canonical_legal_entity_ids": sorted(mapping.canonical_legal_entity_ids),
    }


def _fingerprint(mapping: ManualProductMapping, history_version: str) -> str:
    material = json.dumps(
        {"mapping": _mapping_data(mapping), "history_version": history_version},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def create_preview(
    mapping: ManualProductMapping, *, history_version: str
) -> MappingPreview:
    """Create deterministic preview evidence from trusted normalized state."""
    _required_text(history_version, "history_version_invalid")
    if (
        not mapping.mapping_id.strip()
        or not mapping.tenant_id.strip()
        or not mapping.canonical_product_id.strip()
        or mapping.tenant_id != mapping.left.tenant_id
        or mapping.tenant_id != mapping.right.tenant_id
        or mapping.left.source_instance_id == mapping.right.source_instance_id
        or not mapping.canonical_legal_entity_ids
    ):
        raise ConfirmationContractError("mapping_preview_invalid")
    return MappingPreview(
        mapping=mapping,
        history_version=history_version,
        fingerprint=_fingerprint(mapping, history_version),
    )


def _payload_digest(
    command_id: str, preview_fingerprint: str, expected_history_version: str
) -> str:
    material = json.dumps(
        {
            "command_id": command_id,
            "preview_fingerprint": preview_fingerprint,
            "expected_history_version": expected_history_version,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def _validate_trusted_audit(context: TrustedAuditContext | None) -> TrustedAuditContext:
    if not isinstance(context, TrustedAuditContext):
        raise ConfirmationContractError("trusted_audit_context_missing")
    _required_text(context.actor_ref, "trusted_actor_missing")
    if not isinstance(context.occurred_at, str):
        raise ConfirmationContractError("trusted_timestamp_invalid")
    try:
        parsed = datetime.fromisoformat(context.occurred_at.replace("Z", "+00:00"))
    except ValueError:
        raise ConfirmationContractError("trusted_timestamp_invalid") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ConfirmationContractError("trusted_timestamp_invalid")
    return context


def evaluate_confirmation(
    payload: Mapping[str, object],
    *,
    preview: MappingPreview,
    current_history_version: str,
    active_mappings: tuple[ManualProductMapping, ...],
    prior_receipts: tuple[CommandReceipt, ...],
    trusted_audit: TrustedAuditContext | None,
) -> ConfirmationEvaluation:
    """Validate a confirmation attempt without changing mappings or receipts."""
    if not isinstance(payload, Mapping):
        raise ConfirmationContractError("confirmation_payload_invalid")
    allowed = {"command_id", "preview_fingerprint", "expected_history_version"}
    if any(not isinstance(key, str) or key not in allowed for key in payload):
        raise ConfirmationContractError("confirmation_payload_field_forbidden")
    if set(payload) != allowed:
        raise ConfirmationContractError("confirmation_payload_incomplete")

    command_id = _required_text(payload["command_id"], "command_id_invalid")
    preview_fingerprint = _required_text(
        payload["preview_fingerprint"], "preview_fingerprint_missing"
    )
    expected_history_version = _required_text(
        payload["expected_history_version"], "history_version_missing"
    )
    digest = _payload_digest(
        command_id, preview_fingerprint, expected_history_version
    )

    matches = [receipt for receipt in prior_receipts if receipt.command_id == command_id]
    if len(matches) > 1:
        raise ConfirmationContractError("receipt_history_invalid")
    if matches:
        receipt = matches[0]
        if receipt.payload_digest != digest:
            raise ConfirmationContractError("command_id_reused_with_different_payload")
        _required_text(receipt.outcome_id, "receipt_history_invalid")
        return ConfirmationEvaluation(
            status="replayed", intent=None, prior_outcome_id=receipt.outcome_id
        )

    if (
        preview_fingerprint != preview.fingerprint
        or expected_history_version != preview.history_version
        or current_history_version != preview.history_version
        or preview.fingerprint != _fingerprint(preview.mapping, preview.history_version)
    ):
        raise ConfirmationContractError("stale_preview")

    candidate_ids = {
        (
            preview.mapping.tenant_id,
            preview.mapping.left.source_instance_id,
            preview.mapping.left.source_record_id,
        ),
        (
            preview.mapping.tenant_id,
            preview.mapping.right.source_instance_id,
            preview.mapping.right.source_record_id,
        ),
    }
    for active in active_mappings:
        active_ids = {
            (active.tenant_id, active.left.source_instance_id, active.left.source_record_id),
            (active.tenant_id, active.right.source_instance_id, active.right.source_record_id),
        }
        if candidate_ids & active_ids:
            raise ConfirmationContractError("active_mapping_conflict")

    attribution = _validate_trusted_audit(trusted_audit)
    return ConfirmationEvaluation(
        status="ready",
        intent=ConfirmationIntent(
            command_id=command_id,
            payload_digest=digest,
            mapping=preview.mapping,
            actor_ref=attribution.actor_ref,
            occurred_at=attribution.occurred_at,
        ),
        prior_outcome_id=None,
    )
