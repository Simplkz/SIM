from __future__ import annotations

import hashlib
import os
import secrets
import unittest
from uuid import UUID, uuid4

import psycopg

from sima.audit import append_audit_outbox
from sima.config import Settings
from sima.outbox import OutboxWorkerStore
from sima.worker import OutboxDispatcher, OutboxHandlerError
from sima.sessions import SessionStore


MIGRATOR_URL = os.environ.get("SIMA_TEST_DATABASE_URL", "").strip()
APP_URL = os.environ.get("SIMA_TEST_APP_DATABASE_URL", "").strip()
WORKER_URL = os.environ.get("SIMA_TEST_WORKER_DATABASE_URL", "").strip()


@unittest.skipUnless(
    MIGRATOR_URL and APP_URL and WORKER_URL,
    "synthetic migrator, app, and worker database URLs are required",
)
class AuditOutboxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with psycopg.connect(MIGRATOR_URL) as admin:
            admin.execute(
                """
                CREATE TABLE sima_cp008_test_effects (
                    id uuid PRIMARY KEY,
                    tenant_id uuid NOT NULL,
                    user_id uuid NOT NULL,
                    value text NOT NULL
                )
                """
            )
            admin.execute("ALTER TABLE sima_cp008_test_effects ENABLE ROW LEVEL SECURITY")
            admin.execute("ALTER TABLE sima_cp008_test_effects FORCE ROW LEVEL SECURITY")
            admin.execute(
                """
                CREATE POLICY sima_cp008_test_effects_app
                ON sima_cp008_test_effects TO sima_app
                USING (
                    tenant_id = NULLIF(current_setting('sima.tenant_id', true), '')::uuid
                    AND user_id = NULLIF(current_setting('sima.user_id', true), '')::uuid
                )
                WITH CHECK (
                    tenant_id = NULLIF(current_setting('sima.tenant_id', true), '')::uuid
                    AND user_id = NULLIF(current_setting('sima.user_id', true), '')::uuid
                )
                """
            )
            admin.execute(
                """
                CREATE POLICY sima_cp008_test_effects_migrator_all
                ON sima_cp008_test_effects TO sima_migrator
                USING (true)
                WITH CHECK (true)
                """
            )
            admin.execute(
                "GRANT SELECT, INSERT ON sima_cp008_test_effects TO sima_app"
            )
            admin.execute(
                """
                CREATE POLICY sima_cp008_test_effects_worker
                ON sima_cp008_test_effects TO sima_worker
                USING (
                    tenant_id = NULLIF(current_setting('sima.tenant_id', true), '')::uuid
                )
                WITH CHECK (
                    tenant_id = NULLIF(current_setting('sima.tenant_id', true), '')::uuid
                )
                """
            )
            admin.execute(
                "GRANT SELECT, UPDATE ON sima_cp008_test_effects TO sima_worker"
            )

    @classmethod
    def tearDownClass(cls) -> None:
        with psycopg.connect(MIGRATOR_URL) as admin:
            admin.execute("DROP TABLE sima_cp008_test_effects")

    def setUp(self) -> None:
        self.tenant_a, self.tenant_b = uuid4(), uuid4()
        self.user_a, self.user_b = uuid4(), uuid4()
        self.entity_a, self.entity_b = uuid4(), uuid4()
        self.session_token = secrets.token_urlsafe(32)
        self.session_token_b = secrets.token_urlsafe(32)
        self.session_hash = hashlib.sha256(self.session_token.encode("ascii")).digest()
        self.session_hash_b = hashlib.sha256(self.session_token_b.encode("ascii")).digest()
        self.admin = psycopg.connect(MIGRATOR_URL)
        self.app = psycopg.connect(APP_URL)
        self.worker = psycopg.connect(WORKER_URL)
        self.addCleanup(self._cleanup)
        self.admin.execute(
            "INSERT INTO tenants (id, display_name) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, "Synthetic audit tenant A", self.tenant_b, "Synthetic audit tenant B"),
        )
        self.admin.execute("INSERT INTO users (id) VALUES (%s), (%s)", (self.user_a, self.user_b))
        self.admin.execute(
            "INSERT INTO legal_entities (id, tenant_id, display_name) "
            "VALUES (%s, %s, %s), (%s, %s, %s)",
            (self.entity_a, self.tenant_a, "Synthetic audit entity A",
             self.entity_b, self.tenant_b, "Synthetic audit entity B"),
        )
        self.admin.execute(
            "INSERT INTO memberships (tenant_id, user_id) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, self.user_a, self.tenant_b, self.user_b),
        )
        self.admin.execute(
            "INSERT INTO membership_legal_entity_scopes (tenant_id, user_id, legal_entity_id) "
            "VALUES (%s, %s, %s), (%s, %s, %s)",
            (self.tenant_a, self.user_a, self.entity_a,
             self.tenant_b, self.user_b, self.entity_b),
        )
        self.admin.execute(
            "INSERT INTO app_sessions (user_id, session_hash, expires_at) "
            "VALUES (%s, %s, now() + interval '1 hour'), (%s, %s, now() + interval '1 hour')",
            (self.user_a, self.session_hash, self.user_b, self.session_hash_b),
        )
        self.admin.commit()
        settings = Settings(environment="test", log_level="INFO", database_url=APP_URL)
        self.sessions = SessionStore(settings)

    def _cleanup(self) -> None:
        for name in ("worker", "app"):
            connection = getattr(self, name, None)
            if connection is not None:
                connection.close()
        if getattr(self, "admin", None) is None:
            return
        self.admin.rollback()
        self.admin.execute(
            "DELETE FROM inbox_events WHERE tenant_id IN (%s, %s)",
            (self.tenant_a, self.tenant_b),
        )
        self.admin.execute(
            "DELETE FROM outbox_events WHERE tenant_id IN (%s, %s)",
            (self.tenant_a, self.tenant_b),
        )
        self.admin.execute("ALTER TABLE audit_events DISABLE TRIGGER audit_events_append_only")
        self.admin.execute(
            "DELETE FROM audit_events WHERE tenant_id IN (%s, %s)",
            (self.tenant_a, self.tenant_b),
        )
        self.admin.execute("ALTER TABLE audit_events ENABLE TRIGGER audit_events_append_only")
        self.admin.execute(
            "DELETE FROM sima_cp008_test_effects WHERE tenant_id IN (%s, %s)",
            (self.tenant_a, self.tenant_b),
        )
        self.admin.execute("DELETE FROM tenants WHERE id IN (%s, %s)", (self.tenant_a, self.tenant_b))
        self.admin.execute("DELETE FROM users WHERE id IN (%s, %s)", (self.user_a, self.user_b))
        self.admin.commit()
        self.admin.close()

    def _append(
        self,
        *,
        tenant_id: UUID | None = None,
        token: str | None = None,
        event_key: UUID | None = None,
        request_id: UUID | None = None,
        subject_id: UUID | None = None,
        legal_entity_id: UUID | None = None,
    ):
        selected_tenant = tenant_id or self.tenant_a
        selected_token = token or (
            self.session_token_b if selected_tenant == self.tenant_b else self.session_token
        )
        with self.sessions.tenant_transaction(
            selected_token, str(selected_tenant)
        ) as (connection, _context):
            return append_audit_outbox(
                connection,
                event_key=event_key or uuid4(),
                request_id=request_id or uuid4(),
                event_type="test.effect.recorded",
                subject_type="test_effect",
                subject_id=subject_id or uuid4(),
                legal_entity_id=legal_entity_id,
            )

    def test_domain_effect_and_audit_outbox_commit_together_and_dedupe(self) -> None:
        event_key, request_id, effect_id = uuid4(), uuid4(), uuid4()
        with self.sessions.tenant_transaction(
            self.session_token, str(self.tenant_a)
        ) as (connection, _context):
            connection.execute(
                "INSERT INTO sima_cp008_test_effects (id, tenant_id, user_id, value) "
                "VALUES (%s, %s, %s, %s)",
                (effect_id, self.tenant_a, self.user_a, "synthetic"),
            )
            first = append_audit_outbox(
                connection, event_key=event_key, request_id=request_id,
                event_type="test.effect.recorded", subject_type="test_effect",
                subject_id=effect_id, legal_entity_id=self.entity_a,
            )
            second = append_audit_outbox(
                connection, event_key=event_key, request_id=request_id,
                event_type="test.effect.recorded", subject_type="test_effect",
                subject_id=effect_id, legal_entity_id=self.entity_a,
            )
            self.assertTrue(first.created)
            self.assertFalse(second.created)
            self.assertEqual(first.audit_event_id, second.audit_event_id)
            self.assertEqual(first.outbox_event_id, second.outbox_event_id)
            self.assertEqual(
                connection.execute(
                    "SELECT count(*) FROM audit_events WHERE tenant_id = %s",
                    (self.tenant_a,),
                ).fetchone()[0],
                1,
            )
        outbox = self.admin.execute(
            "SELECT status, request_id FROM outbox_events WHERE id = %s",
            (first.outbox_event_id,),
        ).fetchone()
        effect = self.admin.execute(
            "SELECT tenant_id, user_id FROM sima_cp008_test_effects WHERE id = %s",
            (effect_id,),
        ).fetchone()
        self.assertEqual(outbox, ("pending", request_id))
        self.assertEqual(effect, (self.tenant_a, self.user_a))

    def test_idempotency_key_reuse_with_different_event_is_rejected(self) -> None:
        event_key, request_id, subject_id = uuid4(), uuid4(), uuid4()
        self._append(event_key=event_key, request_id=request_id, subject_id=subject_id)
        with self.assertRaises(psycopg.errors.InvalidParameterValue):
            self._append(
                event_key=event_key, request_id=request_id, subject_id=uuid4()
            )

    def test_transaction_rollback_removes_effect_audit_and_outbox(self) -> None:
        event_key, effect_id = uuid4(), uuid4()
        with self.assertRaisesRegex(RuntimeError, "synthetic rollback"):
            with self.sessions.tenant_transaction(
                self.session_token, str(self.tenant_a)
            ) as (connection, _context):
                connection.execute(
                    "INSERT INTO sima_cp008_test_effects (id, tenant_id, user_id, value) "
                    "VALUES (%s, %s, %s, %s)",
                    (effect_id, self.tenant_a, self.user_a, "rolled back"),
                )
                append_audit_outbox(
                    connection, event_key=event_key, request_id=uuid4(),
                    event_type="test.effect.recorded", subject_type="test_effect",
                    subject_id=effect_id,
                )
                raise RuntimeError("synthetic rollback")
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM audit_events WHERE tenant_id = %s AND event_key = %s",
                (self.tenant_a, event_key),
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM outbox_events WHERE tenant_id = %s",
                (self.tenant_a,),
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM sima_cp008_test_effects WHERE id = %s",
                (effect_id,),
            ).fetchone()[0],
            0,
        )

    def test_spoofed_tenant_or_unscoped_entity_cannot_append_event(self) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            with self.sessions.tenant_transaction(
                self.session_token, str(self.tenant_a)
            ) as (connection, _context):
                connection.execute("SELECT set_config('sima.tenant_id', %s, true)",
                                   (str(self.tenant_b),))
                append_audit_outbox(
                    connection, event_key=uuid4(), request_id=uuid4(),
                    event_type="test.effect.recorded", subject_type="test_effect",
                    subject_id=uuid4(),
                )
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._append(legal_entity_id=self.entity_b)

    def test_audit_read_is_tenant_scoped_and_app_has_no_mutation_or_outbox_access(self) -> None:
        own = self._append(legal_entity_id=self.entity_a)
        self._append(tenant_id=self.tenant_b, legal_entity_id=self.entity_b)
        with self.sessions.tenant_transaction(
            self.session_token, str(self.tenant_a)
        ) as (connection, _context):
            visible = connection.execute("SELECT id FROM audit_events").fetchall()
            self.assertEqual([row[0] for row in visible], [own.audit_event_id])
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self.app.execute("SELECT id FROM outbox_events")
        self.app.rollback()
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self.app.execute(
                "INSERT INTO audit_events (tenant_id, event_key, request_id, actor_user_id, "
                "event_type, subject_type, subject_id) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (self.tenant_a, uuid4(), uuid4(), self.user_a,
                 "test.effect.recorded", "test_effect", uuid4()),
            )
        self.app.rollback()

    def test_audit_update_is_rejected_even_for_migration_role(self) -> None:
        receipt = self._append()
        with self.assertRaises(psycopg.Error):
            self.admin.execute(
                "UPDATE audit_events SET event_type = %s WHERE id = %s",
                ("test.effect.changed", receipt.audit_event_id),
            )
        self.admin.rollback()
        self.assertEqual(
            self.admin.execute(
                "SELECT event_type FROM audit_events WHERE id = %s",
                (receipt.audit_event_id,),
            ).fetchone()[0],
            "test.effect.recorded",
        )

    def test_worker_retry_inbox_dedupe_progress_and_completion(self) -> None:
        receipt = self._append()
        claimed = OutboxWorkerStore.claim(self.worker, limit=10, lease_seconds=60)
        self.assertEqual([item.id for item in claimed], [receipt.outbox_event_id])
        first = claimed[0]
        self.assertTrue(OutboxWorkerStore.set_progress(
            self.worker, first.id, first.lease_token, 30
        ))
        self.assertTrue(OutboxWorkerStore.fail(
            self.worker, first.id, first.lease_token,
            error_code="temporary_failure", retry_delay_seconds=0,
        ))
        self.worker.commit()
        self.admin.execute(
            "UPDATE outbox_events SET available_at = now() - interval '1 second' WHERE id = %s",
            (receipt.outbox_event_id,),
        )
        self.admin.commit()

        claimed_again = OutboxWorkerStore.claim(self.worker, limit=10, lease_seconds=60)
        self.assertEqual(len(claimed_again), 1)
        second = claimed_again[0]
        self.assertEqual(second.attempt_count, 2)
        self.assertTrue(OutboxWorkerStore.set_progress(
            self.worker, second.id, second.lease_token, 80
        ))
        self.assertTrue(OutboxWorkerStore.record_inbox(
            self.worker, "synthetic.consumer", second.id, second.lease_token
        ))
        self.assertFalse(OutboxWorkerStore.record_inbox(
            self.worker, "synthetic.consumer", second.id, second.lease_token
        ))
        self.assertTrue(OutboxWorkerStore.complete(
            self.worker, second.id, second.lease_token
        ))
        self.worker.commit()
        self.assertEqual(
            self.admin.execute(
                "SELECT status, attempt_count, progress_percent, last_error_code "
                "FROM outbox_events WHERE id = %s",
                (receipt.outbox_event_id,),
            ).fetchone(),
            ("delivered", 2, 100, None),
        )

    def _worker_connection(self) -> psycopg.Connection:
        return psycopg.connect(WORKER_URL)

    def _apply_synthetic_effect(
        self, connection: psycopg.Connection, event
    ) -> None:
        if event.subject_type != "test_effect":
            raise OutboxHandlerError("unsupported_subject")
        connection.execute(
            "SELECT set_config('sima.tenant_id', %s, true)",
            (str(event.tenant_id),),
        )
        row = connection.execute(
            "UPDATE sima_cp008_test_effects SET value = 'handled' "
            "WHERE id = %s AND tenant_id = %s RETURNING id",
            (event.subject_id, event.tenant_id),
        ).fetchone()
        if row is None:
            raise OutboxHandlerError("subject_not_found")

    def test_dispatcher_connects_synthetic_command_retry_and_inbox_replay(self) -> None:
        effect_id, event_key, request_id = uuid4(), uuid4(), uuid4()
        with self.sessions.tenant_transaction(
            self.session_token, str(self.tenant_a)
        ) as (connection, _context):
            connection.execute(
                "INSERT INTO sima_cp008_test_effects (id, tenant_id, user_id, value) "
                "VALUES (%s, %s, %s, %s)",
                (effect_id, self.tenant_a, self.user_a, "created"),
            )
            receipt = append_audit_outbox(
                connection,
                event_key=event_key,
                request_id=request_id,
                event_type="test.effect.recorded",
                subject_type="test_effect",
                subject_id=effect_id,
                legal_entity_id=self.entity_a,
            )

        attempts: list[str] = []

        def crash_after_effect(connection, event) -> None:
            attempts.append("crash")
            self._apply_synthetic_effect(connection, event)
            raise RuntimeError("synthetic failure details must not be persisted")

        crashing = OutboxDispatcher(
            {("test.effect.recorded", 1): crash_after_effect},
            consumer_name="synthetic.effect-handler",
            retry_delay_seconds=0,
        )
        failed = crashing.run_once(self._worker_connection)
        self.assertEqual(
            (failed.claimed, failed.completed, failed.failed, failed.lease_lost),
            (1, 0, 1, 0),
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT status, last_error_code FROM outbox_events WHERE id = %s",
                (receipt.outbox_event_id,),
            ).fetchone(),
            ("pending", "handler_failed"),
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT value FROM sima_cp008_test_effects WHERE id = %s",
                (effect_id,),
            ).fetchone()[0],
            "created",
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM inbox_events WHERE outbox_event_id = %s",
                (receipt.outbox_event_id,),
            ).fetchone()[0],
            0,
        )

        def handle(connection, event) -> None:
            attempts.append("handled")
            self._apply_synthetic_effect(connection, event)

        dispatcher = OutboxDispatcher(
            {("test.effect.recorded", 1): handle},
            consumer_name="synthetic.effect-handler",
            retry_delay_seconds=0,
        )
        delivered = dispatcher.run_once(self._worker_connection)
        self.assertEqual((delivered.claimed, delivered.completed, delivered.failed), (1, 1, 0))
        self.assertEqual(
            self.admin.execute(
                "SELECT status, progress_percent FROM outbox_events WHERE id = %s",
                (receipt.outbox_event_id,),
            ).fetchone(),
            ("delivered", 100),
        )

        # Simulate an at-least-once queue replay against the same durable inbox key.
        self.admin.execute(
            "UPDATE outbox_events SET status = 'pending', attempt_count = 0, "
            "progress_percent = 0, available_at = now(), delivered_at = NULL, "
            "last_error_code = NULL WHERE id = %s",
            (receipt.outbox_event_id,),
        )
        self.admin.commit()
        replay = dispatcher.run_once(self._worker_connection)
        self.assertEqual(
            (replay.claimed, replay.completed, replay.deduplicated, replay.failed),
            (1, 1, 1, 0),
        )
        self.assertEqual(attempts, ["crash", "handled"])
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*), min(value) FROM sima_cp008_test_effects WHERE id = %s",
                (effect_id,),
            ).fetchone(),
            (1, "handled"),
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM inbox_events WHERE outbox_event_id = %s",
                (receipt.outbox_event_id,),
            ).fetchone()[0],
            1,
        )

    def test_dispatcher_rejects_unregistered_event_version(self) -> None:
        receipt = self._append()
        self.admin.execute(
            "UPDATE outbox_events SET event_version = 2 WHERE id = %s",
            (receipt.outbox_event_id,),
        )
        self.admin.commit()
        calls: list[str] = []

        def handle(connection, event) -> None:
            calls.append("called")

        dispatcher = OutboxDispatcher(
            {("test.effect.recorded", 1): handle},
            consumer_name="synthetic.effect-handler",
            retry_delay_seconds=0,
        )
        result = dispatcher.run_once(self._worker_connection)
        self.assertEqual((result.claimed, result.completed, result.failed), (1, 0, 1))
        self.assertEqual(calls, [])
        self.assertEqual(
            self.admin.execute(
                "SELECT status, last_error_code FROM outbox_events WHERE id = %s",
                (receipt.outbox_event_id,),
            ).fetchone(),
            ("pending", "handler_not_registered"),
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM inbox_events WHERE outbox_event_id = %s",
                (receipt.outbox_event_id,),
            ).fetchone()[0],
            0,
        )

    def test_dispatch_handler_cannot_mutate_another_tenant_effect(self) -> None:
        effect_id = uuid4()
        with self.sessions.tenant_transaction(
            self.session_token, str(self.tenant_a)
        ) as (connection, _context):
            connection.execute(
                "INSERT INTO sima_cp008_test_effects (id, tenant_id, user_id, value) "
                "VALUES (%s, %s, %s, %s)",
                (effect_id, self.tenant_a, self.user_a, "tenant-a"),
            )
        foreign_event = self._append(
            tenant_id=self.tenant_b,
            legal_entity_id=self.entity_b,
            subject_id=effect_id,
        )
        dispatcher = OutboxDispatcher(
            {("test.effect.recorded", 1): self._apply_synthetic_effect},
            consumer_name="synthetic.effect-handler",
            retry_delay_seconds=0,
        )
        result = dispatcher.run_once(self._worker_connection)
        self.assertEqual((result.claimed, result.completed, result.failed), (1, 0, 1))
        self.assertEqual(
            self.admin.execute(
                "SELECT value FROM sima_cp008_test_effects WHERE id = %s",
                (effect_id,),
            ).fetchone()[0],
            "tenant-a",
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT status, last_error_code FROM outbox_events WHERE id = %s",
                (foreign_event.outbox_event_id,),
            ).fetchone(),
            ("pending", "subject_not_found"),
        )

    def test_max_attempts_dead_letter_and_migrator_only_retry(self) -> None:
        receipt = self._append()
        self.admin.execute(
            "UPDATE outbox_events SET attempt_count = 4 WHERE id = %s",
            (receipt.outbox_event_id,),
        )
        self.admin.commit()
        claimed = OutboxWorkerStore.claim(self.worker, limit=10, lease_seconds=60)
        self.assertEqual(len(claimed), 1)
        item = claimed[0]
        self.assertEqual(item.attempt_count, 5)
        self.assertTrue(OutboxWorkerStore.fail(
            self.worker, item.id, item.lease_token,
            error_code="retry_limit", retry_delay_seconds=0,
        ))
        self.worker.commit()
        self.assertEqual(
            self.admin.execute(
                "SELECT status, last_error_code FROM outbox_events WHERE id = %s",
                (receipt.outbox_event_id,),
            ).fetchone(),
            ("dead", "retry_limit"),
        )
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self.worker.execute(
                "SELECT public.sima_retry_dead_outbox_event(%s)",
                (receipt.outbox_event_id,),
            )
        self.worker.rollback()
        self.assertTrue(
            self.admin.execute(
                "SELECT public.sima_retry_dead_outbox_event(%s)",
                (receipt.outbox_event_id,),
            ).fetchone()[0]
        )
        self.admin.commit()
        retried = OutboxWorkerStore.claim(self.worker, limit=10, lease_seconds=60)
        self.assertEqual(len(retried), 1)
        self.assertEqual(retried[0].attempt_count, 1)
        self.assertTrue(OutboxWorkerStore.complete(
            self.worker, retried[0].id, retried[0].lease_token
        ))
        self.worker.commit()


if __name__ == "__main__":
    unittest.main()
