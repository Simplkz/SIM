from __future__ import annotations

import os
import unittest
from uuid import uuid4

import psycopg


MIGRATOR_URL = os.environ.get("SIMA_TEST_DATABASE_URL", "").strip()
APP_URL = os.environ.get("SIMA_TEST_APP_DATABASE_URL", "").strip()


@unittest.skipUnless(MIGRATOR_URL and APP_URL, "synthetic migrator and app database URLs are required")
class TenantRlsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tenant_a, self.tenant_b = uuid4(), uuid4()
        self.user_a, self.user_b = uuid4(), uuid4()
        self.entity_a, self.entity_a_unscoped, self.entity_b = uuid4(), uuid4(), uuid4()
        self.addCleanup(self._cleanup)
        self.admin = psycopg.connect(MIGRATOR_URL)
        self.app = psycopg.connect(APP_URL)
        self.admin.execute(
            "INSERT INTO tenants (id, display_name) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, "Synthetic A", self.tenant_b, "Synthetic B"),
        )
        self.admin.execute("INSERT INTO users (id) VALUES (%s), (%s)", (self.user_a, self.user_b))
        self.admin.execute(
            "INSERT INTO legal_entities (id, tenant_id, display_name) "
            "VALUES (%s, %s, %s), (%s, %s, %s), (%s, %s, %s)",
            (self.entity_a, self.tenant_a, "Synthetic Entity A",
             self.entity_a_unscoped, self.tenant_a, "Synthetic Entity A unscoped",
             self.entity_b, self.tenant_b, "Synthetic Entity B"),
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
        self.admin.commit()

    def _cleanup(self) -> None:
        if hasattr(self, "app"):
            self.app.close()
        if hasattr(self, "admin"):
            self.admin.rollback()
            self.admin.execute("DELETE FROM tenants WHERE id IN (%s, %s)", (self.tenant_a, self.tenant_b))
            self.admin.execute("DELETE FROM users WHERE id IN (%s, %s)", (self.user_a, self.user_b))
            self.admin.commit()
            self.admin.close()

    def _set_context(self, user_id, tenant_id=None) -> None:
        self.app.execute("SELECT set_config('sima.user_id', %s, true)", (str(user_id),))
        if tenant_id is not None:
            self.app.execute("SELECT set_config('sima.tenant_id', %s, true)", (str(tenant_id),))

    def test_valid_context_reads_only_member_tenant_and_scoped_entity(self) -> None:
        self._set_context(self.user_a, self.tenant_a)
        tenants = self.app.execute("SELECT id FROM tenants ORDER BY id").fetchall()
        entities = self.app.execute("SELECT id FROM legal_entities").fetchall()
        self.assertEqual([row[0] for row in tenants], [self.tenant_a])
        self.assertEqual([row[0] for row in entities], [self.entity_a])
        self.assertNotIn(self.entity_a_unscoped, [row[0] for row in entities])

    def test_missing_context_fails_closed(self) -> None:
        counts = self.app.execute(
            "SELECT (SELECT count(*) FROM tenants), "
            "(SELECT count(*) FROM memberships), "
            "(SELECT count(*) FROM legal_entities)"
        ).fetchone()
        self.assertEqual(counts, (0, 0, 0))

    def test_changing_tenant_context_does_not_reveal_another_tenant(self) -> None:
        self._set_context(self.user_a, self.tenant_b)
        tenant = self.app.execute("SELECT id FROM tenants WHERE id = %s", (self.tenant_b,)).fetchall()
        memberships = self.app.execute(
            "SELECT tenant_id FROM memberships ORDER BY tenant_id"
        ).fetchall()
        entities = self.app.execute(
            "SELECT id FROM legal_entities WHERE id = %s", (self.entity_b,)
        ).fetchall()
        self.assertEqual(tenant, [])
        self.assertEqual([row[0] for row in memberships], [self.tenant_a])
        self.assertEqual(entities, [])

    def test_transaction_local_context_does_not_leak_after_commit(self) -> None:
        self._set_context(self.user_a, self.tenant_a)
        self.assertEqual(self.app.execute("SELECT count(*) FROM tenants").fetchone()[0], 1)
        self.app.commit()
        self.assertEqual(self.app.execute("SELECT count(*) FROM tenants").fetchone()[0], 0)

    def test_application_role_cannot_write_memberships(self) -> None:
        self._set_context(self.user_a, self.tenant_a)
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self.app.execute(
                "INSERT INTO memberships (tenant_id, user_id) VALUES (%s, %s)",
                (self.tenant_a, uuid4()),
            )
        self.app.rollback()


if __name__ == "__main__":
    unittest.main()
