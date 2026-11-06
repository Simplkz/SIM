"""Expose owner-approved, read-only supplier data through scoped functions."""

from __future__ import annotations

from alembic import op


revision = "0007_supplier_read_api"
down_revision = "0006_supplier_offers"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION public.sima_read_supplier_cards(
            p_supplier_id uuid,
            p_query text,
            p_include_archived boolean,
            p_limit integer,
            p_offset integer
        )
        RETURNS TABLE (
            id uuid,
            display_name text,
            legal_name text,
            registered_country_code text,
            is_archived boolean,
            revision integer,
            created_at timestamptz,
            updated_at timestamptz
        )
        LANGUAGE plpgsql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_tenant_id uuid;
            v_user_id uuid;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 100
               OR p_offset IS NULL OR p_offset NOT BETWEEN 0 AND 10000
               OR (p_query IS NOT NULL AND char_length(p_query) > 128) THEN
                RAISE EXCEPTION 'invalid supplier read bounds' USING ERRCODE = '22023';
            END IF;
            IF v_tenant_id IS NULL OR v_user_id IS NULL OR NOT EXISTS (
                SELECT 1 FROM public.memberships AS membership
                WHERE membership.tenant_id = v_tenant_id
                  AND membership.user_id = v_user_id
            ) THEN
                RETURN;
            END IF;

            RETURN QUERY
            SELECT supplier.id, supplier.display_name, supplier.legal_name,
                   supplier.registered_country_code, supplier.is_archived,
                   supplier.revision, supplier.created_at, supplier.updated_at
            FROM public.suppliers AS supplier
            WHERE supplier.tenant_id = v_tenant_id
              AND (p_supplier_id IS NULL OR supplier.id = p_supplier_id)
              AND (p_include_archived OR NOT supplier.is_archived)
              AND (
                  p_query IS NULL OR p_query = ''
                  OR strpos(lower(supplier.display_name), lower(p_query)) > 0
                  OR strpos(lower(coalesce(supplier.legal_name, '')), lower(p_query)) > 0
              )
            ORDER BY lower(supplier.display_name), supplier.id
            LIMIT p_limit OFFSET p_offset;
        END
        $function$;

        CREATE FUNCTION public.sima_read_supplier_offer_versions(
            p_supplier_id uuid,
            p_legal_entity_id uuid,
            p_after_offer_id uuid,
            p_after_revision integer,
            p_limit integer
        )
        RETURNS TABLE (
            offer_id uuid,
            product_id uuid,
            revision integer,
            price_amount text,
            currency_code text,
            price_basis text,
            base_unit_code text,
            package_id uuid,
            package_base_quantity text,
            received_at timestamptz,
            valid_from date,
            valid_until date,
            lead_time_days integer,
            lead_time_day_type text,
            incoterms_code text,
            incoterms_edition integer,
            incoterms_named_place text,
            payment_terms_source_text text,
            quantity_terms jsonb
        )
        LANGUAGE plpgsql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_tenant_id uuid;
            v_user_id uuid;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 100
               OR ((p_after_offer_id IS NULL) <> (p_after_revision IS NULL))
               OR (p_after_revision IS NOT NULL AND p_after_revision < 1) THEN
                RAISE EXCEPTION 'invalid supplier offer cursor or limit' USING ERRCODE = '22023';
            END IF;
            IF v_tenant_id IS NULL OR v_user_id IS NULL OR p_supplier_id IS NULL
               OR p_legal_entity_id IS NULL
               OR NOT EXISTS (
                    SELECT 1 FROM public.memberships AS membership
                    WHERE membership.tenant_id = v_tenant_id
                      AND membership.user_id = v_user_id
               )
               OR NOT EXISTS (
                    SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                    WHERE scope.tenant_id = v_tenant_id
                      AND scope.user_id = v_user_id
                      AND scope.legal_entity_id = p_legal_entity_id
               ) THEN
                RETURN;
            END IF;

            RETURN QUERY
            SELECT offer_row.id,
                   offer_row.product_id,
                   version.revision,
                   version.price_amount::text,
                   version.currency_code,
                   version.price_basis,
                   version.base_unit_code,
                   version.package_id,
                   version.package_base_quantity::text,
                   version.received_at,
                   version.valid_from,
                   version.valid_until,
                   version.lead_time_days,
                   version.lead_time_day_type,
                   version.incoterms_code,
                   version.incoterms_edition,
                   version.incoterms_named_place,
                   version.payment_terms_source_text,
                   COALESCE(
                       jsonb_agg(
                           jsonb_build_object(
                               'id', term.id,
                               'kind', term.term_kind,
                               'quantity', term.quantity::text,
                               'basis', term.quantity_basis,
                               'unit_code', term.unit_code,
                               'package_id', term.package_id,
                               'package_base_quantity', term.package_base_quantity::text
                           )
                           ORDER BY term.term_kind, term.id
                       ) FILTER (WHERE term.id IS NOT NULL),
                       '[]'::jsonb
                   )
            FROM public.supplier_legal_entity_links AS link
            JOIN public.suppliers AS supplier
              ON supplier.tenant_id = link.tenant_id
             AND supplier.id = link.supplier_id
            JOIN public.supplier_product_mappings AS mapping
              ON mapping.tenant_id = link.tenant_id
             AND mapping.supplier_legal_entity_link_id = link.id
            JOIN public.supplier_offers AS offer_row
              ON offer_row.tenant_id = mapping.tenant_id
             AND offer_row.supplier_product_mapping_id = mapping.id
             AND offer_row.product_id = mapping.product_id
            JOIN public.supplier_offer_versions AS version
              ON version.tenant_id = offer_row.tenant_id
             AND version.offer_id = offer_row.id
             AND version.product_id = offer_row.product_id
            LEFT JOIN public.supplier_offer_quantity_terms AS term
              ON term.tenant_id = version.tenant_id
             AND term.offer_id = version.offer_id
             AND term.revision = version.revision
             AND term.product_id = version.product_id
            WHERE link.tenant_id = v_tenant_id
              AND link.supplier_id = p_supplier_id
              AND link.legal_entity_id = p_legal_entity_id
              AND (p_after_offer_id IS NULL
                   OR (offer_row.id, version.revision) > (p_after_offer_id, p_after_revision))
            GROUP BY offer_row.id, offer_row.product_id, version.revision,
                     version.price_amount, version.currency_code, version.price_basis,
                     version.base_unit_code, version.package_id,
                     version.package_base_quantity, version.received_at,
                     version.valid_from, version.valid_until, version.lead_time_days,
                     version.lead_time_day_type, version.incoterms_code,
                     version.incoterms_edition, version.incoterms_named_place,
                     version.payment_terms_source_text
            ORDER BY offer_row.id, version.revision
            LIMIT p_limit + 1;
        END
        $function$;

        REVOKE ALL ON FUNCTION public.sima_read_supplier_cards(uuid, text, boolean, integer, integer)
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_read_supplier_offer_versions(uuid, uuid, uuid, integer, integer)
            FROM PUBLIC, sima_app, sima_worker;
        GRANT EXECUTE ON FUNCTION public.sima_read_supplier_cards(uuid, text, boolean, integer, integer)
            TO sima_app;
        GRANT EXECUTE ON FUNCTION public.sima_read_supplier_offer_versions(uuid, uuid, uuid, integer, integer)
            TO sima_app;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        REVOKE ALL ON FUNCTION public.sima_read_supplier_offer_versions(uuid, uuid, uuid, integer, integer)
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_read_supplier_cards(uuid, text, boolean, integer, integer)
            FROM PUBLIC, sima_app, sima_worker;
        DROP FUNCTION public.sima_read_supplier_offer_versions(uuid, uuid, uuid, integer, integer);
        DROP FUNCTION public.sima_read_supplier_cards(uuid, text, boolean, integer, integer);
        """
    )
