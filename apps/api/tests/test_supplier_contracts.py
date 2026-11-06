from __future__ import annotations

import os
import unittest
from decimal import Decimal
from uuid import uuid4

import psycopg
from psycopg.errors import (
    CheckViolation,
    ForeignKeyViolation,
    InsufficientPrivilege,
    ObjectNotInPrerequisiteState,
    SerializationFailure,
)


MIGRATOR_URL = os.environ.get("SIMA_TEST_DATABASE_URL", "").strip()
APP_URL = os.environ.get("SIMA_TEST_APP_DATABASE_URL", "").strip()
SUPPLIER_TABLES = (
    "suppliers",
    "supplier_revisions",
    "supplier_identifiers",
    "supplier_legal_entity_links",
    "supplier_product_mappings",
    "supplier_offers",
    "supplier_offer_versions",
    "supplier_offer_quantity_terms",
)


@unittest.skipUnless(
    MIGRATOR_URL and APP_URL,
    "synthetic migrator and app database URLs are required",
)
class SupplierDatabaseContracts(unittest.TestCase):
    def setUp(self) -> None:
        self.tenant_a, self.tenant_b = uuid4(), uuid4()
        self.user_a, self.user_b = uuid4(), uuid4()
        self.entity_a, self.entity_b = uuid4(), uuid4()
        self.category_a, self.category_b = uuid4(), uuid4()
        self.product_a, self.product_b = uuid4(), uuid4()
        self.package_a, self.package_b = uuid4(), uuid4()
        self.supplier_a, self.supplier_b = uuid4(), uuid4()
        self.link_a, self.link_b = uuid4(), uuid4()
        self.mapping_a = uuid4()
        self.offer_a = uuid4()
        self.tenant_ids = [self.tenant_a, self.tenant_b]
        self.user_ids = [self.user_a, self.user_b]
        self.addCleanup(self._cleanup)
        self.admin = psycopg.connect(MIGRATOR_URL)
        self.app = psycopg.connect(APP_URL)

        with self.admin.transaction():
            self.admin.execute(
                "INSERT INTO public.tenants (id, display_name) VALUES (%s, %s), (%s, %s)",
                (self.tenant_a, "Synthetic CP-011 tenant A", self.tenant_b,
                 "Synthetic CP-011 tenant B"),
            )
            self.admin.execute(
                "INSERT INTO public.users (id) VALUES (%s), (%s)",
                (self.user_a, self.user_b),
            )
            self.admin.execute(
                "INSERT INTO public.legal_entities (id, tenant_id, display_name) "
                "VALUES (%s, %s, %s), (%s, %s, %s)",
                (self.entity_a, self.tenant_a, "Synthetic legal entity A",
                 self.entity_b, self.tenant_b, "Synthetic legal entity B"),
            )
            self.admin.execute(
                "INSERT INTO public.memberships (tenant_id, user_id) VALUES (%s, %s), (%s, %s)",
                (self.tenant_a, self.user_a, self.tenant_b, self.user_b),
            )
            self.admin.execute(
                """
                INSERT INTO public.membership_legal_entity_scopes
                    (tenant_id, user_id, legal_entity_id)
                VALUES (%s, %s, %s), (%s, %s, %s)
                """,
                (self.tenant_a, self.user_a, self.entity_a,
                 self.tenant_b, self.user_b, self.entity_b),
            )

        self._seed_product(
            self.tenant_a, self.user_a, self.entity_a, self.category_a,
            self.product_a, self.package_a, "Synthetic A",
        )
        self._seed_product(
            self.tenant_b, self.user_b, self.entity_b, self.category_b,
            self.product_b, self.package_b, "Synthetic B",
        )
        self._insert_supplier(
            self.tenant_a, self.user_a, self.supplier_a, "Synthetic supplier A",
        )
        self._insert_supplier(
            self.tenant_b, self.user_b, self.supplier_b, "Synthetic supplier B",
        )
        self._insert_link(
            self.tenant_a, self.user_a, self.link_a, self.supplier_a, self.entity_a,
        )
        self._insert_link(
            self.tenant_b, self.user_b, self.link_b, self.supplier_b, self.entity_b,
        )
        self._insert_mapping(
            self.tenant_a, self.user_a, self.mapping_a, self.link_a,
            "00042-CaseX", "confirmed", self.product_a,
        )
        self._insert_offer(
            self.tenant_a, self.user_a, self.offer_a, self.mapping_a, self.product_a,
        )

    def _set_context(self, connection: psycopg.Connection, tenant_id, user_id) -> None:
        connection.execute("SELECT set_config('sima.tenant_id', %s, true)", (str(tenant_id),))
        connection.execute("SELECT set_config('sima.user_id', %s, true)", (str(user_id),))

    def _seed_product(
        self, tenant_id, user_id, entity_id, category_id, product_id, package_id, suffix: str,
    ) -> None:
        del entity_id
        with self.admin.transaction():
            self._set_context(self.admin, tenant_id, user_id)
            self.admin.execute(
                "INSERT INTO public.catalog_categories (tenant_id, id, name) VALUES (%s, %s, %s)",
                (tenant_id, category_id, f"{suffix} category"),
            )
            self.admin.execute(
                """
                INSERT INTO public.catalog_products
                    (tenant_id, id, internal_code, name, category_id, base_unit_code)
                VALUES (%s, %s, '00042', %s, %s, 'EA')
                """,
                (tenant_id, product_id, f"{suffix} product", category_id),
            )
            self.admin.execute(
                """
                INSERT INTO public.catalog_product_packages
                    (tenant_id, id, product_id, name, base_quantity)
                VALUES (%s, %s, %s, 'Synthetic case', 12.000)
                """,
                (tenant_id, package_id, product_id),
            )

    def _insert_supplier(self, tenant_id, user_id, supplier_id, display_name: str) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, tenant_id, user_id)
            self.admin.execute(
                """
                INSERT INTO public.suppliers
                    (tenant_id, id, display_name, legal_name, registered_country_code)
                VALUES (%s, %s, %s, %s, 'KZ')
                """,
                (tenant_id, supplier_id, display_name, display_name + " LLP"),
            )

    def _insert_link(self, tenant_id, user_id, link_id, supplier_id, legal_entity_id) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, tenant_id, user_id)
            self.admin.execute(
                """
                INSERT INTO public.supplier_legal_entity_links
                    (tenant_id, id, supplier_id, legal_entity_id)
                VALUES (%s, %s, %s, %s)
                """,
                (tenant_id, link_id, supplier_id, legal_entity_id),
            )

    def _insert_mapping(
        self, tenant_id, user_id, mapping_id, link_id, external_sku: str,
        match_state: str, product_id,
    ) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, tenant_id, user_id)
            self.admin.execute(
                """
                INSERT INTO public.supplier_product_mappings
                    (tenant_id, id, supplier_legal_entity_link_id, external_sku,
                     match_state, product_id)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (tenant_id, mapping_id, link_id, external_sku, match_state, product_id),
            )

    def _insert_offer(
        self, tenant_id, user_id, offer_id, mapping_id, product_id,
    ) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, tenant_id, user_id)
            self.admin.execute(
                """
                INSERT INTO public.supplier_offers
                    (tenant_id, id, supplier_product_mapping_id, product_id)
                VALUES (%s, %s, %s, %s)
                """,
                (tenant_id, offer_id, mapping_id, product_id),
            )

    def _insert_version(
        self, revision: int, *, product_id=None, price="1200.0000",
        currency="KZT", basis="package", package_id=None, package_quantity="12.000",
        valid_from=None, valid_until=None, lead_days=5, lead_type="business",
        incoterms=("FCA", 2020, "Synthetic origin"), payment="Synthetic prepayment",
    ) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, self.tenant_a, self.user_a)
            self.admin.execute(
                """
                INSERT INTO public.supplier_offer_versions (
                    tenant_id, offer_id, revision, product_id, valid_from, valid_until,
                    price_amount, currency_code, price_basis, base_unit_code,
                    package_id, package_base_quantity, lead_time_days, lead_time_day_type,
                    incoterms_code, incoterms_edition, incoterms_named_place,
                    payment_terms_source_text, source_reference
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, 'EA',
                    %s, %s, %s, %s, %s, %s, %s, %s, 'synthetic:quote-001'
                )
                """,
                (
                    self.tenant_a, self.offer_a, revision,
                    product_id or self.product_a, valid_from, valid_until,
                    Decimal(price), currency, basis, package_id or (
                        self.package_a if basis == "package" else None
                    ),
                    Decimal(package_quantity) if package_quantity is not None else None,
                    lead_days, lead_type, *incoterms, payment,
                ),
            )

    def _insert_quantity_term(
        self, *, kind="minimum_order", quantity="2.000", basis="package",
        product_id=None, package_id=None, package_quantity="12.000", unit="EA",
    ) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, self.tenant_a, self.user_a)
            self.admin.execute(
                """
                INSERT INTO public.supplier_offer_quantity_terms (
                    tenant_id, offer_id, revision, product_id, term_kind, quantity,
                    quantity_basis, unit_code, package_id, package_base_quantity
                )
                VALUES (%s, %s, 1, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    self.tenant_a, self.offer_a, product_id or self.product_a, kind,
                    Decimal(quantity), basis, unit,
                    package_id or (self.package_a if basis == "package" else None),
                    Decimal(package_quantity) if package_quantity is not None else None,
                ),
            )

    def _cleanup(self) -> None:
        for name in ("app", "admin"):
            connection = getattr(self, name, None)
            if connection is not None:
                try:
                    connection.close() if name == "app" else connection.rollback()
                finally:
                    connection.close()
        if not getattr(self, "tenant_ids", None):
            return

        cleanup = psycopg.connect(MIGRATOR_URL)
        tables_with_user_triggers = (
            *SUPPLIER_TABLES,
            "audit_events",
            "catalog_categories",
            "catalog_category_revisions",
            "catalog_products",
            "catalog_product_revisions",
        )
        try:
            with cleanup.transaction():
                for table in tables_with_user_triggers:
                    cleanup.execute(f"ALTER TABLE public.{table} DISABLE TRIGGER USER")
                cleanup.execute(
                    "DELETE FROM public.outbox_events WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.audit_events WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.supplier_offer_quantity_terms WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.supplier_offer_versions WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.supplier_offers WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.supplier_product_mappings WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.supplier_legal_entity_links WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.supplier_identifiers WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.supplier_revisions WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.suppliers WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_attribute_values WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_product_packages WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_product_revisions WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_products WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_category_revisions WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_attribute_definitions WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.catalog_categories WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.membership_legal_entity_scopes WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.memberships WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.legal_entities WHERE tenant_id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.tenants WHERE id = ANY(%s)",
                    (self.tenant_ids,),
                )
                cleanup.execute(
                    "DELETE FROM public.users WHERE id = ANY(%s)",
                    (self.user_ids,),
                )
                cleanup.execute("SET CONSTRAINTS ALL IMMEDIATE")
                for table in tables_with_user_triggers:
                    cleanup.execute(f"ALTER TABLE public.{table} ENABLE TRIGGER USER")
        finally:
            cleanup.close()

    def test_supplier_identifiers_do_not_assume_legal_uniqueness(self) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, self.tenant_a, self.user_a)
            self.admin.execute(
                """
                INSERT INTO public.supplier_identifiers
                    (tenant_id, supplier_id, country_code, identifier_type, identifier_value)
                VALUES (%s, %s, 'KZ', 'bin', '123456789012'),
                       (%s, %s, 'KZ', 'bin', '123456789012')
                """,
                (self.tenant_a, self.supplier_a, self.tenant_a, self.supplier_a),
            )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.supplier_identifiers "
                "WHERE tenant_id = %s AND identifier_value = '123456789012'",
                (self.tenant_a,),
            ).fetchone()[0],
            2,
        )

    def test_external_sku_preserves_source_and_allows_manual_ambiguity(self) -> None:
        first, second = uuid4(), uuid4()
        self._insert_mapping(
            self.tenant_a, self.user_a, first, self.link_a,
            "00042-CaseX", "ambiguous", None,
        )
        self._insert_mapping(
            self.tenant_a, self.user_a, second, self.link_a,
            "00042-CaseX", "ambiguous", None,
        )
        self.assertEqual(
            self.admin.execute(
                """
                SELECT external_sku, match_state
                FROM public.supplier_product_mappings
                WHERE tenant_id = %s AND id IN (%s, %s)
                ORDER BY id
                """,
                (self.tenant_a, first, second),
            ).fetchall(),
            [("00042-CaseX", "ambiguous"), ("00042-CaseX", "ambiguous")],
        )

    def test_cross_tenant_entity_and_product_links_fail_closed(self) -> None:
        with self.assertRaises(InsufficientPrivilege):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.supplier_legal_entity_links
                        (tenant_id, supplier_id, legal_entity_id)
                    VALUES (%s, %s, %s)
                    """,
                    (self.tenant_a, self.supplier_a, self.entity_b),
                )

        with self.assertRaises(ForeignKeyViolation):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.supplier_product_mappings
                        (tenant_id, supplier_legal_entity_link_id, external_sku,
                         match_state, product_id)
                    VALUES (%s, %s, 'foreign-product', 'confirmed', %s)
                    """,
                    (self.tenant_a, self.link_a, self.product_b),
                )

    def test_app_and_worker_have_no_supplier_access_or_mutation_grants(self) -> None:
        privileges = self.admin.execute(
            """
            SELECT table_name,
                   has_table_privilege('sima_app', 'public.' || table_name, 'SELECT'),
                   has_table_privilege('sima_app', 'public.' || table_name, 'INSERT'),
                   has_table_privilege('sima_app', 'public.' || table_name, 'UPDATE'),
                   has_table_privilege('sima_app', 'public.' || table_name, 'DELETE'),
                   has_table_privilege('sima_worker', 'public.' || table_name, 'SELECT')
            FROM unnest(%s::text[]) AS table_name
            ORDER BY table_name
            """,
            (list(SUPPLIER_TABLES),),
        ).fetchall()
        self.assertEqual(len(privileges), len(SUPPLIER_TABLES))
        for row in privileges:
            self.assertEqual(row[1:], (False, False, False, False, False), row)

        rls = self.admin.execute(
            """
            SELECT relation.relrowsecurity, relation.relforcerowsecurity
            FROM pg_class AS relation
            JOIN pg_namespace AS schema ON schema.oid = relation.relnamespace
            WHERE schema.nspname = 'public' AND relation.relname = ANY(%s)
            ORDER BY relation.relname
            """,
            (list(SUPPLIER_TABLES),),
        ).fetchall()
        self.assertEqual(rls, [(True, True)] * len(SUPPLIER_TABLES))

        with self.assertRaises(InsufficientPrivilege):
            with self.app.transaction():
                self.app.execute("SELECT id FROM public.suppliers")
        with self.assertRaises(InsufficientPrivilege):
            with self.app.transaction():
                self._set_context(self.app, self.tenant_a, self.user_a)
                self.app.execute(
                    "INSERT INTO public.suppliers (tenant_id, display_name) VALUES (%s, 'Denied')",
                    (self.tenant_a,),
                )

    def test_offer_version_terms_audit_and_immutability(self) -> None:
        self._insert_version(1)
        self._insert_quantity_term(kind="minimum_order", quantity="2")
        self._insert_quantity_term(
            kind="order_multiple", quantity="1",
        )
        quote = self.admin.execute(
            """
            SELECT revision, price_amount::text, currency_code, price_basis,
                   package_id, package_base_quantity::text, base_unit_code,
                   lead_time_days, lead_time_day_type, incoterms_code,
                   incoterms_edition, incoterms_named_place, payment_terms_source_text
            FROM public.supplier_offer_versions
            WHERE tenant_id = %s AND offer_id = %s AND revision = 1
            """,
            (self.tenant_a, self.offer_a),
        ).fetchone()
        self.assertEqual(
            quote,
            (1, "1200.0000", "KZT", "package", self.package_a, "12.000",
             "EA", 5, "business", "FCA", 2020, "Synthetic origin",
             "Synthetic prepayment"),
        )
        terms = self.admin.execute(
            """
            SELECT term_kind, quantity::text, quantity_basis, unit_code,
                   package_id, package_base_quantity::text
            FROM public.supplier_offer_quantity_terms
            WHERE tenant_id = %s AND offer_id = %s AND revision = 1
            ORDER BY term_kind
            """,
            (self.tenant_a, self.offer_a),
        ).fetchall()
        self.assertEqual(
            terms,
            [
                ("minimum_order", "2", "package", "EA", self.package_a, "12.000"),
                ("order_multiple", "1", "package", "EA", self.package_a, "12.000"),
            ],
        )

        audit = self.admin.execute(
            """
            SELECT event.event_type, event.subject_type, event.subject_id,
                   event.actor_user_id, event.legal_entity_id
            FROM public.audit_events AS event
            WHERE event.tenant_id = %s
              AND event.subject_type = 'supplier_offer'
              AND event.subject_id = %s
              AND event.event_type IN ('supplier.offer.version.created', 'supplier.offer.quantity_term.created')
            ORDER BY event.event_type
            """,
            (self.tenant_a, self.offer_a),
        ).fetchall()
        self.assertEqual(
            [row[0] for row in audit],
            [
                "supplier.offer.quantity_term.created",
                "supplier.offer.quantity_term.created",
                "supplier.offer.version.created",
            ],
        )
        self.assertTrue(all(row[1] == "supplier_offer" for row in audit))
        self.assertTrue(all(row[2] == self.offer_a for row in audit))
        self.assertTrue(all(row[3] == self.user_a and row[4] == self.entity_a for row in audit))

        with self.assertRaises(ObjectNotInPrerequisiteState):
            with self.admin.transaction():
                self.admin.execute(
                    """
                    UPDATE public.supplier_offer_versions SET price_amount = 1
                    WHERE tenant_id = %s AND offer_id = %s AND revision = 1
                    """,
                    (self.tenant_a, self.offer_a),
                )
        with self.assertRaises(ObjectNotInPrerequisiteState):
            with self.admin.transaction():
                self.admin.execute(
                    """
                    DELETE FROM public.supplier_offer_quantity_terms
                    WHERE tenant_id = %s AND offer_id = %s AND revision = 1
                    """,
                    (self.tenant_a, self.offer_a),
                )

        self._insert_version(
            2, basis="base_unit", package_id=None, package_quantity=None,
            price="105.0000", incoterms=(None, None, None), payment=None,
        )
        self.assertEqual(
            self.admin.execute(
                """
                SELECT revision, price_amount::text, price_basis, package_id
                FROM public.supplier_offer_versions
                WHERE tenant_id = %s AND offer_id = %s ORDER BY revision
                """,
                (self.tenant_a, self.offer_a),
            ).fetchall(),
            [(1, "1200.0000", "package", self.package_a),
             (2, "105.0000", "base_unit", None)],
        )

    def test_invalid_quote_values_and_package_snapshots_are_rejected(self) -> None:
        invalid_cases = [
            {"price": "-1.00"},
            {"currency": "KT"},
            {"basis": "package", "package_quantity": None},
            {"valid_from": "2026-02-02", "valid_until": "2026-02-01"},
            {"lead_days": 5, "lead_type": None},
            {"incoterms": ("FCA", 2020, None)},
        ]
        for values in invalid_cases:
            with self.subTest(values=values), self.assertRaises(CheckViolation):
                self._insert_version(1, **values)

        with self.assertRaises(SerializationFailure):
            self._insert_version(2)

        with self.assertRaises(CheckViolation):
            self._insert_version(1, package_quantity="24.000")

        self._insert_version(1)

        with self.assertRaises(CheckViolation):
            self._insert_quantity_term(
                kind="minimum_order", quantity="0", basis="base_unit",
                package_id=None, package_quantity=None,
            )

        with self.assertRaises(CheckViolation):
            self._insert_quantity_term(
                kind="minimum_order", quantity="2", basis="package",
                package_id=self.package_a, package_quantity="24.000",
            )

        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.supplier_offer_versions "
                "WHERE tenant_id = %s AND offer_id = %s",
                (self.tenant_a, self.offer_a),
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.supplier_offer_quantity_terms "
                "WHERE tenant_id = %s AND offer_id = %s",
                (self.tenant_a, self.offer_a),
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.audit_events WHERE tenant_id = %s "
                "AND subject_type = 'supplier_offer' AND subject_id = %s",
                (self.tenant_a, self.offer_a),
            ).fetchone()[0],
            2,
        )

    def test_offer_and_audit_outbox_roll_back_together(self) -> None:
        rolled_back_offer = uuid4()
        with self.assertRaises(RuntimeError):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    INSERT INTO public.supplier_offers
                        (tenant_id, id, supplier_product_mapping_id, product_id)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (self.tenant_a, rolled_back_offer, self.mapping_a, self.product_a),
                )
                self.admin.execute(
                    """
                    INSERT INTO public.supplier_offer_versions (
                        tenant_id, offer_id, revision, product_id, price_amount,
                        currency_code, price_basis, base_unit_code
                    )
                    VALUES (%s, %s, 1, %s, 100, 'KZT', 'base_unit', 'EA')
                    """,
                    (self.tenant_a, rolled_back_offer, self.product_a),
                )
                raise RuntimeError("synthetic transaction rollback")

        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.supplier_offers WHERE tenant_id = %s AND id = %s",
                (self.tenant_a, rolled_back_offer),
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.audit_events WHERE tenant_id = %s "
                "AND subject_id = %s",
                (self.tenant_a, rolled_back_offer),
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.admin.execute(
                "SELECT count(*) FROM public.outbox_events WHERE tenant_id = %s "
                "AND subject_id = %s",
                (self.tenant_a, rolled_back_offer),
            ).fetchone()[0],
            0,
        )

    def test_supplier_updates_create_sequential_audit_revisions(self) -> None:
        with self.admin.transaction():
            self._set_context(self.admin, self.tenant_a, self.user_a)
            self.admin.execute(
                """
                UPDATE public.suppliers
                SET is_archived = true, revision = revision + 1
                WHERE tenant_id = %s AND id = %s AND revision = 1
                """,
                (self.tenant_a, self.supplier_a),
            )
        self.assertEqual(
            self.admin.execute(
                """
                SELECT revision, operation, is_archived
                FROM public.supplier_revisions
                WHERE tenant_id = %s AND supplier_id = %s ORDER BY revision
                """,
                (self.tenant_a, self.supplier_a),
            ).fetchall(),
            [(1, "created", False), (2, "archived", True)],
        )
        with self.assertRaises(SerializationFailure):
            with self.admin.transaction():
                self._set_context(self.admin, self.tenant_a, self.user_a)
                self.admin.execute(
                    """
                    UPDATE public.suppliers SET display_name = 'Stale', revision = revision
                    WHERE tenant_id = %s AND id = %s
                    """,
                    (self.tenant_a, self.supplier_a),
                )



    def test_supplier_read_functions_enforce_tenant_and_entity_scope_without_table_grants(self) -> None:
        self._insert_version(1)
        self._insert_quantity_term()
        unscoped_entity = uuid4()
        with self.admin.transaction():
            self._set_context(self.admin, self.tenant_a, self.user_a)
            self.admin.execute(
                "INSERT INTO public.legal_entities (tenant_id, id, display_name) VALUES (%s, %s, %s)",
                (self.tenant_a, unscoped_entity, "Synthetic unscoped entity"),
            )

        self.assertTrue(self.admin.execute(
            "SELECT has_function_privilege('sima_app', "
            "'public.sima_read_supplier_cards(uuid,text,boolean,integer,integer)', 'EXECUTE')"
        ).fetchone()[0])
        self.assertFalse(self.admin.execute(
            "SELECT has_function_privilege('sima_worker', "
            "'public.sima_read_supplier_cards(uuid,text,boolean,integer,integer)', 'EXECUTE')"
        ).fetchone()[0])
        for table in SUPPLIER_TABLES:
            self.assertFalse(self.admin.execute(
                "SELECT has_table_privilege('sima_app', %s, 'SELECT')",
                (f"public.{table}",),
            ).fetchone()[0])

        with self.app.transaction():
            self._set_context(self.app, self.tenant_a, self.user_a)
            cards = self.app.execute(
                "SELECT id, display_name, legal_name FROM public.sima_read_supplier_cards(%s, %s, %s, %s, %s)",
                (None, None, False, 50, 0),
            ).fetchall()
            self.assertEqual(cards, [(self.supplier_a, "Synthetic supplier A", "Synthetic supplier A LLP")])
            foreign_card = self.app.execute(
                "SELECT id FROM public.sima_read_supplier_cards(%s, %s, %s, %s, %s)",
                (self.supplier_b, None, True, 50, 0),
            ).fetchall()
            self.assertEqual(foreign_card, [])

            scoped = self.app.execute(
                "SELECT offer_id, product_id, revision, price_amount, currency_code, quantity_terms "
                "FROM public.sima_read_supplier_offer_versions(%s, %s, %s, %s, %s)",
                (self.supplier_a, self.entity_a, None, None, 50),
            ).fetchall()
            self.assertEqual(len(scoped), 1)
            self.assertEqual(scoped[0][0:5], (
                self.offer_a, self.product_a, 1, "1200.0000", "KZT",
            ))
            self.assertEqual(scoped[0][5][0]["quantity"], "2.000")

            foreign_entity = self.app.execute(
                "SELECT offer_id FROM public.sima_read_supplier_offer_versions(%s, %s, %s, %s, %s)",
                (self.supplier_a, self.entity_b, None, None, 50),
            ).fetchall()
            self.assertEqual(foreign_entity, [])
            unscoped = self.app.execute(
                "SELECT offer_id FROM public.sima_read_supplier_offer_versions(%s, %s, %s, %s, %s)",
                (self.supplier_a, unscoped_entity, None, None, 50),
            ).fetchall()
            self.assertEqual(unscoped, [])




    def test_supplier_read_functions_enforce_tenant_and_entity_scope_without_table_grants(self) -> None:
        self._insert_version(1)
        self._insert_quantity_term()
        unscoped_entity = uuid4()
        with self.admin.transaction():
            self._set_context(self.admin, self.tenant_a, self.user_a)
            self.admin.execute(
                "INSERT INTO public.legal_entities (tenant_id, id, display_name) VALUES (%s, %s, %s)",
                (self.tenant_a, unscoped_entity, "Synthetic unscoped entity"),
            )

        self.assertTrue(self.admin.execute(
            "SELECT has_function_privilege('sima_app', "
            "'public.sima_read_supplier_cards(uuid,text,boolean,integer,integer)', 'EXECUTE')"
        ).fetchone()[0])
        self.assertFalse(self.admin.execute(
            "SELECT has_function_privilege('sima_worker', "
            "'public.sima_read_supplier_cards(uuid,text,boolean,integer,integer)', 'EXECUTE')"
        ).fetchone()[0])
        self.assertTrue(self.admin.execute(
            "SELECT has_function_privilege('sima_app', "
            "'public.sima_read_supplier_offer_versions(uuid,uuid,uuid,integer,integer)', 'EXECUTE')"
        ).fetchone()[0])
        for table in SUPPLIER_TABLES:
            self.assertFalse(self.admin.execute(
                "SELECT has_table_privilege('sima_app', %s, 'SELECT')",
                (f"public.{table}",),
            ).fetchone()[0])

        with self.app.transaction():
            self._set_context(self.app, self.tenant_a, self.user_a)
            cards = self.app.execute(
                "SELECT id, display_name, legal_name FROM public.sima_read_supplier_cards(%s, %s, %s, %s, %s)",
                (None, None, False, 50, 0),
            ).fetchall()
            self.assertEqual(cards, [(self.supplier_a, "Synthetic supplier A", "Synthetic supplier A LLP")])
            foreign_card = self.app.execute(
                "SELECT id FROM public.sima_read_supplier_cards(%s, %s, %s, %s, %s)",
                (self.supplier_b, None, True, 50, 0),
            ).fetchall()
            self.assertEqual(foreign_card, [])

            scoped = self.app.execute(
                "SELECT offer_id, product_id, revision, price_amount, currency_code, quantity_terms "
                "FROM public.sima_read_supplier_offer_versions(%s, %s, %s, %s, %s)",
                (self.supplier_a, self.entity_a, None, None, 50),
            ).fetchall()
            self.assertEqual(len(scoped), 1)
            self.assertEqual(scoped[0][0:5], (
                self.offer_a, self.product_a, 1, "1200.0000", "KZT",
            ))
            self.assertEqual(scoped[0][5][0]["quantity"], "2.000")

            foreign_entity = self.app.execute(
                "SELECT offer_id FROM public.sima_read_supplier_offer_versions(%s, %s, %s, %s, %s)",
                (self.supplier_a, self.entity_b, None, None, 50),
            ).fetchall()
            self.assertEqual(foreign_entity, [])
            unscoped = self.app.execute(
                "SELECT offer_id FROM public.sima_read_supplier_offer_versions(%s, %s, %s, %s, %s)",
                (self.supplier_a, unscoped_entity, None, None, 50),
            ).fetchall()
            self.assertEqual(unscoped, [])

        with self.assertRaises(InsufficientPrivilege):
            with self.app.transaction():
                self._set_context(self.app, self.tenant_a, self.user_a)
                self.app.execute("SELECT * FROM public.supplier_identifiers")


if __name__ == "__main__":
    unittest.main()
