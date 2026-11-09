from __future__ import annotations

import copy
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from datetime import datetime, timedelta, timezone
from typing import Any

from sima.synthetic_integration import (
    IntegrationError,
    MappingEngine,
    SyntheticIntegrationRegistry,
    SyntheticResponseSimulator,
    SyntheticSyncEngine,
    build_demo_context,
    load_synthetic_fixture,
)


def fixture_data() -> dict[str, Any]:
    return load_synthetic_fixture()


def make_engine(
    fixture: dict[str, Any] | None = None,
    *,
    failures: dict[tuple[str, str | None], int] | None = None,
    max_attempts: int = 3,
) -> SyntheticSyncEngine:
    source = copy.deepcopy(fixture) if fixture is not None else fixture_data()
    context = build_demo_context("tenant-synthetic-a", source)
    simulator = SyntheticResponseSimulator.from_fixture(source, transient_failures=failures)
    fixed_clock = lambda: datetime(2026, 11, 7, 12, 0, tzinfo=timezone.utc)
    return SyntheticSyncEngine(context, simulator, max_attempts=max_attempts, clock=fixed_clock)



def run_mixed_calls_in_order(
    engine: SyntheticSyncEngine,
    first_mode: str,
    second_mode: str,
    first_fetch_barrier: Barrier | None = None,
):
    first_fetch_entered = Event()
    second_ready = Event()
    release_first = Event()
    before_second_fetch: dict[str, Any] = {}
    delegate = engine.simulator

    class GatedSimulator:
        source_profile = delegate.source_profile

        def fetch_page(self, mode: str, cursor: str | None):
            if mode == first_mode and not first_fetch_entered.is_set():
                first_fetch_entered.set()
                if first_fetch_barrier is not None:
                    first_fetch_barrier.wait(timeout=15)
                if not release_first.wait(timeout=15):
                    raise TimeoutError("mixed_sync_gate_timeout")
            elif mode == second_mode and "state" not in before_second_fetch:
                snapshot = engine.dashboard()
                before_second_fetch["state"] = {
                    "checkpoint": engine.checkpoint,
                    "records": snapshot["records"],
                    "last_success_at": snapshot["monitoring"]["last_success_at"],
                }
            return delegate.fetch_page(mode, cursor)

    engine.simulator = GatedSimulator()

    def invoke(mode: str):
        return engine.run_full() if mode == "full" else engine.run_delta()

    def invoke_second():
        second_ready.set()
        return invoke(second_mode)

    with ThreadPoolExecutor(max_workers=2) as executor:
        first_future = executor.submit(invoke, first_mode)
        try:
            if not first_fetch_entered.wait(timeout=15):
                raise AssertionError("first_sync_did_not_enter_simulator")
            second_future = executor.submit(invoke_second)
            if not second_ready.wait(timeout=15):
                raise AssertionError("second_sync_did_not_start")
        finally:
            release_first.set()
        first_result = first_future.result(timeout=15)
        second_result = second_future.result(timeout=15)

    return (first_result, second_result), before_second_fetch.get("state")

class SyntheticIntegrationCoreTests(unittest.TestCase):
    def test_fixture_is_synthetic_and_unconfirmed_source_details_are_unknown(self) -> None:
        fixture = fixture_data()
        self.assertEqual(fixture["purpose"], "synthetic_only")
        self.assertEqual(fixture["fixture_version"], "m2.synthetic.v1")
        for field in ("configuration_version", "platform_build", "interface", "published_object_names"):
            self.assertEqual(fixture["source_profile"][field], "Unknown")
        self.assertTrue(all("src-" in str(record) for page in fixture["full_pages"] for record in page["records"]))

    def test_mapping_engine_uses_m1_normalizers_and_returns_content_free_issues(self) -> None:
        fixture = fixture_data()
        context = build_demo_context("tenant-synthetic-a", fixture)
        payload = copy.deepcopy(fixture["full_pages"][0]["records"][0])
        payload["tenant_id"] = "private-synthetic-marker"
        result = MappingEngine(context).map_records([payload])
        self.assertEqual(result.records, ())
        self.assertEqual(len(result.issues), 1)
        self.assertEqual(result.issues[0].code, "payload_scope_forbidden")
        self.assertNotIn("private-synthetic-marker", str(result.issues[0]))
        self.assertNotIn(str(payload), str(result.issues[0]))

    def test_full_sync_validates_five_object_types_and_exposes_unknown_freshness(self) -> None:
        engine = make_engine()
        result = engine.run_full()
        dashboard = engine.dashboard()
        self.assertEqual(result.status, "success")
        self.assertEqual(result.mode, "full")
        self.assertEqual(result.inserted_records, 5)
        self.assertTrue(result.checkpoint_advanced)
        self.assertEqual(result.source_freshness, "unknown")
        self.assertEqual(dashboard["validation_state"], "contract_validated")
        self.assertEqual(dashboard["monitoring"]["record_versions"], 5)
        self.assertEqual(
            dashboard["monitoring"]["counts_by_object_type"],
            {
                "inventory_balance": 1,
                "product": 1,
                "return_line": 1,
                "sale_line": 1,
                "warehouse": 1,
            },
        )
        balance = next(record for record in dashboard["records"] if record["object_type"] == "inventory_balance")
        self.assertEqual(balance["physical_quantity"], "12.500")
        self.assertIsNone(balance["reserved_quantity"])
        self.assertEqual(balance["unavailable_quantity"], "2")
        self.assertEqual(balance["freshness"], "unknown")
        self.assertNotIn("available_quantity", balance)
        self.assertEqual(dashboard["source_profile"]["platform_build"], "Unknown")
        self.assertEqual(dashboard["deletion_policy"], "absent_from_snapshot_never_deletes")

    def test_full_snapshot_rejects_rows_outside_declared_object_scope_atomically(self) -> None:
        fixture = fixture_data()
        for page in fixture["full_pages"]:
            page["covered_object_types"] = ["product"]
        engine = make_engine(fixture)
        result = engine.run_full()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "snapshot_record_outside_scope")
        self.assertEqual(result.rejected_records, 1)
        self.assertEqual(engine.dashboard()["monitoring"]["record_versions"], 0)
        self.assertIsNone(engine.checkpoint.full_snapshot_id)
        self.assertIsNone(engine.checkpoint.delta_cursor)

    def test_full_snapshot_replay_is_idempotent(self) -> None:
        engine = make_engine()
        first = engine.run_full()
        second = engine.run_full()
        self.assertEqual(first.inserted_records, 5)
        self.assertEqual(second.status, "success")
        self.assertEqual(second.inserted_records, 0)
        self.assertEqual(second.duplicate_records, 5)
        self.assertEqual(second.reconciliation["status"], "matched")
        self.assertEqual(second.reconciliation["source_identities_missing_from_snapshot"], 0)
        self.assertFalse(second.checkpoint_advanced)
        self.assertEqual(engine.dashboard()["monitoring"]["record_versions"], 5)

    def test_delta_sync_adds_a_new_version_without_selecting_current_version(self) -> None:
        engine = make_engine()
        engine.run_full()
        result = engine.run_delta()
        records = engine.dashboard()["records"]
        balance_versions = [
            record for record in records if record["object_type"] == "inventory_balance"
        ]
        self.assertEqual(result.status, "success")
        self.assertEqual(result.inserted_records, 1)
        self.assertTrue(result.checkpoint_advanced)
        self.assertEqual(len(balance_versions), 2)
        self.assertEqual(
            {record["source_revision"] for record in balance_versions},
            {"synthetic-balance-rev-1", "synthetic-balance-rev-2"},
        )
        self.assertTrue(all(record["freshness"] == "unknown" for record in balance_versions))
        repeated = engine.run_delta()
        self.assertEqual(repeated.status, "success")
        self.assertEqual(repeated.inserted_records, 0)
        self.assertFalse(repeated.checkpoint_advanced)

    def test_delta_requires_a_full_checkpoint(self) -> None:
        engine = make_engine()
        result = engine.run_delta()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "full_sync_required")
        self.assertIsNone(engine.checkpoint.delta_cursor)

    def test_transient_failures_retry_with_bounded_attempts(self) -> None:
        engine = make_engine(failures={("full", None): 2}, max_attempts=3)
        result = engine.run_full()
        self.assertEqual(result.status, "success")
        self.assertEqual(result.retry_attempts, 2)
        self.assertEqual(result.inserted_records, 5)

    def test_exhausted_retries_do_not_advance_checkpoint_or_commit_records(self) -> None:
        engine = make_engine(failures={("full", None): 3}, max_attempts=3)
        result = engine.run_full()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "simulator_unavailable")
        self.assertEqual(result.retry_attempts, 2)
        self.assertFalse(result.checkpoint_advanced)
        self.assertIsNone(engine.checkpoint.delta_cursor)
        self.assertEqual(engine.dashboard()["monitoring"]["record_versions"], 0)

    def test_incomplete_full_snapshot_is_atomic_and_does_not_publish_partial_rows(self) -> None:
        fixture = fixture_data()
        fixture["full_pages"][1]["snapshot_complete"] = False
        engine = make_engine(fixture)
        result = engine.run_full()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "snapshot_incomplete")
        self.assertEqual(engine.dashboard()["monitoring"]["record_versions"], 0)
        self.assertIsNone(engine.checkpoint.full_snapshot_id)
        self.assertIsNone(engine.checkpoint.delta_cursor)

    def test_cross_entity_mapping_error_rejects_entire_sync_and_keeps_checkpoint(self) -> None:
        fixture = fixture_data()
        fixture["full_pages"][1]["records"][0]["source_product_ref"] = "src-product-b"
        engine = make_engine(fixture)
        result = engine.run_full()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "record_validation_failed")
        self.assertEqual(result.rejected_records, 1)
        self.assertEqual(engine.dashboard()["monitoring"]["record_versions"], 0)
        self.assertIsNone(engine.checkpoint.delta_cursor)

    def test_missing_revision_is_not_given_synthetic_idempotency_semantics(self) -> None:
        fixture = fixture_data()
        del fixture["full_pages"][0]["records"][0]["source_revision"]
        engine = make_engine(fixture)
        result = engine.run_full()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "source_revision_required_for_sync")
        self.assertEqual(engine.dashboard()["monitoring"]["record_versions"], 0)
        self.assertIsNone(engine.checkpoint.delta_cursor)

    def test_same_idempotency_key_with_changed_content_is_a_conflict(self) -> None:
        fixture = fixture_data()
        original = copy.deepcopy(fixture["full_pages"][1]["records"][0])
        changed = copy.deepcopy(original)
        changed["physical_quantity"] = "999"
        fixture["full_pages"][1]["records"].append(changed)
        engine = make_engine(fixture)
        result = engine.run_full()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "idempotency_conflict")
        self.assertEqual(engine.dashboard()["monitoring"]["record_versions"], 0)
        self.assertIsNone(engine.checkpoint.delta_cursor)

    def test_reconciliation_reports_absent_rows_without_deleting_existing_versions(self) -> None:
        engine = make_engine()
        engine.run_full()
        before = engine.dashboard()["monitoring"]["record_versions"]
        replacement = fixture_data()
        replacement["full_pages"][0]["snapshot_id"] = "synthetic-snapshot-002"
        replacement["full_pages"][1]["snapshot_id"] = "synthetic-snapshot-002"
        replacement["full_pages"][0]["records"] = [
            row for row in replacement["full_pages"][0]["records"]
            if row["object_type"] != "product"
        ]
        engine.simulator = SyntheticResponseSimulator.from_fixture(replacement)
        result = engine.run_full()
        self.assertEqual(result.status, "success")
        self.assertEqual(result.reconciliation["status"], "attention")
        self.assertEqual(result.reconciliation["source_identities_missing_from_snapshot"], 1)
        self.assertEqual(result.reconciliation["records_removed"], 0)
        self.assertEqual(engine.dashboard()["monitoring"]["record_versions"], before)

    def test_tenant_registry_keeps_ephemeral_state_separate(self) -> None:
        registry = SyntheticIntegrationRegistry(fixture=fixture_data())
        registry.engine_for("tenant-synthetic-a").run_full()
        tenant_a = registry.engine_for("tenant-synthetic-a").dashboard()
        tenant_b = registry.engine_for("tenant-synthetic-b").dashboard()
        self.assertEqual(tenant_a["monitoring"]["record_versions"], 5)
        self.assertEqual(tenant_b["monitoring"]["record_versions"], 0)
        self.assertNotEqual(tenant_a["tenant_id"], tenant_b["tenant_id"])
        self.assertNotEqual(tenant_a["source_instance_id"], tenant_b["source_instance_id"])


    def test_failed_full_sync_after_checkpoint_preserves_committed_records_and_checkpoint(self) -> None:
        engine = make_engine()
        initial = engine.run_full()
        self.assertEqual(initial.status, "success")
        records_before = engine.dashboard()["records"]
        checkpoint_before = engine.checkpoint

        replacement = fixture_data()
        for page in replacement["full_pages"]:
            page["snapshot_id"] = "synthetic-snapshot-002"
        replacement["full_pages"][1]["records"][0]["source_product_ref"] = "src-product-b"
        engine.simulator = SyntheticResponseSimulator.from_fixture(replacement)

        result = engine.run_full()
        dashboard = engine.dashboard()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "record_validation_failed")
        self.assertFalse(result.checkpoint_advanced)
        self.assertEqual(dashboard["records"], records_before)
        self.assertEqual(dashboard["monitoring"]["record_versions"], 5)
        self.assertEqual(engine.checkpoint, checkpoint_before)
        self.assertEqual(dashboard["monitoring"]["last_success_at"], checkpoint_before.updated_at)

    def test_failed_delta_after_staging_a_page_preserves_committed_records_and_checkpoint(self) -> None:
        engine = make_engine()
        initial = engine.run_full()
        self.assertEqual(initial.status, "success")
        records_before = engine.dashboard()["records"]
        checkpoint_before = engine.checkpoint

        replacement = fixture_data()
        invalid_later_row = copy.deepcopy(replacement["delta_pages"][0]["records"][0])
        del invalid_later_row["source_revision"]
        replacement["delta_pages"][1]["records"] = [invalid_later_row]
        engine.simulator = SyntheticResponseSimulator.from_fixture(replacement)

        result = engine.run_delta()
        dashboard = engine.dashboard()
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "source_revision_required_for_sync")
        self.assertFalse(result.checkpoint_advanced)
        self.assertEqual(dashboard["records"], records_before)
        self.assertEqual(dashboard["monitoring"]["record_versions"], 5)
        self.assertEqual(engine.checkpoint, checkpoint_before)
        self.assertEqual(dashboard["monitoring"]["last_success_at"], checkpoint_before.updated_at)


    def test_delta_retry_exhaustion_after_staging_preserves_state_and_safe_diagnostics(self) -> None:
        fixture = fixture_data()
        current_time = [datetime(2026, 11, 7, 12, 0, tzinfo=timezone.utc)]

        def advancing_clock() -> datetime:
            value = current_time[0]
            current_time[0] += timedelta(seconds=1)
            return value

        context = build_demo_context("tenant-synthetic-a", fixture)
        simulator = SyntheticResponseSimulator.from_fixture(fixture)
        engine = SyntheticSyncEngine(context, simulator, clock=advancing_clock)
        baseline = engine.run_full()
        self.assertEqual(baseline.status, "success")
        records_before = engine.dashboard()["records"]
        checkpoint_before = engine.checkpoint
        last_success_before = engine.dashboard()["monitoring"]["last_success_at"]

        retry_cursor = fixture["delta_pages"][0]["next_cursor"]
        engine.simulator = SyntheticResponseSimulator.from_fixture(
            fixture,
            transient_failures={("delta", retry_cursor): 3},
        )
        result = engine.run_delta()
        dashboard = engine.dashboard()
        run_history = dashboard["monitoring"]["runs"]
        failed_run = run_history[-1]

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "simulator_unavailable")
        self.assertEqual(result.retry_attempts, 2)
        self.assertEqual(result.fetched_records, 1)
        self.assertEqual(result.normalized_records, 1)
        self.assertEqual(result.inserted_records, 0)
        self.assertFalse(result.checkpoint_advanced)
        self.assertEqual(engine.checkpoint, checkpoint_before)
        self.assertEqual(dashboard["records"], records_before)
        self.assertEqual(dashboard["sync_checkpoint"]["updated_at"], checkpoint_before.updated_at)
        self.assertEqual(dashboard["monitoring"]["last_success_at"], last_success_before)
        self.assertGreater(result.observed_at, last_success_before)
        self.assertEqual(len(run_history), 2)
        self.assertEqual(run_history[0]["run_id"], baseline.run_id)
        self.assertEqual(run_history[0]["status"], "success")
        self.assertEqual(failed_run["run_id"], result.run_id)
        self.assertEqual(failed_run["status"], "failed")
        self.assertEqual(failed_run["error_code"], "simulator_unavailable")
        self.assertEqual(failed_run["retry_attempts"], 2)
        self.assertEqual(failed_run["fetched_records"], 1)
        self.assertEqual(failed_run["normalized_records"], 1)
        self.assertEqual(failed_run["last_success_at"], last_success_before)
        self.assertEqual(failed_run["observed_at"], result.observed_at)
        self.assertNotIn("src-balance-a", str(failed_run))
        self.assertNotIn("synthetic-balance-rev-2", str(failed_run))


    def test_parallel_identical_full_syncs_commit_once_and_keep_all_diagnostics(self) -> None:
        engine = make_engine()
        worker_count = 4
        barrier = Barrier(worker_count)

        def run_full(_index: int):
            barrier.wait(timeout=15)
            return engine.run_full()

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            summaries = list(executor.map(run_full, range(worker_count)))

        dashboard = engine.dashboard()
        history = dashboard["monitoring"]["runs"]
        self.assertTrue(all(summary.status == "success" for summary in summaries))
        self.assertEqual(len({summary.run_id for summary in summaries}), worker_count)
        self.assertEqual(sum(summary.inserted_records for summary in summaries), 5)
        self.assertEqual(sum(summary.duplicate_records for summary in summaries), 15)
        self.assertEqual(sum(summary.checkpoint_advanced for summary in summaries), 1)
        self.assertEqual(dashboard["monitoring"]["record_versions"], 5)
        self.assertEqual(len(dashboard["records"]), 5)
        self.assertEqual(engine.checkpoint.full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(engine.checkpoint.delta_cursor, "synthetic-delta-cursor-001")
        self.assertEqual(len(history), worker_count)
        self.assertEqual(
            {run["run_id"] for run in history},
            {summary.run_id for summary in summaries},
        )
        self.assertTrue(all(run["status"] == "success" for run in history))

    def test_parallel_identical_delta_syncs_add_one_version_and_keep_all_diagnostics(self) -> None:
        engine = make_engine()
        baseline = engine.run_full()
        self.assertEqual(baseline.status, "success")
        worker_count = 4
        barrier = Barrier(worker_count)

        def run_delta(_index: int):
            barrier.wait(timeout=15)
            return engine.run_delta()

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            summaries = list(executor.map(run_delta, range(worker_count)))

        dashboard = engine.dashboard()
        history = dashboard["monitoring"]["runs"]
        balance_versions = [
            record for record in dashboard["records"]
            if record["object_type"] == "inventory_balance"
        ]
        self.assertTrue(all(summary.status == "success" for summary in summaries))
        self.assertEqual(len({summary.run_id for summary in summaries}), worker_count)
        self.assertEqual(sum(summary.inserted_records for summary in summaries), 1)
        self.assertEqual(sum(summary.checkpoint_advanced for summary in summaries), 1)
        self.assertEqual(dashboard["monitoring"]["record_versions"], 6)
        self.assertEqual(len(balance_versions), 2)
        self.assertEqual(
            {record["source_revision"] for record in balance_versions},
            {"synthetic-balance-rev-1", "synthetic-balance-rev-2"},
        )
        self.assertEqual(engine.checkpoint.full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(engine.checkpoint.delta_cursor, "synthetic-delta-cursor-002")
        self.assertEqual(len(history), worker_count + 1)
        self.assertEqual(history[0]["run_id"], baseline.run_id)
        self.assertEqual(
            {run["run_id"] for run in history[1:]},
            {summary.run_id for summary in summaries},
        )
        self.assertTrue(all(run["status"] == "success" for run in history))


    def test_parallel_mixed_full_delta_order_preserves_snapshot_checkpoint_and_diagnostics(self) -> None:
        for first_mode in ("full", "delta"):
            second_mode = "delta" if first_mode == "full" else "full"
            with self.subTest(first_mode=first_mode):
                engine = make_engine()
                baseline = engine.run_full()
                self.assertEqual(baseline.status, "success")

                first_fetch_entered = Event()
                second_ready = Event()
                release_first = Event()
                delegate = engine.simulator

                class GatedSimulator:
                    source_profile = delegate.source_profile

                    def fetch_page(self, mode: str, cursor: str | None):
                        if mode == first_mode and not first_fetch_entered.is_set():
                            first_fetch_entered.set()
                            if not release_first.wait(timeout=15):
                                raise TimeoutError("mixed_sync_gate_timeout")
                        return delegate.fetch_page(mode, cursor)

                engine.simulator = GatedSimulator()

                def invoke(mode: str):
                    return engine.run_full() if mode == "full" else engine.run_delta()

                def invoke_second():
                    second_ready.set()
                    return invoke(second_mode)

                with ThreadPoolExecutor(max_workers=2) as executor:
                    first_future = executor.submit(invoke, first_mode)
                    self.assertTrue(first_fetch_entered.wait(timeout=15))
                    second_future = executor.submit(invoke_second)
                    try:
                        self.assertTrue(second_ready.wait(timeout=15))
                    finally:
                        release_first.set()
                    first_result = first_future.result(timeout=15)
                    second_result = second_future.result(timeout=15)

                dashboard = engine.dashboard()
                history = dashboard["monitoring"]["runs"]
                concurrent_results = (first_result, second_result)
                self.assertTrue(all(result.status == "success" for result in concurrent_results))
                self.assertEqual([run["mode"] for run in history], ["full", first_mode, second_mode])
                self.assertEqual(len({run["run_id"] for run in history}), 3)
                self.assertEqual(
                    {run["run_id"] for run in history},
                    {baseline.run_id, first_result.run_id, second_result.run_id},
                )
                self.assertTrue(all(run["status"] == "success" for run in history))
                self.assertEqual(sum(result.inserted_records for result in concurrent_results), 1)
                self.assertEqual(
                    sum(result.checkpoint_advanced for result in concurrent_results), 1
                )
                self.assertEqual(engine.checkpoint.full_snapshot_id, "synthetic-snapshot-001")
                self.assertEqual(
                    engine.checkpoint.delta_cursor, "synthetic-delta-cursor-002"
                )
                records = dashboard["records"]
                revision_identities = {
                    (record["object_type"], record["source_record_id"], record["source_revision"])
                    for record in records
                }
                self.assertEqual(len(revision_identities), len(records))
                self.assertEqual(dashboard["monitoring"]["record_versions"], 6)
                balance_revisions = {
                    record["source_revision"]
                    for record in records
                    if record["object_type"] == "inventory_balance"
                }
                self.assertEqual(
                    balance_revisions,
                    {"synthetic-balance-rev-1", "synthetic-balance-rev-2"},
                )


    def test_concurrent_full_failure_then_delta_success_preserves_state_and_diagnostics(self) -> None:
        engine = make_engine()
        baseline = engine.run_full()
        self.assertEqual(baseline.status, "success")
        before = engine.dashboard()
        checkpoint_before = engine.checkpoint

        failing_fixture = fixture_data()
        invalid_row = failing_fixture["full_pages"][1]["records"][0]
        del invalid_row["source_revision"]
        engine.simulator = SyntheticResponseSimulator.from_fixture(failing_fixture)

        (failed_full, successful_delta), state_before_delta = run_mixed_calls_in_order(
            engine, "full", "delta"
        )
        self.assertIsNotNone(state_before_delta)
        self.assertEqual(state_before_delta["checkpoint"], checkpoint_before)
        self.assertEqual(state_before_delta["records"], before["records"])
        self.assertEqual(
            state_before_delta["last_success_at"], before["monitoring"]["last_success_at"]
        )

        self.assertEqual(failed_full.status, "failed")
        self.assertEqual(failed_full.error_code, "source_revision_required_for_sync")
        self.assertEqual(failed_full.inserted_records, 0)
        self.assertFalse(failed_full.checkpoint_advanced)
        self.assertEqual(successful_delta.status, "success")
        self.assertEqual(successful_delta.inserted_records, 1)
        self.assertTrue(successful_delta.checkpoint_advanced)
        self.assertEqual(engine.checkpoint.full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(engine.checkpoint.delta_cursor, "synthetic-delta-cursor-002")

        dashboard = engine.dashboard()
        self.assertEqual(dashboard["monitoring"]["record_versions"], 6)
        revisions = {
            (row["object_type"], row["source_record_id"], row["source_revision"])
            for row in dashboard["records"]
        }
        self.assertEqual(len(revisions), 6)
        history = dashboard["monitoring"]["runs"]
        self.assertEqual([row["mode"] for row in history], ["full", "full", "delta"])
        self.assertEqual([row["status"] for row in history], ["success", "failed", "success"])
        self.assertEqual(len({row["run_id"] for row in history}), 3)
        self.assertEqual(
            {row["run_id"] for row in history},
            {baseline.run_id, failed_full.run_id, successful_delta.run_id},
        )
        self.assertEqual(history[-2]["last_success_at"], before["monitoring"]["last_success_at"])
        self.assertEqual(history[-1]["last_success_at"], successful_delta.observed_at)

    def test_concurrent_delta_failure_then_full_success_preserves_state_and_diagnostics(self) -> None:
        engine = make_engine(failures={("delta", "synthetic-delta-cursor-002"): 3})
        baseline = engine.run_full()
        self.assertEqual(baseline.status, "success")
        before = engine.dashboard()
        checkpoint_before = engine.checkpoint

        (failed_delta, successful_full), state_before_full = run_mixed_calls_in_order(
            engine, "delta", "full"
        )
        self.assertIsNotNone(state_before_full)
        self.assertEqual(state_before_full["checkpoint"], checkpoint_before)
        self.assertEqual(state_before_full["records"], before["records"])
        self.assertEqual(
            state_before_full["last_success_at"], before["monitoring"]["last_success_at"]
        )

        self.assertEqual(failed_delta.status, "failed")
        self.assertEqual(failed_delta.error_code, "simulator_unavailable")
        self.assertEqual(failed_delta.fetched_records, 1)
        self.assertEqual(failed_delta.normalized_records, 1)
        self.assertEqual(failed_delta.inserted_records, 0)
        self.assertFalse(failed_delta.checkpoint_advanced)
        self.assertEqual(successful_full.status, "success")
        self.assertEqual(successful_full.inserted_records, 0)
        self.assertEqual(successful_full.duplicate_records, 5)
        self.assertFalse(successful_full.checkpoint_advanced)
        self.assertEqual(engine.checkpoint.full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(engine.checkpoint.delta_cursor, "synthetic-delta-cursor-001")

        dashboard = engine.dashboard()
        self.assertEqual(dashboard["records"], before["records"])
        self.assertEqual(dashboard["monitoring"]["record_versions"], 5)
        history = dashboard["monitoring"]["runs"]
        self.assertEqual([row["mode"] for row in history], ["full", "delta", "full"])
        self.assertEqual([row["status"] for row in history], ["success", "failed", "success"])
        self.assertEqual(len({row["run_id"] for row in history}), 3)
        self.assertEqual(
            {row["run_id"] for row in history},
            {baseline.run_id, failed_delta.run_id, successful_full.run_id},
        )
        self.assertEqual(history[-2]["last_success_at"], before["monitoring"]["last_success_at"])
        self.assertEqual(history[-1]["last_success_at"], successful_full.observed_at)


    def test_concurrent_full_success_then_delta_failure_preserves_state_and_diagnostics(self) -> None:
        engine = make_engine(failures={("delta", "synthetic-delta-cursor-002"): 3})
        baseline = engine.run_full()
        self.assertEqual(baseline.status, "success")
        before = engine.dashboard()

        (successful_full, failed_delta), state_before_delta = run_mixed_calls_in_order(
            engine, "full", "delta"
        )
        self.assertIsNotNone(state_before_delta)
        self.assertEqual(state_before_delta["records"], before["records"])
        self.assertEqual(
            state_before_delta["checkpoint"].full_snapshot_id, "synthetic-snapshot-001"
        )
        self.assertEqual(
            state_before_delta["checkpoint"].delta_cursor, "synthetic-delta-cursor-001"
        )

        self.assertEqual(successful_full.status, "success")
        self.assertEqual(successful_full.inserted_records, 0)
        self.assertEqual(successful_full.duplicate_records, 5)
        self.assertFalse(successful_full.checkpoint_advanced)
        self.assertEqual(failed_delta.status, "failed")
        self.assertEqual(failed_delta.error_code, "simulator_unavailable")
        self.assertEqual(failed_delta.fetched_records, 1)
        self.assertEqual(failed_delta.normalized_records, 1)
        self.assertEqual(failed_delta.inserted_records, 0)
        self.assertFalse(failed_delta.checkpoint_advanced)

        dashboard = engine.dashboard()
        self.assertEqual(dashboard["records"], state_before_delta["records"])
        self.assertEqual(dashboard["monitoring"]["record_versions"], 5)
        self.assertEqual(engine.checkpoint, state_before_delta["checkpoint"])
        self.assertEqual(
            dashboard["monitoring"]["last_success_at"],
            state_before_delta["last_success_at"],
        )
        history = dashboard["monitoring"]["runs"]
        self.assertEqual([row["mode"] for row in history], ["full", "full", "delta"])
        self.assertEqual([row["status"] for row in history], ["success", "success", "failed"])
        self.assertEqual(len({row["run_id"] for row in history}), 3)
        self.assertEqual(
            {row["run_id"] for row in history},
            {baseline.run_id, successful_full.run_id, failed_delta.run_id},
        )
        self.assertEqual(history[-2]["last_success_at"], successful_full.observed_at)
        self.assertEqual(history[-1]["last_success_at"], successful_full.observed_at)

    def test_concurrent_delta_success_then_full_failure_preserves_state_and_diagnostics(self) -> None:
        engine = make_engine()
        baseline = engine.run_full()
        self.assertEqual(baseline.status, "success")
        failing_fixture = fixture_data()
        invalid_row = failing_fixture["full_pages"][1]["records"][0]
        del invalid_row["source_revision"]
        engine.simulator = SyntheticResponseSimulator.from_fixture(failing_fixture)

        (successful_delta, failed_full), state_before_full = run_mixed_calls_in_order(
            engine, "delta", "full"
        )
        self.assertIsNotNone(state_before_full)
        self.assertEqual(state_before_full["checkpoint"].full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(state_before_full["checkpoint"].delta_cursor, "synthetic-delta-cursor-002")
        self.assertEqual(state_before_full["last_success_at"], successful_delta.observed_at)
        revisions_before_failure = {
            (row["object_type"], row["source_record_id"], row["source_revision"])
            for row in state_before_full["records"]
        }
        self.assertEqual(len(revisions_before_failure), 6)

        self.assertEqual(successful_delta.status, "success")
        self.assertEqual(successful_delta.inserted_records, 1)
        self.assertTrue(successful_delta.checkpoint_advanced)
        self.assertEqual(failed_full.status, "failed")
        self.assertEqual(failed_full.error_code, "source_revision_required_for_sync")
        self.assertEqual(failed_full.inserted_records, 0)
        self.assertFalse(failed_full.checkpoint_advanced)

        dashboard = engine.dashboard()
        self.assertEqual(dashboard["records"], state_before_full["records"])
        self.assertEqual(dashboard["monitoring"]["record_versions"], 6)
        self.assertEqual(engine.checkpoint, state_before_full["checkpoint"])
        self.assertEqual(
            dashboard["monitoring"]["last_success_at"],
            state_before_full["last_success_at"],
        )
        history = dashboard["monitoring"]["runs"]
        self.assertEqual([row["mode"] for row in history], ["full", "delta", "full"])
        self.assertEqual([row["status"] for row in history], ["success", "success", "failed"])
        self.assertEqual(len({row["run_id"] for row in history}), 3)
        self.assertEqual(
            {row["run_id"] for row in history},
            {baseline.run_id, successful_delta.run_id, failed_full.run_id},
        )
        self.assertEqual(history[-2]["last_success_at"], successful_delta.observed_at)
        self.assertEqual(history[-1]["last_success_at"], successful_delta.observed_at)


    def test_concurrent_mixed_syncs_keep_two_tenant_states_isolated(self) -> None:
        registry = SyntheticIntegrationRegistry(fixture=fixture_data())
        tenant_a_id = "tenant-synthetic-a"
        tenant_b_id = "tenant-synthetic-b"
        engine_a = registry.engine_for(tenant_a_id)
        engine_b = registry.engine_for(tenant_b_id)
        self.assertIsNot(engine_a, engine_b)
        self.assertIsNot(engine_a.simulator, engine_b.simulator)
        self.assertNotEqual(engine_a.context.tenant_id, engine_b.context.tenant_id)

        baseline_a = engine_a.run_full()
        baseline_b = engine_b.run_full()
        self.assertEqual(baseline_a.status, "success")
        self.assertEqual(baseline_b.status, "success")
        before_a = engine_a.dashboard()
        before_b = engine_b.dashboard()
        checkpoint_a = engine_a.checkpoint
        checkpoint_b = engine_b.checkpoint

        engine_a.simulator = SyntheticResponseSimulator.from_fixture(
            fixture_data(),
            transient_failures={("delta", "synthetic-delta-cursor-002"): 3},
        )
        tenants_entered = Barrier(2)

        def sync_tenant_a():
            return run_mixed_calls_in_order(
                engine_a, "full", "delta", first_fetch_barrier=tenants_entered
            )

        def sync_tenant_b():
            return run_mixed_calls_in_order(
                engine_b, "delta", "full", first_fetch_barrier=tenants_entered
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            future_a = executor.submit(sync_tenant_a)
            future_b = executor.submit(sync_tenant_b)
            (full_a, delta_a), state_before_delta_a = future_a.result(timeout=30)
            (delta_b, full_b), state_before_full_b = future_b.result(timeout=30)

        self.assertIsNotNone(state_before_delta_a)
        self.assertIsNotNone(state_before_full_b)
        self.assertEqual(state_before_delta_a["records"], before_a["records"])
        self.assertEqual(
            state_before_delta_a["checkpoint"].full_snapshot_id,
            checkpoint_a.full_snapshot_id,
        )
        self.assertEqual(
            state_before_delta_a["checkpoint"].delta_cursor, checkpoint_a.delta_cursor
        )
        self.assertEqual(
            state_before_delta_a["checkpoint"].updated_at, full_a.observed_at
        )
        self.assertEqual(
            state_before_delta_a["last_success_at"], full_a.observed_at
        )
        self.assertEqual(state_before_full_b["checkpoint"].full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(state_before_full_b["checkpoint"].delta_cursor, "synthetic-delta-cursor-002")
        self.assertEqual(state_before_full_b["last_success_at"], delta_b.observed_at)
        self.assertEqual(len(state_before_full_b["records"]), 6)

        self.assertEqual(full_a.status, "success")
        self.assertEqual(delta_a.status, "failed")
        self.assertEqual(delta_a.error_code, "simulator_unavailable")
        self.assertEqual(delta_a.inserted_records, 0)
        self.assertFalse(delta_a.checkpoint_advanced)
        self.assertEqual(delta_b.status, "success")
        self.assertEqual(delta_b.inserted_records, 1)
        self.assertEqual(full_b.status, "success")
        self.assertEqual(full_b.inserted_records, 0)

        dashboard_a = engine_a.dashboard()
        dashboard_b = engine_b.dashboard()
        self.assertEqual(dashboard_a["tenant_id"], tenant_a_id)
        self.assertEqual(dashboard_b["tenant_id"], tenant_b_id)
        self.assertTrue(all(row["tenant_id"] == tenant_a_id for row in dashboard_a["records"]))
        self.assertTrue(all(row["tenant_id"] == tenant_b_id for row in dashboard_b["records"]))
        self.assertEqual(dashboard_a["records"], before_a["records"])
        self.assertEqual(dashboard_a["monitoring"]["record_versions"], 5)
        self.assertEqual(engine_a.checkpoint.full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(engine_a.checkpoint.delta_cursor, "synthetic-delta-cursor-001")
        self.assertEqual(
            dashboard_a["monitoring"]["last_success_at"],
            state_before_delta_a["last_success_at"],
        )
        self.assertEqual(len(dashboard_b["records"]), 6)
        self.assertEqual(dashboard_b["monitoring"]["record_versions"], 6)
        self.assertEqual(engine_b.checkpoint.full_snapshot_id, "synthetic-snapshot-001")
        self.assertEqual(engine_b.checkpoint.delta_cursor, "synthetic-delta-cursor-002")
        self.assertEqual(
            dashboard_b["monitoring"]["last_success_at"], full_b.observed_at
        )
        self.assertEqual(
            {
                row["source_revision"]
                for row in dashboard_a["records"]
                if row["object_type"] == "inventory_balance"
            },
            {"synthetic-balance-rev-1"},
        )
        self.assertEqual(
            {
                row["source_revision"]
                for row in dashboard_b["records"]
                if row["object_type"] == "inventory_balance"
            },
            {"synthetic-balance-rev-1", "synthetic-balance-rev-2"},
        )

        history_a = dashboard_a["monitoring"]["runs"]
        history_b = dashboard_b["monitoring"]["runs"]
        run_ids_a = [row["run_id"] for row in history_a]
        run_ids_b = [row["run_id"] for row in history_b]
        # Run IDs are local to an engine. Identical IDs across tenants are expected;
        # each tenant's separate history must retain its own diagnostic payload.
        self.assertEqual(
            run_ids_a,
            ["synthetic-run-000001", "synthetic-run-000002", "synthetic-run-000003"],
        )
        self.assertEqual(run_ids_b, run_ids_a)
        self.assertEqual([row["status"] for row in history_a], ["success", "success", "failed"])
        self.assertEqual([row["status"] for row in history_b], ["success", "success", "success"])
        self.assertEqual([row["mode"] for row in history_a], ["full", "full", "delta"])
        self.assertEqual([row["mode"] for row in history_b], ["full", "delta", "full"])
        self.assertNotEqual(history_a[1], history_b[1])
        self.assertNotEqual(history_a[2], history_b[2])
        self.assertEqual(
            {row["run_id"] for row in history_a},
            {baseline_a.run_id, full_a.run_id, delta_a.run_id},
        )
        self.assertEqual(
            {row["run_id"] for row in history_b},
            {baseline_b.run_id, delta_b.run_id, full_b.run_id},
        )
        self.assertEqual(history_a[-1]["last_success_at"], full_a.observed_at)
        self.assertEqual(history_b[-1]["last_success_at"], full_b.observed_at)

if __name__ == "__main__":
    unittest.main()
