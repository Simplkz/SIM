"""Synthetic tests for explicit, append-only manual ERP product links."""
from __future__ import annotations

import unittest

from sima.source_mappings import (
    MappingContractError,
    MappingEvent,
    SourceProductRef,
    active_mappings,
    create_manual_mapping,
    revoke_manual_mapping,
)


ALIASES = {
    ("source-ut", "legal-ut"): "legal-shared",
    ("source-accounting", "legal-accounting"): "legal-shared",
}
NOW = "2026-11-07T12:00:00+05:00"


def source(
    source_instance_id: str,
    source_record_id: str,
    revision: str | None,
    tenant: str = "tenant-a",
    legal_entity: str | None = None,
) -> SourceProductRef:
    entity = legal_entity or (
        "legal-ut" if source_instance_id == "source-ut" else "legal-accounting"
    )
    return SourceProductRef(
        tenant_id=tenant,
        source_instance_id=source_instance_id,
        source_record_id=source_record_id,
        source_revision=revision,
        legal_entity_ids=frozenset({entity}),
    )


def create(
    history: tuple[MappingEvent, ...] = (),
    *,
    mapping_id: str = "mapping-1",
    event_id: str = "event-1",
    canonical_product_id: str = "canonical-product-1",
    left: SourceProductRef | None = None,
    right: SourceProductRef | None = None,
    aliases=ALIASES,
) -> tuple[MappingEvent, ...]:
    return create_manual_mapping(
        history,
        mapping_id=mapping_id,
        event_id=event_id,
        occurred_at=NOW,
        actor_ref="synthetic-owner",
        canonical_product_id=canonical_product_id,
        left=left or source("source-ut", "ut-product-1", "ut-rev-7"),
        right=right or source("source-accounting", "acc-product-9", "acc-rev-2"),
        canonical_entity_aliases=aliases,
    )


class ManualSourceMappingTests(unittest.TestCase):
    def test_explicit_link_preserves_two_source_ids_and_revisions(self) -> None:
        history = create()
        link = active_mappings(history)[0]
        self.assertEqual(link.left.source_record_id, "ut-product-1")
        self.assertEqual(link.left.source_revision, "ut-rev-7")
        self.assertEqual(link.right.source_record_id, "acc-product-9")
        self.assertEqual(link.right.source_revision, "acc-rev-2")
        self.assertEqual(link.tenant_id, "tenant-a")
        self.assertEqual(link.canonical_legal_entity_ids, frozenset({"legal-shared"}))
        self.assertEqual(len(history), 1)

    def test_mapping_is_explicit_and_does_not_accept_match_keys_or_mutate_refs(self) -> None:
        left = source("source-ut", "ut-0001", "rev-a")
        right = source("source-accounting", "account-9999", "rev-z")
        original = (left, right)
        history = create(left=left, right=right)
        self.assertEqual((left, right), original)
        self.assertNotEqual(
            active_mappings(history)[0].left.source_record_id,
            active_mappings(history)[0].right.source_record_id,
        )

    def test_cross_tenant_sources_are_rejected(self) -> None:
        with self.assertRaises(MappingContractError) as raised:
            create(right=source("source-accounting", "acc-1", "r1", tenant="tenant-b"))
        self.assertEqual(raised.exception.code, "tenant_scope_mismatch")
        self.assertEqual(str(raised.exception), "tenant_scope_mismatch")

    def test_legal_entity_alias_must_be_explicit_for_both_sources(self) -> None:
        with self.assertRaises(MappingContractError) as raised:
            create(aliases={("source-ut", "legal-ut"): "legal-shared"})
        self.assertEqual(raised.exception.code, "legal_entity_mapping_missing")

    def test_different_canonical_entity_scopes_are_rejected(self) -> None:
        aliases = {
            ("source-ut", "legal-ut"): "legal-a",
            ("source-accounting", "legal-accounting"): "legal-b",
        }
        with self.assertRaises(MappingContractError) as raised:
            create(aliases=aliases)
        self.assertEqual(raised.exception.code, "legal_entity_scope_mismatch")

    def test_same_source_record_cannot_map_to_itself(self) -> None:
        right = source("source-ut", "ut-product-1", "rev-2")
        with self.assertRaises(MappingContractError) as raised:
            create(right=right)
        self.assertEqual(raised.exception.code, "source_instances_must_differ")

    def test_existing_source_identity_cannot_be_linked_to_another_product(self) -> None:
        history = create()
        with self.assertRaises(MappingContractError) as raised:
            create(
                history,
                mapping_id="mapping-2",
                event_id="event-2",
                canonical_product_id="canonical-product-2",
                left=source("source-ut", "ut-product-1", "new-revision"),
            )
        self.assertEqual(raised.exception.code, "source_product_already_mapped")

    def test_conflict_is_based_on_source_identity_not_revision(self) -> None:
        history = create()
        with self.assertRaises(MappingContractError) as raised:
            create(
                history,
                mapping_id="mapping-2",
                event_id="event-2",
                left=source("source-ut", "ut-product-1", "ut-rev-8"),
                right=source("source-accounting", "acc-other", "acc-rev-1"),
            )
        self.assertEqual(raised.exception.code, "source_product_already_mapped")

    def test_duplicate_mapping_and_event_ids_are_rejected(self) -> None:
        history = create()
        with self.assertRaises(MappingContractError) as raised:
            create(history, mapping_id="mapping-1", event_id="event-2")
        self.assertEqual(raised.exception.code, "mapping_id_conflict")
        with self.assertRaises(MappingContractError) as raised:
            create(history, mapping_id="mapping-2", event_id="event-1")
        self.assertEqual(raised.exception.code, "event_id_conflict")

    def test_mapping_rejects_naive_timestamps(self) -> None:
        with self.assertRaises(MappingContractError) as raised:
            create_manual_mapping(
                (),
                mapping_id="m",
                event_id="e",
                occurred_at="2026-11-07T12:00:00",
                actor_ref="synthetic-owner",
                canonical_product_id="p",
                left=source("source-ut", "ut-1", "r1"),
                right=source("source-accounting", "acc-1", "r1"),
                canonical_entity_aliases=ALIASES,
            )
        self.assertEqual(raised.exception.code, "event_timestamp_invalid")

    def test_revocation_appends_history_and_retains_original_revisions(self) -> None:
        linked = create()
        revoked = revoke_manual_mapping(
            linked,
            mapping_id="mapping-1",
            event_id="event-2",
            occurred_at="2026-11-08T09:30:00+05:00",
            actor_ref="synthetic-reviewer",
            reason_code="operator_correction",
        )
        self.assertEqual(len(linked), 1)
        self.assertEqual(len(revoked), 2)
        self.assertEqual(revoked[0].action, "linked")
        self.assertEqual(revoked[1].action, "revoked")
        self.assertEqual(revoked[0].mapping.left.source_revision, "ut-rev-7")
        self.assertEqual(revoked[1].mapping.right.source_revision, "acc-rev-2")
        self.assertEqual(active_mappings(revoked), ())

    def test_unlinked_or_already_revoked_mapping_cannot_be_revoked_again(self) -> None:
        with self.assertRaises(MappingContractError) as raised:
            revoke_manual_mapping(
                (),
                mapping_id="missing",
                event_id="event-1",
                occurred_at=NOW,
                actor_ref="synthetic-owner",
                reason_code="operator_correction",
            )
        self.assertEqual(raised.exception.code, "mapping_not_active")
        revoked = revoke_manual_mapping(
            create(),
            mapping_id="mapping-1",
            event_id="event-2",
            occurred_at=NOW,
            actor_ref="synthetic-owner",
            reason_code="operator_correction",
        )
        with self.assertRaises(MappingContractError) as raised:
            revoke_manual_mapping(
                revoked,
                mapping_id="mapping-1",
                event_id="event-3",
                occurred_at=NOW,
                actor_ref="synthetic-owner",
                reason_code="operator_correction",
            )
        self.assertEqual(raised.exception.code, "mapping_not_active")

    def test_revocation_releases_identity_for_a_new_explicit_correction(self) -> None:
        revoked = revoke_manual_mapping(
            create(),
            mapping_id="mapping-1",
            event_id="event-2",
            occurred_at=NOW,
            actor_ref="synthetic-reviewer",
            reason_code="wrong_pair",
        )
        corrected = create(
            revoked,
            mapping_id="mapping-2",
            event_id="event-3",
            canonical_product_id="canonical-product-corrected",
            right=source("source-accounting", "acc-product-corrected", "rev-4"),
        )
        self.assertEqual(len(corrected), 3)
        self.assertEqual(len(active_mappings(corrected)), 1)
        self.assertEqual(active_mappings(corrected)[0].canonical_product_id, "canonical-product-corrected")
        self.assertEqual(corrected[0].mapping.right.source_record_id, "acc-product-9")


    def test_right_source_identity_cannot_link_to_two_canonical_products(self) -> None:
        history = create()
        with self.assertRaises(MappingContractError) as raised:
            create(
                history,
                mapping_id="mapping-2",
                event_id="event-2",
                canonical_product_id="canonical-product-2",
                left=source("source-ut", "ut-product-2", "ut-rev-1"),
                right=source("source-accounting", "acc-product-9", "acc-rev-3"),
            )
        self.assertEqual(raised.exception.code, "source_product_already_mapped")

    def test_competing_decisions_from_same_snapshot_fail_when_replayed_together(self) -> None:
        decision_a = create(
            mapping_id="mapping-a",
            event_id="event-a",
            canonical_product_id="canonical-a",
            right=source("source-accounting", "accounting-a", "acc-rev-1"),
        )
        decision_b = create(
            mapping_id="mapping-b",
            event_id="event-b",
            canonical_product_id="canonical-b",
            right=source("source-accounting", "accounting-b", "acc-rev-1"),
        )
        # Both decisions were individually valid against the same empty history.
        self.assertEqual(len(active_mappings(decision_a)), 1)
        self.assertEqual(len(active_mappings(decision_b)), 1)
        with self.assertRaises(MappingContractError) as raised:
            active_mappings(decision_a + decision_b)
        self.assertEqual(raised.exception.code, "history_source_identity_conflict")
        self.assertEqual(len(decision_a), 1)
        self.assertEqual(len(decision_b), 1)

    def test_competing_corrections_after_revocation_keep_old_decision_and_fail_closed(self) -> None:
        original = create()
        revoked = revoke_manual_mapping(
            original,
            mapping_id="mapping-1",
            event_id="event-revoked",
            occurred_at="2026-11-08T09:30:00+05:00",
            actor_ref="synthetic-reviewer",
            reason_code="wrong_pair",
        )
        candidate_a = create(
            revoked,
            mapping_id="mapping-a",
            event_id="event-a",
            canonical_product_id="canonical-a",
            left=source("source-ut", "ut-product-1", "ut-rev-8"),
            right=source("source-accounting", "accounting-a", "acc-rev-4"),
        )
        candidate_b = create(
            revoked,
            mapping_id="mapping-b",
            event_id="event-b",
            canonical_product_id="canonical-b",
            left=source("source-ut", "ut-product-1", "ut-rev-9"),
            right=source("source-accounting", "accounting-b", "acc-rev-5"),
        )
        self.assertEqual(original, (original[0],))
        self.assertEqual(revoked[0], original[0])
        self.assertEqual(revoked[0].mapping.left.source_revision, "ut-rev-7")
        self.assertEqual(revoked[1].mapping.right.source_revision, "acc-rev-2")
        merged_history = revoked + candidate_a[len(revoked):] + candidate_b[len(revoked):]
        with self.assertRaises(MappingContractError) as raised:
            active_mappings(merged_history)
        self.assertEqual(raised.exception.code, "history_source_identity_conflict")
        self.assertEqual(len(revoked), 2)
        self.assertEqual(len(candidate_a), 3)
        self.assertEqual(len(candidate_b), 3)

    def test_malformed_or_replayed_history_fails_closed(self) -> None:
        valid = create()
        duplicate_event = valid + (valid[0],)
        with self.assertRaises(MappingContractError) as raised:
            active_mappings(duplicate_event)
        self.assertEqual(raised.exception.code, "event_id_conflict")
        with self.assertRaises(MappingContractError) as raised:
            active_mappings(list(valid))  # type: ignore[arg-type]
        self.assertEqual(raised.exception.code, "history_invalid")


if __name__ == "__main__":
    unittest.main()
