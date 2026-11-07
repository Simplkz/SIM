"""Synthetic contract tests for the future manual confirmation flow.

These tests validate preview/command semantics only; no mapping is written.
"""
from __future__ import annotations

import unittest

from sima.mapping_confirmation_contract import (
    CommandReceipt,
    ConfirmationContractError,
    TrustedAuditContext,
    create_preview,
    evaluate_confirmation,
)
from sima.source_mappings import ManualProductMapping, SourceProductRef


def ref(instance: str, record_id: str, revision: str) -> SourceProductRef:
    entity = "legal-ut" if instance == "source-ut" else "legal-accounting"
    return SourceProductRef(
        tenant_id="tenant-synthetic-a",
        source_instance_id=instance,
        source_record_id=record_id,
        source_revision=revision,
        legal_entity_ids=frozenset({entity}),
    )


def mapping(
    mapping_id: str = "mapping-one",
    *,
    canonical_product_id: str = "canonical-one",
    left_id: str = "ut-product-1",
    left_revision: str = "ut-rev-3",
    right_id: str = "accounting-product-1",
    right_revision: str = "accounting-rev-8",
) -> ManualProductMapping:
    return ManualProductMapping(
        mapping_id=mapping_id,
        tenant_id="tenant-synthetic-a",
        canonical_product_id=canonical_product_id,
        left=ref("source-ut", left_id, left_revision),
        right=ref("source-accounting", right_id, right_revision),
        canonical_legal_entity_ids=frozenset({"canonical-legal-1"}),
    )


def payload(preview, command_id: str = "command-1") -> dict[str, str]:
    return {
        "command_id": command_id,
        "preview_fingerprint": preview.fingerprint,
        "expected_history_version": preview.history_version,
    }


DEFAULT_TRUSTED = TrustedAuditContext(\n    actor_ref="synthetic-authenticated-user",\n    occurred_at="2026-11-07T12:00:00Z",\n)\n\n\ndef evaluate(request, preview, *, current_version="history-v1", active=(), receipts=(), trusted=DEFAULT_TRUSTED):\n    return evaluate_confirmation(
        request,
        preview=preview,
        current_history_version=current_version,
        active_mappings=active,
        prior_receipts=receipts,
        trusted_audit=trusted,
    )


class MappingConfirmationContractTests(unittest.TestCase):
    def test_changed_history_or_preview_is_stale(self) -> None:
        preview = create_preview(mapping(), history_version="history-v1")
        request = payload(preview)
        with self.assertRaises(ConfirmationContractError) as raised:
            evaluate(request, preview, current_version="history-v2")
        self.assertEqual(raised.exception.code, "stale_preview")

        stale_request = dict(request)
        stale_request["preview_fingerprint"] = "different-preview"
        with self.assertRaises(ConfirmationContractError) as raised:
            evaluate(stale_request, preview)
        self.assertEqual(raised.exception.code, "stale_preview")

    def test_same_command_id_and_same_payload_is_an_idempotent_replay(self) -> None:
        preview = create_preview(mapping(), history_version="history-v1")
        request = payload(preview)
        first = evaluate(request, preview)
        self.assertEqual(first.status, "ready")
        receipt = CommandReceipt(
            command_id=first.intent.command_id,
            payload_digest=first.intent.payload_digest,
            outcome_id="synthetic-outcome-1",
        )
        retry = evaluate(
            request,
            preview,
            receipts=(receipt,),
            trusted=None,
        )
        self.assertEqual(retry.status, "replayed")
        self.assertIsNone(retry.intent)
        self.assertEqual(retry.prior_outcome_id, "synthetic-outcome-1")

    def test_same_command_id_with_changed_preview_payload_is_rejected(self) -> None:
        first_preview = create_preview(mapping(), history_version="history-v1")
        first = evaluate(payload(first_preview), first_preview)
        receipt = CommandReceipt(
            first.intent.command_id,
            first.intent.payload_digest,
            "synthetic-outcome-1",
        )
        second_preview = create_preview(
            mapping(canonical_product_id="canonical-two"),
            history_version="history-v1",
        )
        changed_request = payload(second_preview, command_id="command-1")
        with self.assertRaises(ConfirmationContractError) as raised:
            evaluate(changed_request, second_preview, receipts=(receipt,))
        self.assertEqual(
            raised.exception.code, "command_id_reused_with_different_payload"
        )

    def test_actor_and_time_are_not_accepted_from_untrusted_payload(self) -> None:
        preview = create_preview(mapping(), history_version="history-v1")
        request = payload(preview)
        request["actor_ref"] = "forged-client-actor"
        request["occurred_at"] = "2020-01-01T00:00:00Z"
        with self.assertRaises(ConfirmationContractError) as raised:
            evaluate(request, preview)
        self.assertEqual(raised.exception.code, "confirmation_payload_field_forbidden")
        self.assertNotIn("forged-client-actor", str(raised.exception))

    def test_actor_and_server_time_are_supplied_separately(self) -> None:
        preview = create_preview(mapping(), history_version="history-v1")
        request = payload(preview)
        attribution = TrustedAuditContext(
            actor_ref="server-session-user-id",
            occurred_at="2026-11-07T12:34:56+00:00",
        )
        result = evaluate(request, preview, trusted=attribution)
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.intent.actor_ref, "server-session-user-id")
        self.assertEqual(result.intent.occurred_at, attribution.occurred_at)
        self.assertNotIn("actor_ref", request)
        self.assertNotIn("occurred_at", request)

    def test_missing_trusted_attribution_fails_closed(self) -> None:
        preview = create_preview(mapping(), history_version="history-v1")
        with self.assertRaises(ConfirmationContractError) as raised:
            evaluate(payload(preview), preview, trusted=None)
        self.assertEqual(raised.exception.code, "trusted_audit_context_missing")

    def test_conflicting_active_decision_is_rejected_even_if_version_was_not_advanced(self) -> None:
        first = mapping("mapping-first", canonical_product_id="canonical-first")
        competing = mapping(
            "mapping-second",
            canonical_product_id="canonical-second",
            right_id="accounting-product-2",
        )
        preview = create_preview(competing, history_version="history-v1")
        with self.assertRaises(ConfirmationContractError) as raised:
            evaluate(payload(preview), preview, active=(first,))
        self.assertEqual(raised.exception.code, "active_mapping_conflict")

    def test_competing_preview_loses_after_first_decision_changes_history(self) -> None:
        first = mapping("mapping-first", canonical_product_id="canonical-first")
        second = mapping(
            "mapping-second",
            canonical_product_id="canonical-second",
            right_id="accounting-product-2",
        )
        first_preview = create_preview(first, history_version="history-v1")
        second_preview = create_preview(second, history_version="history-v1")
        first_decision = evaluate(payload(first_preview), first_preview)
        self.assertEqual(first_decision.status, "ready")

        with self.assertRaises(ConfirmationContractError) as raised:
            evaluate(
                payload(second_preview, "command-2"),
                second_preview,
                current_version="history-v2",
                active=(first,),
            )
        self.assertEqual(raised.exception.code, "stale_preview")


if __name__ == "__main__":
    unittest.main()
