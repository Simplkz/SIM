from __future__ import annotations

import os
import unittest
from uuid import uuid4

import psycopg
from psycopg.errors import ForeignKeyViolation, InsufficientPrivilege, ObjectNotInPrerequisiteState, SerializationFailure, UniqueViolation


MIGRATOR_URL = os.environ.get("SIMA_TEST_DATABASE_URL", "").strip()
APP_URL = os.environ.get("SIMA_TEST_APP_DATABASE_URL", "").strip()


@unittest.skipUnless(
    MIGRATOR_URL and APP_URL,
    "synthetic migrator and app database URLs are required",
)
class CatalogDatabaseContracts(unittest.TestCase):
    def setUp(self) -> None:
        self.tenant_a, self.tenant_b = uuid4(), uuid4()
        self.user_a, self.user_b = uuid4(), uuid4()
        self.category_a, self.category_b = uuid4(), uuid4()
        self.product_a, self.product_b = uuid4(), uuid4()
        self.addCleanup(self._cleanup)
        self.admin = psycopg.connect(MIGRATOR_URL)
        self.app = psycopg.connect(APP_URL)
        self.admin.execute(
            "INSERT INTO public.tenants (id, display_name) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, "SIMA synthetic catalog A", self.tenant_b, "SIMA synthetic catalog B"),
        )
        self.admin.execute(
            "INSERT INTO public.users (id) VALUES (%s), (%s)", (self.user_a, self.user_b)
        )
        self.admin.execute(
            "INSERT INTO public.memberships (tenant_id, user_id) VALUES (%s, %s), (%s, %s)",
            (self.tenant_a, self.user_a, self.tenant_b, self.user_b),
        )
        self.admin.commit()
        self._insert_category(self.tenant_a, self.user_a, self.category_a, "Synthetic A")
        self._insert_category(self.tenant_b, self.user_b, self.category_b, "Synthetic B")
        self._insert_product(
            self.tenant_a, self.user_a, self.product_a, self.category_a,
            "00042", "4006381333931",
        )
        self._insert_product(
            self.tenant_b, self.user_b, self.product_b, self.category_b,
            "00042", "4006381333931",
        )

    def _set_context(self, connection: psycopg.Connection, tenant_id, user_id) -> None:
        connection.execute("SELECT set_config('sima.tenant_id', %s, true)", (str(tenant_id),))
        connection.execute("SELECT set_config('sima.user_id', %s, true)", (str(user_id),))

    def _insert_category(self, tenant_id, user_id, category_id, name: str) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, tenant_id, user_id)
            self.admin.execute(
                "INSERT INTO public.catalog_categories (tenant_id, id, name) VALUES (%s, %s, %s)",
                (tenant_id, category_id, name),
            )

    def _insert_product(
        self, tenant_id, user_id, product_id, category_id,
        internal_code: str | None, gtin: str | None,
    ) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, tenant_id, user_id)
            self.admin.execute(
                """
                INSERT INTO public.catalog_products
                    (tenant_id, id, internal_code, name, category_id, base_unit_code, gtin)
                VALUES (%s, %s, %s, %s, %s, 'EA', %s)
                """,
                (tenant_id, product_id, internal_code, f"Synthetic product {product_id}",
                 category_id, gtin),
            )

    def _cleanup(self) -> None:
        if hasattr(self, "app"):
            self.app.close()
        if hasattr(self, "admin"):
            self.admin.rollback()
            self.admin.close()
        if not hasattr(self, "tenant_a"):
            return
        cleanup = psycopg.connect(MIGRATOR_URL)
        try:
            with cleanup.transaction():
                cleanup.execute(
                    "ALTER TABLE public.catalog_category_revisions DISABLE TRIGGER USER"
                )
                cleanup.execute("ALTER TABLE public.catalog_categories DISABLE TRIGGER USER")
                cleanup.execute(
                    "ALTER TABLE public.catalog_product_revisions DISABLE TRIGGER USER"
                )
                cleanup.execute("ALTER TABLE public.catalog_products DISABLE TRIGGER USER")
                cleanup.execute("ALTER TABLE public.audit_events DISABLE TRIGGER USER")
                tenants = [self.tenant_a, self.tenant_b]
                cleanup.execute(
                    "DELETE FROM public.outbox_events WHERE tenant_id = ANY(%s)", (tenants,)
                )
                cleanup.execute(
                    "DELETE FROM public.audit_events WHERE tenant_id = ANY(%s)", (tenants,)
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_attribute_values WHERE tenant_id = ANY(%s)",
                    (tenants,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_product_packages WHERE tenant_id = ANY(%s)",
                    (tenants,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_product_revisions WHERE tenant_id = ANY(%s)",
                    (tenants,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_products WHERE tenant_id = ANY(%s)", (tenants,)
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_category_revisions WHERE tenant_id = ANY(%s)",
                    (tenants,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_attribute_definitions WHERE tenant_id = ANY(%s)",
                    (tenants,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_categories WHERE tenant_id = ANY(%s)", (tenants,)
                )
                cleanup.execute("DELETE FROM public.tenants WHERE id = ANY(%s)", (tenants,))
                cleanup.execute(
                    "DELETE FROM public.users WHERE id = ANY(%s)",
                    ([self.user_a, self.user_b],),
                )
                cleanup.execute("SET CONSTRAINTS ALL IMMEDIATE")
                cleanup.execute(
                    "ALTER TABLE public.audit_events ENABLE TRIGGER USER"
                )
                cleanup.execute(
                    "ALTER TABLE public.catalog_products ENABLE TRIGGER USER"
                )
                cleanup.execute(
                    "ALTER TABLE public.catalog_product_revisions ENABLE TRIGGER USER"
                )
                cleanup.execute("ALTER TABLE public.catalog_categories ENABLE TRIGGER USER")
                cleanup.execute(
                    "ALTER TABLE public.catalog_category_revisions ENABLE TRIGGER USER"
                )
        finally:
            cleanup.close()

    def test_same_internal_code_and_gtin_are_scoped_to_tenant(self) -> None:
        same_code = self.admin.execute(
            "SELECT count(*) FROM public.catalog_products WHERE internal_code = '00042'"
        ).fetchone()[0]
        same_gtin = self.admin.execute(
            "SELECT count(*) FROM public.catalog_products WHERE gtin = '4006381333931'"
        ).fetchone()[0]
        self.assertEqual(same_code, 2)
        self.assertEqual(same_gtin, 2)

        with self.assertRaises(UniqueViolation):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_products
                        (tenant_id, internal_code, name, category_id, base_unit_code)
                    VALUES (%s, '00042', 'Duplicate code', %s, 'EA')
                    """,
                    (self.tenant_a, self.category_a),
                )

        with self.assertRaises(UniqueViolation):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_products
                        (tenant_id, internal_code, name, category_id, base_unit_code, gtin)
                    VALUES (%s, '00043', 'Duplicate GTIN', %s, 'EA', '4006381333931')
                    """,
                    (self.tenant_a, self.category_a),
                )
                self.admin.execute(
                    "UPDATE public.catalog_products SET gtin = %s WHERE tenant_id = %s AND name = %s",
                    ("4006381333931", self.tenant_a, "Duplicate GTIN"),
                )

        with self.assertRaises(UniqueViolation):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_products
                        (tenant_id, internal_code, name, category_id, base_unit_code)
                    VALUES (%s, '00042', 'Case duplicate', %s, 'EA')
                    """,
                    (self.tenant_a, self.category_a),
                )

        self._insert_product(
            self.tenant_a, self.user_a, uuid4(), self.category_a, "42", None
        )
        self._insert_product(
            self.tenant_a, self.user_a, uuid4(), self.category_a, "CaseKey", None
        )
        with self.assertRaises(UniqueViolation):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_products
                        (tenant_id, internal_code, name, category_id, base_unit_code)
                    VALUES (%s, 'casekey', 'Case-insensitive duplicate', %s, 'EA')
                    """,
                    (self.tenant_a, self.category_a),
                )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.catalog_products WHERE tenant_id = %s "
                "AND internal_code IN ('00042', '42')",
                (self.tenant_a,),
            ).fetchone()[0],
            2,
        )

    def test_category_revisions_are_immutable_archived_and_audited(self) -> None:
        with self.assertRaises(ObjectNotInPrerequisiteState):
            with self.admin.transaction():
                self.admin.execute(
                    """
                    UPDATE public.catalog_category_revisions SET name = 'Tampered'
                    WHERE tenant_id = %s AND category_id = %s AND revision = 1
                    """,
                    (self.tenant_a, self.category_a),
                )

        with self.assertRaises(SerializationFailure):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    UPDATE public.catalog_categories SET name = 'Stale', revision = revision
                    WHERE tenant_id = %s AND id = %s
                    """,
                    (self.tenant_a, self.category_a),
                )

        with self.admin.transaction():
            self._set_context(self.admin, self.tenant_a, self.user_a)
            self.admin.execute(
                """
                UPDATE public.catalog_categories
                SET is_archived = true, revision = revision + 1
                WHERE tenant_id = %s AND id = %s AND revision = 1
                """,
                (self.tenant_a, self.category_a),
            )
        self.assertEqual(
            self.admin.execute(
                "SELECT revision, operation, name, is_archived "
                "FROM public.catalog_category_revisions "
                "WHERE tenant_id = %s AND category_id = %s ORDER BY revision",
                (self.tenant_a, self.category_a),
            ).fetchall(),
            [(1, "created", "Synthetic A", False), (2, "archived", "Synthetic A", True)],
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.audit_events WHERE tenant_id = %s "
                "AND subject_id = %s AND event_type IN "
                "('catalog.category.created', 'catalog.category.archived')",
                (self.tenant_a, self.category_a),
            ).fetchone()[0],
            2,
        )
        with self.assertRaises(ObjectNotInPrerequisiteState):
            with self.admin.transaction():
                self.admin.execute(
                    "DELETE FROM public.catalog_categories WHERE tenant_id = %s AND id = %s",
                    (self.tenant_a, self.category_a),
                )

    def test_app_role_reads_only_member_tenant_and_cannot_write(self) -> None:
        with self.app.transaction():
            self._set_context(self.app, self.tenant_a, self.user_a)
            products = self.app.execute(
                "SELECT id FROM public.catalog_products ORDER BY id"
            ).fetchall()
            self.assertEqual([row[0] for row in products], [self.product_a])
            categories = self.app.execute(
                "SELECT id FROM public.catalog_categories ORDER BY id"
            ).fetchall()
            self.assertEqual([row[0] for row in categories], [self.category_a])
            category_revisions = self.app.execute(
                "SELECT category_id FROM public.catalog_category_revisions ORDER BY category_id"
            ).fetchall()
            self.assertEqual([row[0] for row in category_revisions], [self.category_a])
            self.assertEqual(
                self.app.execute(
                    "SELECT code FROM public.catalog_units WHERE code = 'EA'"
                ).fetchall(),
                [("EA",)],
            )

        with self.app.transaction():
            self._set_context(self.app, self.tenant_a, self.user_a)
            with self.assertRaises(InsufficientPrivilege):
                with self.app.transaction():
                    self.app.execute(
                        """
                        INSERT INTO public.catalog_products
                            (tenant_id, name, base_unit_code)
                        VALUES (%s, 'Denied', 'EA')
                        """,
                        (self.tenant_a,),
                    )
            with self.assertRaises(InsufficientPrivilege):
                with self.app.transaction():
                    self.app.execute(
                        """
                        INSERT INTO public.catalog_categories (tenant_id, name)
                        VALUES (%s, 'Denied category')
                        """,
                        (self.tenant_a,),
                    )

        with self.app.transaction():
            self._set_context(self.app, self.user_a, self.tenant_b)
            self.assertEqual(
                self.app.execute(
                    "SELECT id FROM public.catalog_products WHERE tenant_id = %s",
                    (self.tenant_b,),
                ).fetchall(),
                [],
            )

        with self.app.transaction():
            self.app.execute("SELECT set_config('sima.user_id', '', true)")
            self.app.execute("SELECT set_config('sima.tenant_id', '', true)")
            self.assertEqual(
                self.app.execute("SELECT id FROM public.catalog_products").fetchall(), []
            )

    def test_cross_tenant_category_package_and_attribute_relations_fail(self) -> None:
        with self.assertRaises(ForeignKeyViolation):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_products
                        (tenant_id, name, category_id, base_unit_code)
                    VALUES (%s, 'Wrong tenant category', %s, 'EA')
                    """,
                    (self.tenant_a, self.category_b),
                )

        with self.assertRaises(ForeignKeyViolation):
            with self.admin.transaction():
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_product_packages
                        (tenant_id, product_id, name, base_quantity)
                    VALUES (%s, %s, 'Foreign product package', 12)
                    """,
                    (self.tenant_a, self.product_b),
                )

        definition_id = uuid4()
        with self.admin.transaction():
            self.admin.execute(
                """
                INSERT INTO public.catalog_attribute_definitions
                    (tenant_id, id, category_id, attribute_key, name, data_type, enum_options)
                VALUES (%s, %s, %s, 'tone', 'Synthetic tone', 'enum', ARRAY['blue', 'green'])
                """,
                (self.tenant_a, definition_id, self.category_a),
            )
            self.admin.execute(
                """
                INSERT INTO public.catalog_attribute_values
                    (tenant_id, product_id, definition_id, enum_value)
                VALUES (%s, %s, %s, 'blue')
                """,
                (self.tenant_a, self.product_a, definition_id),
            )

        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.admin.transaction():
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_attribute_values
                        (tenant_id, product_id, definition_id, enum_value)
                    VALUES (%s, %s, %s, 'red')
                    """,
                    (self.tenant_a, self.product_a, definition_id),
                )

        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.admin.transaction():
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_attribute_values
                        (tenant_id, product_id, definition_id, enum_value)
                    VALUES (%s, %s, %s, 'blue')
                    """,
                    (self.tenant_a, self.product_b, definition_id),
                )

    def test_gtin_checksum_and_exact_positive_package_quantity(self) -> None:
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.catalog_products
                        (tenant_id, name, category_id, base_unit_code, gtin)
                    VALUES (%s, 'Invalid GTIN', %s, 'EA', '4006381333932')
                    """,
                    (self.tenant_a, self.category_a),
                )
        for invalid in ("0", "NaN", "Infinity"):
            with self.subTest(quantity=invalid):
                with self.assertRaises(psycopg.errors.CheckViolation):
                    with self.admin.transaction():
                        self.admin.execute(
                            """
                            INSERT INTO public.catalog_product_packages
                                (tenant_id, product_id, name, base_quantity)
                            VALUES (%s, %s, 'Invalid package', %s::numeric)
                            """,
                            (self.tenant_a, self.product_a, invalid),
                        )

        package_id = uuid4()
        self.admin.execute(
            """
            INSERT INTO public.catalog_product_packages
                (tenant_id, id, product_id, name, base_quantity)
            VALUES (%s, %s, %s, 'Box of twelve', '12.5000'::numeric)
            """,
            (self.tenant_a, package_id, self.product_a),
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT base_quantity::text FROM public.catalog_product_packages WHERE id = %s",
                (package_id,),
            ).fetchone()[0],
            "12.5000",
        )

    def test_revision_is_append_only_archiving_versions_and_writes_audit(self) -> None:
        with self.assertRaises(ObjectNotInPrerequisiteState):
            with self.admin.transaction():
                self.admin.execute(
                    """
                    UPDATE public.catalog_product_revisions SET name = 'Tampered'
                    WHERE tenant_id = %s AND product_id = %s AND revision = 1
                    """,
                    (self.tenant_a, self.product_a),
                )

        with self.assertRaises(SerializationFailure):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    UPDATE public.catalog_products SET name = 'Stale', revision = revision
                    WHERE tenant_id = %s AND id = %s
                    """,
                    (self.tenant_a, self.product_a),
                )

        with self.admin.transaction():
            self._set_context(self.admin, self.tenant_a, self.user_a)
            self.admin.execute(
                """
                UPDATE public.catalog_products
                SET is_archived = true, revision = revision + 1
                WHERE tenant_id = %s AND id = %s AND revision = 1
                """,
                (self.tenant_a, self.product_a),
            )
        self.assertEqual(
            self.admin.execute(
                "SELECT revision, operation, is_archived FROM public.catalog_product_revisions "
                "WHERE tenant_id = %s AND product_id = %s ORDER BY revision",
                (self.tenant_a, self.product_a),
            ).fetchall(),
            [(1, "created", False), (2, "archived", True)],
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.audit_events WHERE tenant_id = %s "
                "AND subject_id = %s AND event_type IN "
                "('catalog.product.created', 'catalog.product.archived')",
                (self.tenant_a, self.product_a),
            ).fetchone()[0],
            2,
        )
        with self.assertRaises(ObjectNotInPrerequisiteState):
            with self.admin.transaction():
                self.admin.execute(
                    "DELETE FROM public.catalog_products WHERE tenant_id = %s AND id = %s",
                    (self.tenant_a, self.product_a),
                )


if __name__ == "__main__":
    unittest.main()
