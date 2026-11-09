"""Pure, synthetic-only manual links between separately normalized ERP products.

This module stores no data and performs no I/O. Callers must provide trusted tenant,
source-instance, legal-entity alias context, actor identity, and timestamps.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal


class MappingContractError(ValueError):
    """Content-free mapping rejection with a stable code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class SourceProductRef:
    """Immutable source identity snapshot; revisions are evidence, not identity."""

    tenant_id: str
    source_instance_id: str
    source_record_id: str
    source_revision: str | None
    legal_entity_ids: frozenset[str]


@dataclass(frozen=True)
class ManualProductMapping:
    """Explicit operator-selected link; both source records remain intact."""

    mapping_id: str
    tenant_id: str
    canonical_product_id: str
    left: SourceProductRef
    right: SourceProductRef
    canonical_legal_entity_ids: frozenset[str]


@dataclass(frozen=True)
class MappingEvent:
    """Append-only in-memory event used to test link and correction semantics."""

    event_id: str
    action: Literal["linked", "revoked"]
    occurred_at: str
    actor_ref: str
    mapping: ManualProductMapping
    reason_code: str | None


def _required_text(value: object, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise MappingContractError(code)
    return value


def _validate_source(ref: SourceProductRef) -> None:
    if not isinstance(ref, SourceProductRef):
        raise MappingContractError("source_reference_invalid")
    _required_text(ref.tenant_id, "tenant_missing")
    _required_text(ref.source_instance_id, "source_instance_missing")
    _required_text(ref.source_record_id, "source_record_missing")
    if ref.source_revision is not None:
        _required_text(ref.source_revision, "source_revision_invalid")
    if not ref.legal_entity_ids or any(
        not isinstance(item, str) or not item.strip() for item in ref.legal_entity_ids
    ):
        raise MappingContractError("source_legal_entity_scope_missing")


def _source_identity(ref: SourceProductRef) -> tuple[str, str, str]:
    # Revision deliberately excluded: a revision is retained as link evidence,
    # while the source record itself remains the identity across revisions.
    return (ref.tenant_id, ref.source_instance_id, ref.source_record_id)


def _canonical_scope(
    ref: SourceProductRef,
    aliases: Mapping[tuple[str, str], str],
) -> frozenset[str]:
    mapped: set[str] = set()
    for legal_entity_id in ref.legal_entity_ids:
        canonical = aliases.get((ref.source_instance_id, legal_entity_id))
        if not isinstance(canonical, str) or not canonical.strip():
            raise MappingContractError("legal_entity_mapping_missing")
        mapped.add(canonical)
    return frozenset(mapped)


def _validate_event_metadata(event_id: str, occurred_at: str, actor_ref: str) -> None:
    _required_text(event_id, "event_id_invalid")
    _required_text(actor_ref, "actor_ref_invalid")
    if not isinstance(occurred_at, str):
        raise MappingContractError("event_timestamp_invalid")
    try:
        parsed = datetime.fromisoformat(occurred_at.replace("Z", "+00:00"))
    except ValueError:
        raise MappingContractError("event_timestamp_invalid") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise MappingContractError("event_timestamp_invalid")


def _replay(
    history: tuple[MappingEvent, ...],
) -> tuple[dict[str, ManualProductMapping], set[str], set[str]]:
    if not isinstance(history, tuple):
        raise MappingContractError("history_invalid")
    known: dict[str, ManualProductMapping] = {}
    active: dict[str, ManualProductMapping] = {}
    event_ids: set[str] = set()
    for event in history:
        if not isinstance(event, MappingEvent):
            raise MappingContractError("history_invalid")
        if event.event_id in event_ids:
            raise MappingContractError("event_id_conflict")
        event_ids.add(event.event_id)
        mapping = event.mapping
        if not isinstance(mapping, ManualProductMapping):
            raise MappingContractError("history_invalid")
        if event.action == "linked":
            if event.reason_code is not None or mapping.mapping_id in known:
                raise MappingContractError("history_invalid")
            candidate_identities = {
                _source_identity(mapping.left),
                _source_identity(mapping.right),
            }
            if any(
                candidate_identities
                & {_source_identity(existing.left), _source_identity(existing.right)}
                for existing in active.values()
            ):
                # A history assembled from competing decisions against the same
                # stale snapshot must fail closed when replayed.
                raise MappingContractError("history_source_identity_conflict")
            known[mapping.mapping_id] = mapping
            active[mapping.mapping_id] = mapping
        elif event.action == "revoked":
            if (
                event.reason_code is None
                or mapping.mapping_id not in active
                or active[mapping.mapping_id] != mapping
            ):
                raise MappingContractError("history_invalid")
            del active[mapping.mapping_id]
        else:
            raise MappingContractError("history_invalid")
    return active, set(known), event_ids


def active_mappings(history: tuple[MappingEvent, ...]) -> tuple[ManualProductMapping, ...]:
    """Return active links in event creation order; never mutates history."""
    active, _, _ = _replay(history)
    return tuple(
        event.mapping
        for event in history
        if event.action == "linked" and event.mapping.mapping_id in active
    )


def create_manual_mapping(
    history: tuple[MappingEvent, ...],
    *,
    mapping_id: str,
    event_id: str,
    occurred_at: str,
    actor_ref: str,
    canonical_product_id: str,
    left: SourceProductRef,
    right: SourceProductRef,
    canonical_entity_aliases: Mapping[tuple[str, str], str],
) -> tuple[MappingEvent, ...]:
    """Append an explicit link after fail-closed tenant/entity/conflict checks."""
    _validate_event_metadata(event_id, occurred_at, actor_ref)
    _required_text(mapping_id, "mapping_id_invalid")
    _required_text(canonical_product_id, "canonical_product_id_invalid")
    _validate_source(left)
    _validate_source(right)
    if left.tenant_id != right.tenant_id:
        raise MappingContractError("tenant_scope_mismatch")
    if left.source_instance_id == right.source_instance_id:
        raise MappingContractError("source_instances_must_differ")
    if _source_identity(left) == _source_identity(right):
        raise MappingContractError("source_records_must_differ")

    left_scope = _canonical_scope(left, canonical_entity_aliases)
    right_scope = _canonical_scope(right, canonical_entity_aliases)
    if left_scope != right_scope:
        raise MappingContractError("legal_entity_scope_mismatch")

    active, known_mapping_ids, event_ids = _replay(history)
    if event_id in event_ids:
        raise MappingContractError("event_id_conflict")
    if mapping_id in known_mapping_ids:
        raise MappingContractError("mapping_id_conflict")

    identities = {_source_identity(left), _source_identity(right)}
    for existing in active.values():
        if identities & {
            _source_identity(existing.left),
            _source_identity(existing.right),
        }:
            raise MappingContractError("source_product_already_mapped")

    mapping = ManualProductMapping(
        mapping_id=mapping_id,
        tenant_id=left.tenant_id,
        canonical_product_id=canonical_product_id,
        left=left,
        right=right,
        canonical_legal_entity_ids=left_scope,
    )
    event = MappingEvent(
        event_id=event_id,
        action="linked",
        occurred_at=occurred_at,
        actor_ref=actor_ref,
        mapping=mapping,
        reason_code=None,
    )
    return history + (event,)


def revoke_manual_mapping(
    history: tuple[MappingEvent, ...],
    *,
    mapping_id: str,
    event_id: str,
    occurred_at: str,
    actor_ref: str,
    reason_code: str,
) -> tuple[MappingEvent, ...]:
    """Append a correction event; preserve original link and source revisions."""
    _validate_event_metadata(event_id, occurred_at, actor_ref)
    _required_text(mapping_id, "mapping_id_invalid")
    _required_text(reason_code, "reason_code_invalid")
    active, _, event_ids = _replay(history)
    if event_id in event_ids:
        raise MappingContractError("event_id_conflict")
    mapping = active.get(mapping_id)
    if mapping is None:
        raise MappingContractError("mapping_not_active")
    event = MappingEvent(
        event_id=event_id,
        action="revoked",
        occurred_at=occurred_at,
        actor_ref=actor_ref,
        mapping=mapping,
        reason_code=reason_code,
    )
    return history + (event,)
