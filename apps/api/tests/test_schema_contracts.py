from __future__ import annotations

import os
import unittest
from uuid import uuid4

import psycopg
from psycopg.errors import ForeignKeyViolation, UniqueViolation


DATABASE_URL = os.environ.get("SIMA_TEST_DATABASE_URL", "").strip()


@unittest.skipUnless(DATABASE_URL, "SIMA_TEST_DATABASE_URL is not configured")
class TenantSchemaContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = psycopg.connect(DATABASE_URL)
        self.tenant_a = uuid4()
        self.tenant_b = uuid4()
        self.user_a = uuid4()
        self.user_b = uuid4()
        self.entity_a = uuid4()
        self.entity_b = uuid4()

        self.connection.execute(
            "INSERT INTO tenants (id, display_name) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, "SIMA synthetic workspace",
             self.tenant_b, "SIMA synthetic workspace"),
        )
        self.connection.execute(
            "INSERT INTO users (id) VALUES (%s), (%s)", (self.user_a, self.user_b)
        )
        self.connection.execute(
            "INSERT INTO legal_entities (id, tenant_id, display_name) "
            "VALUES (%s, %s, %s), (%s, %s, %s)",
            (self.entity_a, self.tenant_a, "Synthetic Trading Ltd",
             self.entity_b, self.tenant_b, "Synthetic Trading Ltd"),
        )
        self.connection.execute(
            "INSERT INTO memberships (tenant_id, user_id) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, self.user_a, self.tenant_b, self.user_b),
        )
        self.connection.execute(
            "INSERT INTO membership_legal_entity_scopes "
            "(tenant_id, user_id, legal_entity_id) VALUES (%s, %s, %s), (%s, %s, %s)",
            (self.tenant_a, self.user_a, self.entity_a,
             self.tenant_b, self.user_b, self.entity_b),
        )

    def tearDown(self) -> None:
        self.connection.rollback()
        self.connection.close()

    def test_app_role_is_nonprivileged_read_only_and_has_no_secret_table_access(self) -> None:
        row = self.connection.execute(
            """
            SELECT
              (SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls
                 FROM pg_roles WHERE rolname = 'sima_app'),
              has_schema_privilege('sima_app', 'public', 'CREATE'),
              has_table_privilege('sima_app', 'public.tenants', 'SELECT'),
              has_table_privilege('sima_app', 'public.tenants', 'INSERT'),
              has_table_privilege('sima_app', 'public.app_sessions', 'SELECT'),
              has_schema_privilege('sima_migrator', 'public', 'CREATE'),
              (SELECT pg_get_userbyid(nspowner) = 'sima_migrator'
                 FROM pg_namespace WHERE nspname = 'public')
            """
        ).fetchone()
        self.assertEqual(row, (False, False, True, False, False, True, True))

    def test_same_labels_are_allowed_across_tenants(self) -> None:
        count = self.connection.execute(
            "SELECT count(*) FROM tenants WHERE display_name = %s",
            ("SIMA synthetic workspace",),
        ).fetchone()[0]
        self.assertEqual(count, 2)

    def test_membership_cannot_reference_another_tenants_entity(self) -> None:
        with self.assertRaises(ForeignKeyViolation):
            with self.connection.transaction():
                self.connection.execute(
                    "INSERT INTO membership_legal_entity_scopes "
                    "(tenant_id, user_id, legal_entity_id) VALUES (%s, %s, %s)",
                    (self.tenant_a, self.user_a, self.entity_b),
                )

    def test_entity_scope_requires_a_membership_in_the_same_tenant(self) -> None:
        with self.assertRaises(ForeignKeyViolation):
            with self.connection.transaction():
                self.connection.execute(
                    "INSERT INTO membership_legal_entity_scopes "
                    "(tenant_id, user_id, legal_entity_id) VALUES (%s, %s, %s)",
                    (self.tenant_a, self.user_b, self.entity_a),
                )

    def test_duplicate_membership_is_rejected(self) -> None:
        with self.assertRaises(UniqueViolation):
            with self.connection.transaction():
                self.connection.execute(
                    "INSERT INTO memberships (tenant_id, user_id) VALUES (%s, %s)",
                    (self.tenant_a, self.user_a),
                )

    def test_empty_tenant_label_is_rejected(self) -> None:
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.connection.transaction():
                self.connection.execute(
                    "INSERT INTO tenants (display_name) VALUES (%s)", ("   ",)
                )


if __name__ == "__main__":
    unittest.main()
