"""Add synthetic-only tenant-scoped suppliers and immutable offer snapshots."""

from __future__ import annotations

from alembic import op


revision = "0006_supplier_offers"
down_revision = "0005_catalog"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        -- A product-specific package key lets offer snapshots enforce that a package
        -- belongs to the mapped product as well as to the same tenant.
        ALTER TABLE public.catalog_product_packages
            ADD CONSTRAINT uq_catalog_product_packages_tenant_product_id
            UNIQUE (tenant_id, product_id, id);

        CREATE TABLE public.suppliers (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            display_name text NOT NULL,
            legal_name text NULL,
            registered_country_code text NULL,
            is_archived boolean NOT NULL DEFAULT false,
            revision integer NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_suppliers PRIMARY KEY (tenant_id, id),
            CONSTRAINT fk_suppliers_tenant
                FOREIGN KEY (tenant_id) REFERENCES public.tenants(id) ON DELETE RESTRICT,
            CONSTRAINT ck_suppliers_display_name
                CHECK (char_length(btrim(display_name)) BETWEEN 1 AND 256),
            CONSTRAINT ck_suppliers_legal_name
                CHECK (legal_name IS NULL OR char_length(btrim(legal_name)) BETWEEN 1 AND 256),
            CONSTRAINT ck_suppliers_registered_country
                CHECK (registered_country_code IS NULL OR registered_country_code ~ '^[A-Z]{2}$'),
            CONSTRAINT ck_suppliers_revision CHECK (revision > 0)
        );
        CREATE INDEX ix_suppliers_tenant_name
            ON public.suppliers (tenant_id, lower(display_name), id);

        CREATE TABLE public.supplier_revisions (
            tenant_id uuid NOT NULL,
            supplier_id uuid NOT NULL,
            revision integer NOT NULL,
            operation text NOT NULL,
            actor_user_id uuid NOT NULL,
            display_name text NOT NULL,
            legal_name text NULL,
            registered_country_code text NULL,
            is_archived boolean NOT NULL,
            recorded_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_supplier_revisions
                PRIMARY KEY (tenant_id, supplier_id, revision),
            CONSTRAINT fk_supplier_revisions_supplier
                FOREIGN KEY (tenant_id, supplier_id)
                REFERENCES public.suppliers(tenant_id, id)
                DEFERRABLE INITIALLY DEFERRED,
            CONSTRAINT fk_supplier_revisions_actor
                FOREIGN KEY (actor_user_id) REFERENCES public.users(id) ON DELETE RESTRICT,
            CONSTRAINT ck_supplier_revisions_operation
                CHECK (operation IN ('created', 'updated', 'archived', 'restored')),
            CONSTRAINT ck_supplier_revisions_revision CHECK (revision > 0)
        );
        CREATE INDEX ix_supplier_revisions_tenant_recorded
            ON public.supplier_revisions (tenant_id, recorded_at, supplier_id, revision);

        CREATE TABLE public.supplier_identifiers (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            supplier_id uuid NOT NULL,
            country_code text NOT NULL,
            identifier_type text NOT NULL,
            identifier_value text NOT NULL,
            created_by_user_id uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_supplier_identifiers PRIMARY KEY (tenant_id, id),
            CONSTRAINT fk_supplier_identifiers_supplier
                FOREIGN KEY (tenant_id, supplier_id)
                REFERENCES public.suppliers(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_identifiers_actor
                FOREIGN KEY (created_by_user_id) REFERENCES public.users(id) ON DELETE RESTRICT,
            CONSTRAINT ck_supplier_identifiers_country
                CHECK (country_code ~ '^[A-Z]{2}$'),
            CONSTRAINT ck_supplier_identifiers_type
                CHECK (identifier_type ~ '^[a-z][a-z0-9_]{0,31}$'),
            CONSTRAINT ck_supplier_identifiers_value
                CHECK (identifier_value = btrim(identifier_value)
                    AND char_length(identifier_value) BETWEEN 1 AND 256)
        );
        CREATE INDEX ix_supplier_identifiers_supplier
            ON public.supplier_identifiers (tenant_id, supplier_id, id);

        CREATE TABLE public.supplier_legal_entity_links (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            supplier_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            created_by_user_id uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_supplier_legal_entity_links PRIMARY KEY (tenant_id, id),
            CONSTRAINT uq_supplier_legal_entity_links_scope
                UNIQUE (tenant_id, supplier_id, legal_entity_id),
            CONSTRAINT uq_supplier_legal_entity_links_supplier_id
                UNIQUE (tenant_id, supplier_id, id),
            CONSTRAINT fk_supplier_legal_entity_links_supplier
                FOREIGN KEY (tenant_id, supplier_id)
                REFERENCES public.suppliers(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_legal_entity_links_legal_entity
                FOREIGN KEY (tenant_id, legal_entity_id)
                REFERENCES public.legal_entities(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_legal_entity_links_actor
                FOREIGN KEY (created_by_user_id) REFERENCES public.users(id) ON DELETE RESTRICT
        );
        CREATE INDEX ix_supplier_legal_entity_links_entity
            ON public.supplier_legal_entity_links (tenant_id, legal_entity_id, id);

        CREATE TABLE public.supplier_product_mappings (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            supplier_legal_entity_link_id uuid NOT NULL,
            external_sku text NOT NULL,
            match_state text NOT NULL DEFAULT 'unmatched',
            product_id uuid NULL,
            created_by_user_id uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_supplier_product_mappings PRIMARY KEY (tenant_id, id),
            CONSTRAINT uq_supplier_product_mappings_tenant_id_product
                UNIQUE (tenant_id, id, product_id),
            CONSTRAINT fk_supplier_product_mappings_link
                FOREIGN KEY (tenant_id, supplier_legal_entity_link_id)
                REFERENCES public.supplier_legal_entity_links(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_product_mappings_product
                FOREIGN KEY (tenant_id, product_id)
                REFERENCES public.catalog_products(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_product_mappings_actor
                FOREIGN KEY (created_by_user_id) REFERENCES public.users(id) ON DELETE RESTRICT,
            CONSTRAINT ck_supplier_product_mappings_sku
                CHECK (char_length(btrim(external_sku)) BETWEEN 1 AND 256),
            CONSTRAINT ck_supplier_product_mappings_state
                CHECK (match_state IN ('unmatched', 'confirmed', 'ambiguous')),
            CONSTRAINT ck_supplier_product_mappings_resolution
                CHECK ((match_state = 'confirmed') = (product_id IS NOT NULL))
        );
        -- There is deliberately no SKU uniqueness: preserve source text and allow
        -- multiple candidate rows until a person resolves an ambiguity.
        CREATE INDEX ix_supplier_product_mappings_external_sku
            ON public.supplier_product_mappings
                (tenant_id, supplier_legal_entity_link_id, external_sku, id);
        CREATE INDEX ix_supplier_product_mappings_product
            ON public.supplier_product_mappings (tenant_id, product_id, id);

        CREATE TABLE public.supplier_offers (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            supplier_product_mapping_id uuid NOT NULL,
            product_id uuid NOT NULL,
            created_by_user_id uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_supplier_offers PRIMARY KEY (tenant_id, id),
            CONSTRAINT uq_supplier_offers_tenant_id_product
                UNIQUE (tenant_id, id, product_id),
            CONSTRAINT fk_supplier_offers_confirmed_mapping
                FOREIGN KEY (tenant_id, supplier_product_mapping_id, product_id)
                REFERENCES public.supplier_product_mappings(tenant_id, id, product_id)
                ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offers_actor
                FOREIGN KEY (created_by_user_id) REFERENCES public.users(id) ON DELETE RESTRICT
        );
        CREATE INDEX ix_supplier_offers_mapping
            ON public.supplier_offers (tenant_id, supplier_product_mapping_id, id);

        CREATE TABLE public.supplier_offer_versions (
            tenant_id uuid NOT NULL,
            offer_id uuid NOT NULL,
            revision integer NOT NULL,
            product_id uuid NOT NULL,
            actor_user_id uuid NOT NULL,
            received_at timestamptz NOT NULL DEFAULT now(),
            valid_from date NULL,
            valid_until date NULL,
            price_amount numeric NOT NULL,
            currency_code text NOT NULL,
            price_basis text NOT NULL,
            base_unit_code text NOT NULL,
            package_id uuid NULL,
            package_base_quantity numeric NULL,
            lead_time_days integer NULL,
            lead_time_day_type text NULL,
            incoterms_code text NULL,
            incoterms_edition integer NULL,
            incoterms_named_place text NULL,
            payment_terms_source_text text NULL,
            source_reference text NULL,
            recorded_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_supplier_offer_versions
                PRIMARY KEY (tenant_id, offer_id, revision),
            CONSTRAINT fk_supplier_offer_versions_offer_product
                FOREIGN KEY (tenant_id, offer_id, product_id)
                REFERENCES public.supplier_offers(tenant_id, id, product_id) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offer_versions_actor
                FOREIGN KEY (actor_user_id) REFERENCES public.users(id) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offer_versions_unit
                FOREIGN KEY (base_unit_code) REFERENCES public.catalog_units(code) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offer_versions_package
                FOREIGN KEY (tenant_id, product_id, package_id)
                REFERENCES public.catalog_product_packages(tenant_id, product_id, id)
                ON DELETE RESTRICT,
            CONSTRAINT ck_supplier_offer_versions_revision CHECK (revision > 0),
            CONSTRAINT ck_supplier_offer_versions_validity
                CHECK (valid_from IS NULL OR valid_until IS NULL OR valid_until >= valid_from),
            CONSTRAINT ck_supplier_offer_versions_price
                CHECK (price_amount >= 0
                    AND price_amount::text NOT IN ('NaN', 'Infinity', '-Infinity')),
            CONSTRAINT ck_supplier_offer_versions_currency
                CHECK (currency_code ~ '^[A-Z]{3}$'),
            CONSTRAINT ck_supplier_offer_versions_basis
                CHECK (
                    (price_basis = 'base_unit'
                        AND package_id IS NULL AND package_base_quantity IS NULL)
                    OR
                    (price_basis = 'package'
                        AND package_id IS NOT NULL AND package_base_quantity IS NOT NULL
                        AND package_base_quantity > 0
                        AND package_base_quantity::text NOT IN ('NaN', 'Infinity', '-Infinity'))
                ),
            CONSTRAINT ck_supplier_offer_versions_lead_time
                CHECK (
                    (lead_time_days IS NULL AND lead_time_day_type IS NULL)
                    OR
                    (lead_time_days >= 0 AND lead_time_day_type IN ('calendar', 'business'))
                ),
            CONSTRAINT ck_supplier_offer_versions_incoterms
                CHECK (
                    (incoterms_code IS NULL AND incoterms_edition IS NULL
                        AND incoterms_named_place IS NULL)
                    OR
                    (incoterms_code IS NOT NULL AND incoterms_edition IS NOT NULL
                        AND incoterms_named_place IS NOT NULL
                        AND incoterms_code ~ '^[A-Z]{3}
                        AND char_length(btrim(incoterms_named_place)) BETWEEN 1 AND 128)
                ),
            CONSTRAINT ck_supplier_offer_versions_source_text
                CHECK (payment_terms_source_text IS NULL
                    OR char_length(payment_terms_source_text) <= 2000),
            CONSTRAINT ck_supplier_offer_versions_source_reference
                CHECK (source_reference IS NULL OR
                    (source_reference = btrim(source_reference)
                     AND char_length(source_reference) BETWEEN 1 AND 512))
        );
        CREATE INDEX ix_supplier_offer_versions_validity
            ON public.supplier_offer_versions (tenant_id, offer_id, valid_from, valid_until, revision);

        CREATE TABLE public.supplier_offer_quantity_terms (
            tenant_id uuid NOT NULL,
            offer_id uuid NOT NULL,
            revision integer NOT NULL,
            product_id uuid NOT NULL,
            term_kind text NOT NULL,
            quantity numeric NOT NULL,
            quantity_basis text NOT NULL,
            unit_code text NOT NULL,
            package_id uuid NULL,
            package_base_quantity numeric NULL,
            CONSTRAINT pk_supplier_offer_quantity_terms
                PRIMARY KEY (tenant_id, offer_id, revision, term_kind),
            CONSTRAINT fk_supplier_offer_quantity_terms_version
                FOREIGN KEY (tenant_id, offer_id, revision)
                REFERENCES public.supplier_offer_versions(tenant_id, offer_id, revision)
                ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offer_quantity_terms_product
                FOREIGN KEY (tenant_id, product_id)
                REFERENCES public.catalog_products(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offer_quantity_terms_unit
                FOREIGN KEY (unit_code) REFERENCES public.catalog_units(code) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offer_quantity_terms_package
                FOREIGN KEY (tenant_id, product_id, package_id)
                REFERENCES public.catalog_product_packages(tenant_id, product_id, id)
                ON DELETE RESTRICT,
            CONSTRAINT ck_supplier_offer_quantity_terms_kind
                CHECK (term_kind IN ('minimum_order', 'order_multiple')),
            CONSTRAINT ck_supplier_offer_quantity_terms_quantity
                CHECK (quantity > 0
                    AND quantity::text NOT IN ('NaN', 'Infinity', '-Infinity')),
            CONSTRAINT ck_supplier_offer_quantity_terms_basis
                CHECK (
                    (quantity_basis = 'base_unit'
                        AND package_id IS NULL AND package_base_quantity IS NULL)
                    OR
                    (quantity_basis = 'package'
                        AND package_id IS NOT NULL AND package_base_quantity IS NOT NULL
                        AND package_base_quantity > 0
                        AND package_base_quantity::text NOT IN ('NaN', 'Infinity', '-Infinity'))
                )
        );

        CREATE FUNCTION public.sima_reject_supplier_record_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            RAISE EXCEPTION 'supplier source records are append-only'
                USING ERRCODE = '55000';
        END
        $function$;

        CREATE FUNCTION public.sima_supplier_revision_audit()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_tenant_id uuid;
            v_actor_user_id uuid;
            v_request_id uuid;
            v_operation text;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF v_tenant_id IS NULL OR v_actor_user_id IS NULL
               OR v_tenant_id <> NEW.tenant_id
               OR NOT EXISTS (
                    SELECT 1 FROM public.memberships AS membership
                    WHERE membership.tenant_id = NEW.tenant_id
                      AND membership.user_id = v_actor_user_id
               ) THEN
                RAISE EXCEPTION 'verified tenant membership required for supplier mutation'
                    USING ERRCODE = '42501';
            END IF;

            IF TG_OP = 'INSERT' THEN
                IF NEW.revision <> 1 THEN
                    RAISE EXCEPTION 'new supplier must start at revision one'
                        USING ERRCODE = '40001';
                END IF;
                v_operation := 'created';
            ELSE
                IF NEW.id <> OLD.id OR NEW.tenant_id <> OLD.tenant_id
                   OR NEW.revision <> OLD.revision + 1 THEN
                    RAISE EXCEPTION 'stale or immutable supplier revision'
                        USING ERRCODE = '40001';
                END IF;
                IF NEW.is_archived AND NOT OLD.is_archived THEN
                    v_operation := 'archived';
                ELSIF OLD.is_archived AND NOT NEW.is_archived THEN
                    v_operation := 'restored';
                ELSE
                    v_operation := 'updated';
                END IF;
            END IF;

            NEW.updated_at := now();
            v_request_id := COALESCE(
                NULLIF(current_setting('sima.request_id', true), '')::uuid,
                gen_random_uuid()
            );

            INSERT INTO public.supplier_revisions (
                tenant_id, supplier_id, revision, operation, actor_user_id,
                display_name, legal_name, registered_country_code, is_archived
            )
            VALUES (
                NEW.tenant_id, NEW.id, NEW.revision, v_operation, v_actor_user_id,
                NEW.display_name, NEW.legal_name, NEW.registered_country_code, NEW.is_archived
            );

            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, 'supplier.' || v_operation,
                'supplier', NEW.id, NULL
            );
            RETURN NEW;
        END
        $function$;

        CREATE FUNCTION public.sima_supplier_child_create_audit()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_tenant_id uuid;
            v_actor_user_id uuid;
            v_legal_entity_id uuid;
            v_request_id uuid;
            v_event_type text;
            v_subject_type text;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF v_tenant_id IS NULL OR v_actor_user_id IS NULL
               OR v_tenant_id <> NEW.tenant_id
               OR NOT EXISTS (
                    SELECT 1 FROM public.memberships AS membership
                    WHERE membership.tenant_id = NEW.tenant_id
                      AND membership.user_id = v_actor_user_id
               ) THEN
                RAISE EXCEPTION 'verified tenant membership required for supplier record'
                    USING ERRCODE = '42501';
            END IF;

            IF TG_TABLE_NAME = 'supplier_identifiers' THEN
                IF NOT EXISTS (
                    SELECT 1 FROM public.suppliers AS supplier
                    WHERE supplier.tenant_id = NEW.tenant_id
                      AND supplier.id = NEW.supplier_id
                ) THEN
                    RAISE EXCEPTION 'supplier identifier scope is unavailable'
                        USING ERRCODE = '42501';
                END IF;
                NEW.created_by_user_id := v_actor_user_id;
                NEW.created_at := now();
                v_event_type := 'supplier.identifier.created';
                v_subject_type := 'supplier_identifier';
            ELSIF TG_TABLE_NAME = 'supplier_legal_entity_links' THEN
                v_legal_entity_id := NEW.legal_entity_id;
                NEW.created_by_user_id := v_actor_user_id;
                NEW.created_at := now();
                v_event_type := 'supplier.legal_entity_link.created';
                v_subject_type := 'supplier_legal_entity_link';
            ELSIF TG_TABLE_NAME = 'supplier_product_mappings' THEN
                SELECT link.legal_entity_id INTO v_legal_entity_id
                FROM public.supplier_legal_entity_links AS link
                WHERE link.tenant_id = NEW.tenant_id
                  AND link.id = NEW.supplier_legal_entity_link_id;
                IF v_legal_entity_id IS NULL THEN
                    RAISE EXCEPTION 'supplier legal entity link is unavailable'
                        USING ERRCODE = '42501';
                END IF;
                NEW.created_by_user_id := v_actor_user_id;
                NEW.created_at := now();
                v_event_type := 'supplier.product_mapping.created';
                v_subject_type := 'supplier_product_mapping';
            ELSIF TG_TABLE_NAME = 'supplier_offers' THEN
                SELECT link.legal_entity_id INTO v_legal_entity_id
                FROM public.supplier_product_mappings AS mapping
                JOIN public.supplier_legal_entity_links AS link
                  ON link.tenant_id = mapping.tenant_id
                 AND link.id = mapping.supplier_legal_entity_link_id
                JOIN public.suppliers AS supplier
                  ON supplier.tenant_id = link.tenant_id
                 AND supplier.id = link.supplier_id
                JOIN public.catalog_products AS product
                  ON product.tenant_id = mapping.tenant_id
                 AND product.id = mapping.product_id
                WHERE mapping.tenant_id = NEW.tenant_id
                  AND mapping.id = NEW.supplier_product_mapping_id
                  AND mapping.product_id = NEW.product_id
                  AND mapping.match_state = 'confirmed'
                  AND NOT supplier.is_archived
                  AND NOT product.is_archived;
                IF v_legal_entity_id IS NULL THEN
                    RAISE EXCEPTION 'confirmed active supplier product mapping required'
                        USING ERRCODE = '42501';
                END IF;
                NEW.created_by_user_id := v_actor_user_id;
                NEW.created_at := now();
                v_event_type := 'supplier.offer.created';
                v_subject_type := 'supplier_offer';
            ELSE
                RAISE EXCEPTION 'unsupported supplier record type'
                    USING ERRCODE = '22023';
            END IF;

            IF v_legal_entity_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                WHERE scope.tenant_id = NEW.tenant_id
                  AND scope.user_id = v_actor_user_id
                  AND scope.legal_entity_id = v_legal_entity_id
            ) THEN
                RAISE EXCEPTION 'legal entity scope required for supplier record'
                    USING ERRCODE = '42501';
            END IF;

            v_request_id := COALESCE(
                NULLIF(current_setting('sima.request_id', true), '')::uuid,
                gen_random_uuid()
            );
            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, v_event_type,
                v_subject_type, NEW.id, v_legal_entity_id
            );
            RETURN NEW;
        END
        $function$;

        CREATE FUNCTION public.sima_supplier_offer_version_audit()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_actor_user_id uuid;
            v_tenant_id uuid;
            v_legal_entity_id uuid;
            v_expected_revision integer;
            v_package_base_quantity numeric;
            v_base_unit_code text;
            v_request_id uuid;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF v_tenant_id IS NULL OR v_actor_user_id IS NULL
               OR v_tenant_id <> NEW.tenant_id THEN
                RAISE EXCEPTION 'verified tenant membership required for offer version'
                    USING ERRCODE = '42501';
            END IF;

            SELECT link.legal_entity_id, product.base_unit_code
            INTO v_legal_entity_id, v_base_unit_code
            FROM public.supplier_offers AS offer
            JOIN public.supplier_product_mappings AS mapping
              ON mapping.tenant_id = offer.tenant_id
             AND mapping.id = offer.supplier_product_mapping_id
             AND mapping.product_id = offer.product_id
            JOIN public.supplier_legal_entity_links AS link
              ON link.tenant_id = mapping.tenant_id
             AND link.id = mapping.supplier_legal_entity_link_id
            JOIN public.suppliers AS supplier
              ON supplier.tenant_id = link.tenant_id
             AND supplier.id = link.supplier_id
            JOIN public.catalog_products AS product
              ON product.tenant_id = offer.tenant_id
             AND product.id = offer.product_id
            WHERE offer.tenant_id = NEW.tenant_id
              AND offer.id = NEW.offer_id
              AND offer.product_id = NEW.product_id
              AND mapping.match_state = 'confirmed'
              AND NOT supplier.is_archived
              AND NOT product.is_archived
            FOR UPDATE OF offer;

            IF v_legal_entity_id IS NULL
               OR NOT EXISTS (
                    SELECT 1 FROM public.memberships AS membership
                    WHERE membership.tenant_id = NEW.tenant_id
                      AND membership.user_id = v_actor_user_id
               )
               OR NOT EXISTS (
                    SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                    WHERE scope.tenant_id = NEW.tenant_id
                      AND scope.user_id = v_actor_user_id
                      AND scope.legal_entity_id = v_legal_entity_id
               ) THEN
                RAISE EXCEPTION 'confirmed offer mapping and legal entity scope required'
                    USING ERRCODE = '42501';
            END IF;

            IF NEW.base_unit_code <> v_base_unit_code THEN
                RAISE EXCEPTION 'offer version unit must match catalog product base unit'
                    USING ERRCODE = '23514';
            END IF;

            IF NEW.price_basis = 'package' THEN
                SELECT package.base_quantity INTO v_package_base_quantity
                FROM public.catalog_product_packages AS package
                WHERE package.tenant_id = NEW.tenant_id
                  AND package.product_id = NEW.product_id
                  AND package.id = NEW.package_id;
                IF v_package_base_quantity IS NULL
                   OR v_package_base_quantity IS DISTINCT FROM NEW.package_base_quantity THEN
                    RAISE EXCEPTION 'offer package quantity snapshot must match selected package'
                        USING ERRCODE = '23514';
                END IF;
            END IF;

            SELECT COALESCE(max(version.revision), 0) + 1
            INTO v_expected_revision
            FROM public.supplier_offer_versions AS version
            WHERE version.tenant_id = NEW.tenant_id AND version.offer_id = NEW.offer_id;
            IF NEW.revision <> v_expected_revision THEN
                RAISE EXCEPTION 'supplier offer revision is stale'
                    USING ERRCODE = '40001';
            END IF;

            NEW.actor_user_id := v_actor_user_id;
            NEW.received_at := COALESCE(NEW.received_at, now());
            NEW.recorded_at := now();
            v_request_id := COALESCE(
                NULLIF(current_setting('sima.request_id', true), '')::uuid,
                gen_random_uuid()
            );
            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, 'supplier.offer.version.created',
                'supplier_offer', NEW.offer_id, v_legal_entity_id
            );
            RETURN NEW;
        END
        $function$;

        CREATE FUNCTION public.sima_supplier_quantity_term_audit()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_actor_user_id uuid;
            v_legal_entity_id uuid;
            v_product_id uuid;
            v_base_unit_code text;
            v_request_id uuid;
            v_package_base_quantity numeric;
        BEGIN
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF NULLIF(current_setting('sima.tenant_id', true), '')::uuid IS DISTINCT FROM NEW.tenant_id
               OR v_actor_user_id IS NULL THEN
                RAISE EXCEPTION 'verified tenant context required for offer quantity term'
                    USING ERRCODE = '42501';
            END IF;

            SELECT offer.product_id, version.base_unit_code, link.legal_entity_id
            INTO v_product_id, v_base_unit_code, v_legal_entity_id
            FROM public.supplier_offer_versions AS version
            JOIN public.supplier_offers AS offer
              ON offer.tenant_id = version.tenant_id AND offer.id = version.offer_id
            JOIN public.supplier_product_mappings AS mapping
              ON mapping.tenant_id = offer.tenant_id
             AND mapping.id = offer.supplier_product_mapping_id
            JOIN public.supplier_legal_entity_links AS link
              ON link.tenant_id = mapping.tenant_id
             AND link.id = mapping.supplier_legal_entity_link_id
            WHERE version.tenant_id = NEW.tenant_id
              AND version.offer_id = NEW.offer_id
              AND version.revision = NEW.revision
              AND version.actor_user_id = v_actor_user_id;
            IF v_product_id IS NULL OR NEW.product_id IS DISTINCT FROM v_product_id OR NOT EXISTS (
                SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                WHERE scope.tenant_id = NEW.tenant_id
                  AND scope.user_id = v_actor_user_id
                  AND scope.legal_entity_id = v_legal_entity_id
            ) THEN
                RAISE EXCEPTION 'offer version actor and entity scope required for quantity term'
                    USING ERRCODE = '42501';
            END IF;

            IF NEW.unit_code <> v_base_unit_code THEN
                RAISE EXCEPTION 'quantity term unit must match product base unit'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.quantity_basis = 'package' THEN
                SELECT package.base_quantity INTO v_package_base_quantity
                FROM public.catalog_product_packages AS package
                WHERE package.tenant_id = NEW.tenant_id
                  AND package.product_id = NEW.product_id
                  AND package.product_id = v_product_id
                  AND package.id = NEW.package_id;
                IF v_package_base_quantity IS NULL
                   OR v_package_base_quantity IS DISTINCT FROM NEW.package_base_quantity THEN
                    RAISE EXCEPTION 'quantity term package snapshot must match selected package'
                        USING ERRCODE = '23514';
                END IF;
            END IF;

            v_request_id := COALESCE(
                NULLIF(current_setting('sima.request_id', true), '')::uuid,
                gen_random_uuid()
            );
            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, 'supplier.offer.quantity_term.created',
                'supplier_offer', NEW.offer_id, v_legal_entity_id
            );
            RETURN NEW;
        END
        $function$;

        CREATE TRIGGER suppliers_revision_audit
            BEFORE INSERT OR UPDATE ON public.suppliers
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_revision_audit();
        CREATE TRIGGER supplier_revisions_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_revisions
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_identifiers_create_audit
            BEFORE INSERT ON public.supplier_identifiers
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_child_create_audit();
        CREATE TRIGGER supplier_identifiers_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_identifiers
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_legal_entity_links_create_audit
            BEFORE INSERT ON public.supplier_legal_entity_links
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_child_create_audit();
        CREATE TRIGGER supplier_legal_entity_links_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_legal_entity_links
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_product_mappings_create_audit
            BEFORE INSERT ON public.supplier_product_mappings
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_child_create_audit();
        CREATE TRIGGER supplier_product_mappings_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_product_mappings
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_offers_create_audit
            BEFORE INSERT ON public.supplier_offers
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_child_create_audit();
        CREATE TRIGGER supplier_offers_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_offers
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_offer_versions_create_audit
            BEFORE INSERT ON public.supplier_offer_versions
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_offer_version_audit();
        CREATE TRIGGER supplier_offer_versions_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_offer_versions
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_offer_quantity_terms_create_audit
            BEFORE INSERT ON public.supplier_offer_quantity_terms
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_quantity_term_audit();
        CREATE TRIGGER supplier_offer_quantity_terms_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_offer_quantity_terms
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();

        DO $rls$
        DECLARE
            v_table text;
        BEGIN
            FOREACH v_table IN ARRAY ARRAY[
                'suppliers',
                'supplier_revisions',
                'supplier_identifiers',
                'supplier_legal_entity_links',
                'supplier_product_mappings',
                'supplier_offers',
                'supplier_offer_versions',
                'supplier_offer_quantity_terms'
            ] LOOP
                EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', v_table);
                EXECUTE format('ALTER TABLE public.%I FORCE ROW LEVEL SECURITY', v_table);
                EXECUTE format(
                    'CREATE POLICY %I ON public.%I TO sima_migrator
                     USING (true) WITH CHECK (true)',
                    v_table || '_migrator_all', v_table
                );
                EXECUTE format('GRANT ALL ON public.%I TO sima_migrator', v_table);
                EXECUTE format(
                    'REVOKE ALL PRIVILEGES ON public.%I FROM PUBLIC, sima_app, sima_worker',
                    v_table
                );
            END LOOP;
        END
        $rls$;

        REVOKE ALL ON FUNCTION public.sima_reject_supplier_record_mutation()
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_supplier_revision_audit()
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_supplier_child_create_audit()
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_supplier_offer_version_audit()
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_supplier_quantity_term_audit()
            FROM PUBLIC, sima_app, sima_worker;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE public.supplier_offer_quantity_terms;
        DROP TABLE public.supplier_offer_versions;
        DROP TABLE public.supplier_offers;
        DROP TABLE public.supplier_product_mappings;
        DROP TABLE public.supplier_legal_entity_links;
        DROP TABLE public.supplier_identifiers;
        DROP TABLE public.supplier_revisions;
        DROP TABLE public.suppliers;

        DROP FUNCTION public.sima_supplier_quantity_term_audit();
        DROP FUNCTION public.sima_supplier_offer_version_audit();
        DROP FUNCTION public.sima_supplier_child_create_audit();
        DROP FUNCTION public.sima_supplier_revision_audit();
        DROP FUNCTION public.sima_reject_supplier_record_mutation();

        ALTER TABLE public.catalog_product_packages
            DROP CONSTRAINT uq_catalog_product_packages_tenant_product_id;
        """
    )

                        AND incoterms_edition BETWEEN 1900 AND 9999
                        AND char_length(btrim(incoterms_named_place)) BETWEEN 1 AND 128)
                ),
            CONSTRAINT ck_supplier_offer_versions_source_text
                CHECK (payment_terms_source_text IS NULL
                    OR char_length(payment_terms_source_text) <= 2000),
            CONSTRAINT ck_supplier_offer_versions_source_reference
                CHECK (source_reference IS NULL OR
                    (source_reference = btrim(source_reference)
                     AND char_length(source_reference) BETWEEN 1 AND 512))
        );
        CREATE INDEX ix_supplier_offer_versions_validity
            ON public.supplier_offer_versions (tenant_id, offer_id, valid_from, valid_until, revision);

        CREATE TABLE public.supplier_offer_quantity_terms (
            tenant_id uuid NOT NULL,
            offer_id uuid NOT NULL,
            revision integer NOT NULL,
            term_kind text NOT NULL,
            quantity numeric NOT NULL,
            quantity_basis text NOT NULL,
            unit_code text NOT NULL,
            package_id uuid NULL,
            package_base_quantity numeric NULL,
            CONSTRAINT pk_supplier_offer_quantity_terms
                PRIMARY KEY (tenant_id, offer_id, revision, term_kind),
            CONSTRAINT fk_supplier_offer_quantity_terms_version
                FOREIGN KEY (tenant_id, offer_id, revision)
                REFERENCES public.supplier_offer_versions(tenant_id, offer_id, revision)
                ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offer_quantity_terms_unit
                FOREIGN KEY (unit_code) REFERENCES public.catalog_units(code) ON DELETE RESTRICT,
            CONSTRAINT fk_supplier_offer_quantity_terms_package
                FOREIGN KEY (tenant_id, offer_id, package_id)
                REFERENCES public.supplier_offer_versions(tenant_id, offer_id, package_id)
                DEFERRABLE INITIALLY DEFERRED,
            CONSTRAINT ck_supplier_offer_quantity_terms_kind
                CHECK (term_kind IN ('minimum_order', 'order_multiple')),
            CONSTRAINT ck_supplier_offer_quantity_terms_quantity
                CHECK (quantity > 0
                    AND quantity::text NOT IN ('NaN', 'Infinity', '-Infinity')),
            CONSTRAINT ck_supplier_offer_quantity_terms_basis
                CHECK (
                    (quantity_basis = 'base_unit'
                        AND package_id IS NULL AND package_base_quantity IS NULL)
                    OR
                    (quantity_basis = 'package'
                        AND package_id IS NOT NULL
                        AND package_base_quantity > 0
                        AND package_base_quantity::text NOT IN ('NaN', 'Infinity', '-Infinity'))
                )
        );

        CREATE FUNCTION public.sima_reject_supplier_record_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            RAISE EXCEPTION 'supplier source records are append-only'
                USING ERRCODE = '55000';
        END
        $function$;

        CREATE FUNCTION public.sima_supplier_revision_audit()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_tenant_id uuid;
            v_actor_user_id uuid;
            v_request_id uuid;
            v_operation text;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF v_tenant_id IS NULL OR v_actor_user_id IS NULL
               OR v_tenant_id <> NEW.tenant_id
               OR NOT EXISTS (
                    SELECT 1 FROM public.memberships AS membership
                    WHERE membership.tenant_id = NEW.tenant_id
                      AND membership.user_id = v_actor_user_id
               ) THEN
                RAISE EXCEPTION 'verified tenant membership required for supplier mutation'
                    USING ERRCODE = '42501';
            END IF;

            IF TG_OP = 'INSERT' THEN
                IF NEW.revision <> 1 THEN
                    RAISE EXCEPTION 'new supplier must start at revision one'
                        USING ERRCODE = '40001';
                END IF;
                v_operation := 'created';
            ELSE
                IF NEW.id <> OLD.id OR NEW.tenant_id <> OLD.tenant_id
                   OR NEW.revision <> OLD.revision + 1 THEN
                    RAISE EXCEPTION 'stale or immutable supplier revision'
                        USING ERRCODE = '40001';
                END IF;
                IF NEW.is_archived AND NOT OLD.is_archived THEN
                    v_operation := 'archived';
                ELSIF OLD.is_archived AND NOT NEW.is_archived THEN
                    v_operation := 'restored';
                ELSE
                    v_operation := 'updated';
                END IF;
            END IF;

            NEW.updated_at := now();
            v_request_id := COALESCE(
                NULLIF(current_setting('sima.request_id', true), '')::uuid,
                gen_random_uuid()
            );

            INSERT INTO public.supplier_revisions (
                tenant_id, supplier_id, revision, operation, actor_user_id,
                display_name, legal_name, registered_country_code, is_archived
            )
            VALUES (
                NEW.tenant_id, NEW.id, NEW.revision, v_operation, v_actor_user_id,
                NEW.display_name, NEW.legal_name, NEW.registered_country_code, NEW.is_archived
            );

            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, 'supplier.' || v_operation,
                'supplier', NEW.id, NULL
            );
            RETURN NEW;
        END
        $function$;

        CREATE FUNCTION public.sima_supplier_child_create_audit()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_tenant_id uuid;
            v_actor_user_id uuid;
            v_legal_entity_id uuid;
            v_request_id uuid;
            v_event_type text;
            v_subject_type text;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF v_tenant_id IS NULL OR v_actor_user_id IS NULL
               OR v_tenant_id <> NEW.tenant_id
               OR NOT EXISTS (
                    SELECT 1 FROM public.memberships AS membership
                    WHERE membership.tenant_id = NEW.tenant_id
                      AND membership.user_id = v_actor_user_id
               ) THEN
                RAISE EXCEPTION 'verified tenant membership required for supplier record'
                    USING ERRCODE = '42501';
            END IF;

            IF TG_TABLE_NAME = 'supplier_identifiers' THEN
                IF NOT EXISTS (
                    SELECT 1 FROM public.suppliers AS supplier
                    WHERE supplier.tenant_id = NEW.tenant_id
                      AND supplier.id = NEW.supplier_id
                ) THEN
                    RAISE EXCEPTION 'supplier identifier scope is unavailable'
                        USING ERRCODE = '42501';
                END IF;
                NEW.created_by_user_id := v_actor_user_id;
                NEW.created_at := now();
                v_event_type := 'supplier.identifier.created';
                v_subject_type := 'supplier_identifier';
            ELSIF TG_TABLE_NAME = 'supplier_legal_entity_links' THEN
                v_legal_entity_id := NEW.legal_entity_id;
                NEW.created_by_user_id := v_actor_user_id;
                NEW.created_at := now();
                v_event_type := 'supplier.legal_entity_link.created';
                v_subject_type := 'supplier_legal_entity_link';
            ELSIF TG_TABLE_NAME = 'supplier_product_mappings' THEN
                SELECT link.legal_entity_id INTO v_legal_entity_id
                FROM public.supplier_legal_entity_links AS link
                WHERE link.tenant_id = NEW.tenant_id
                  AND link.id = NEW.supplier_legal_entity_link_id;
                IF v_legal_entity_id IS NULL THEN
                    RAISE EXCEPTION 'supplier legal entity link is unavailable'
                        USING ERRCODE = '42501';
                END IF;
                NEW.created_by_user_id := v_actor_user_id;
                NEW.created_at := now();
                v_event_type := 'supplier.product_mapping.created';
                v_subject_type := 'supplier_product_mapping';
            ELSIF TG_TABLE_NAME = 'supplier_offers' THEN
                SELECT link.legal_entity_id INTO v_legal_entity_id
                FROM public.supplier_product_mappings AS mapping
                JOIN public.supplier_legal_entity_links AS link
                  ON link.tenant_id = mapping.tenant_id
                 AND link.id = mapping.supplier_legal_entity_link_id
                JOIN public.suppliers AS supplier
                  ON supplier.tenant_id = link.tenant_id
                 AND supplier.id = link.supplier_id
                JOIN public.catalog_products AS product
                  ON product.tenant_id = mapping.tenant_id
                 AND product.id = mapping.product_id
                WHERE mapping.tenant_id = NEW.tenant_id
                  AND mapping.id = NEW.supplier_product_mapping_id
                  AND mapping.product_id = NEW.product_id
                  AND mapping.match_state = 'confirmed'
                  AND NOT supplier.is_archived
                  AND NOT product.is_archived;
                IF v_legal_entity_id IS NULL THEN
                    RAISE EXCEPTION 'confirmed active supplier product mapping required'
                        USING ERRCODE = '42501';
                END IF;
                NEW.created_by_user_id := v_actor_user_id;
                NEW.created_at := now();
                v_event_type := 'supplier.offer.created';
                v_subject_type := 'supplier_offer';
            ELSE
                RAISE EXCEPTION 'unsupported supplier record type'
                    USING ERRCODE = '22023';
            END IF;

            IF v_legal_entity_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                WHERE scope.tenant_id = NEW.tenant_id
                  AND scope.user_id = v_actor_user_id
                  AND scope.legal_entity_id = v_legal_entity_id
            ) THEN
                RAISE EXCEPTION 'legal entity scope required for supplier record'
                    USING ERRCODE = '42501';
            END IF;

            v_request_id := COALESCE(
                NULLIF(current_setting('sima.request_id', true), '')::uuid,
                gen_random_uuid()
            );
            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, v_event_type,
                v_subject_type, NEW.id, v_legal_entity_id
            );
            RETURN NEW;
        END
        $function$;

        CREATE FUNCTION public.sima_supplier_offer_version_audit()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_actor_user_id uuid;
            v_tenant_id uuid;
            v_legal_entity_id uuid;
            v_expected_revision integer;
            v_package_base_quantity numeric;
            v_base_unit_code text;
            v_request_id uuid;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF v_tenant_id IS NULL OR v_actor_user_id IS NULL
               OR v_tenant_id <> NEW.tenant_id THEN
                RAISE EXCEPTION 'verified tenant membership required for offer version'
                    USING ERRCODE = '42501';
            END IF;

            SELECT link.legal_entity_id, product.base_unit_code
            INTO v_legal_entity_id, v_base_unit_code
            FROM public.supplier_offers AS offer
            JOIN public.supplier_product_mappings AS mapping
              ON mapping.tenant_id = offer.tenant_id
             AND mapping.id = offer.supplier_product_mapping_id
             AND mapping.product_id = offer.product_id
            JOIN public.supplier_legal_entity_links AS link
              ON link.tenant_id = mapping.tenant_id
             AND link.id = mapping.supplier_legal_entity_link_id
            JOIN public.suppliers AS supplier
              ON supplier.tenant_id = link.tenant_id
             AND supplier.id = link.supplier_id
            JOIN public.catalog_products AS product
              ON product.tenant_id = offer.tenant_id
             AND product.id = offer.product_id
            WHERE offer.tenant_id = NEW.tenant_id
              AND offer.id = NEW.offer_id
              AND offer.product_id = NEW.product_id
              AND mapping.match_state = 'confirmed'
              AND NOT supplier.is_archived
              AND NOT product.is_archived
            FOR UPDATE OF offer;

            IF v_legal_entity_id IS NULL
               OR NOT EXISTS (
                    SELECT 1 FROM public.memberships AS membership
                    WHERE membership.tenant_id = NEW.tenant_id
                      AND membership.user_id = v_actor_user_id
               )
               OR NOT EXISTS (
                    SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                    WHERE scope.tenant_id = NEW.tenant_id
                      AND scope.user_id = v_actor_user_id
                      AND scope.legal_entity_id = v_legal_entity_id
               ) THEN
                RAISE EXCEPTION 'confirmed offer mapping and legal entity scope required'
                    USING ERRCODE = '42501';
            END IF;

            IF NEW.base_unit_code <> v_base_unit_code THEN
                RAISE EXCEPTION 'offer version unit must match catalog product base unit'
                    USING ERRCODE = '23514';
            END IF;

            IF NEW.price_basis = 'package' THEN
                SELECT package.base_quantity INTO v_package_base_quantity
                FROM public.catalog_product_packages AS package
                WHERE package.tenant_id = NEW.tenant_id
                  AND package.product_id = NEW.product_id
                  AND package.id = NEW.package_id;
                IF v_package_base_quantity IS NULL
                   OR v_package_base_quantity IS DISTINCT FROM NEW.package_base_quantity THEN
                    RAISE EXCEPTION 'offer package quantity snapshot must match selected package'
                        USING ERRCODE = '23514';
                END IF;
            END IF;

            SELECT COALESCE(max(version.revision), 0) + 1
            INTO v_expected_revision
            FROM public.supplier_offer_versions AS version
            WHERE version.tenant_id = NEW.tenant_id AND version.offer_id = NEW.offer_id;
            IF NEW.revision <> v_expected_revision THEN
                RAISE EXCEPTION 'supplier offer revision is stale'
                    USING ERRCODE = '40001';
            END IF;

            NEW.actor_user_id := v_actor_user_id;
            NEW.received_at := COALESCE(NEW.received_at, now());
            NEW.recorded_at := now();
            v_request_id := COALESCE(
                NULLIF(current_setting('sima.request_id', true), '')::uuid,
                gen_random_uuid()
            );
            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, 'supplier.offer.version.created',
                'supplier_offer', NEW.offer_id, v_legal_entity_id
            );
            RETURN NEW;
        END
        $function$;

        CREATE FUNCTION public.sima_supplier_quantity_term_audit()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_actor_user_id uuid;
            v_legal_entity_id uuid;
            v_product_id uuid;
            v_base_unit_code text;
            v_request_id uuid;
            v_package_base_quantity numeric;
        BEGIN
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF NULLIF(current_setting('sima.tenant_id', true), '')::uuid IS DISTINCT FROM NEW.tenant_id
               OR v_actor_user_id IS NULL THEN
                RAISE EXCEPTION 'verified tenant context required for offer quantity term'
                    USING ERRCODE = '42501';
            END IF;

            SELECT offer.product_id, version.base_unit_code, link.legal_entity_id
            INTO v_product_id, v_base_unit_code, v_legal_entity_id
            FROM public.supplier_offer_versions AS version
            JOIN public.supplier_offers AS offer
              ON offer.tenant_id = version.tenant_id AND offer.id = version.offer_id
            JOIN public.supplier_product_mappings AS mapping
              ON mapping.tenant_id = offer.tenant_id
             AND mapping.id = offer.supplier_product_mapping_id
            JOIN public.supplier_legal_entity_links AS link
              ON link.tenant_id = mapping.tenant_id
             AND link.id = mapping.supplier_legal_entity_link_id
            WHERE version.tenant_id = NEW.tenant_id
              AND version.offer_id = NEW.offer_id
              AND version.revision = NEW.revision
              AND version.actor_user_id = v_actor_user_id;
            IF v_product_id IS NULL OR NOT EXISTS (
                SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                WHERE scope.tenant_id = NEW.tenant_id
                  AND scope.user_id = v_actor_user_id
                  AND scope.legal_entity_id = v_legal_entity_id
            ) THEN
                RAISE EXCEPTION 'offer version actor and entity scope required for quantity term'
                    USING ERRCODE = '42501';
            END IF;

            IF NEW.unit_code <> v_base_unit_code THEN
                RAISE EXCEPTION 'quantity term unit must match product base unit'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.quantity_basis = 'package' THEN
                SELECT package.base_quantity INTO v_package_base_quantity
                FROM public.catalog_product_packages AS package
                WHERE package.tenant_id = NEW.tenant_id
                  AND package.product_id = v_product_id
                  AND package.id = NEW.package_id;
                IF v_package_base_quantity IS NULL
                   OR v_package_base_quantity IS DISTINCT FROM NEW.package_base_quantity THEN
                    RAISE EXCEPTION 'quantity term package snapshot must match selected package'
                        USING ERRCODE = '23514';
                END IF;
            END IF;

            v_request_id := COALESCE(
                NULLIF(current_setting('sima.request_id', true), '')::uuid,
                gen_random_uuid()
            );
            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, 'supplier.offer.quantity_term.created',
                'supplier_offer', NEW.offer_id, v_legal_entity_id
            );
            RETURN NEW;
        END
        $function$;

        CREATE TRIGGER suppliers_revision_audit
            BEFORE INSERT OR UPDATE ON public.suppliers
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_revision_audit();
        CREATE TRIGGER supplier_revisions_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_revisions
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_identifiers_create_audit
            BEFORE INSERT ON public.supplier_identifiers
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_child_create_audit();
        CREATE TRIGGER supplier_identifiers_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_identifiers
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_legal_entity_links_create_audit
            BEFORE INSERT ON public.supplier_legal_entity_links
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_child_create_audit();
        CREATE TRIGGER supplier_legal_entity_links_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_legal_entity_links
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_product_mappings_create_audit
            BEFORE INSERT ON public.supplier_product_mappings
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_child_create_audit();
        CREATE TRIGGER supplier_product_mappings_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_product_mappings
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_offers_create_audit
            BEFORE INSERT ON public.supplier_offers
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_child_create_audit();
        CREATE TRIGGER supplier_offers_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_offers
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_offer_versions_create_audit
            BEFORE INSERT ON public.supplier_offer_versions
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_offer_version_audit();
        CREATE TRIGGER supplier_offer_versions_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_offer_versions
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();
        CREATE TRIGGER supplier_offer_quantity_terms_create_audit
            BEFORE INSERT ON public.supplier_offer_quantity_terms
            FOR EACH ROW EXECUTE FUNCTION public.sima_supplier_quantity_term_audit();
        CREATE TRIGGER supplier_offer_quantity_terms_append_only
            BEFORE UPDATE OR DELETE ON public.supplier_offer_quantity_terms
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_supplier_record_mutation();

        DO $rls$
        DECLARE
            v_table text;
        BEGIN
            FOREACH v_table IN ARRAY ARRAY[
                'suppliers',
                'supplier_revisions',
                'supplier_identifiers',
                'supplier_legal_entity_links',
                'supplier_product_mappings',
                'supplier_offers',
                'supplier_offer_versions',
                'supplier_offer_quantity_terms'
            ] LOOP
                EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', v_table);
                EXECUTE format('ALTER TABLE public.%I FORCE ROW LEVEL SECURITY', v_table);
                EXECUTE format(
                    'CREATE POLICY %I ON public.%I TO sima_migrator
                     USING (true) WITH CHECK (true)',
                    v_table || '_migrator_all', v_table
                );
                EXECUTE format('GRANT ALL ON public.%I TO sima_migrator', v_table);
                EXECUTE format(
                    'REVOKE ALL PRIVILEGES ON public.%I FROM PUBLIC, sima_app, sima_worker',
                    v_table
                );
            END LOOP;
        END
        $rls$;

        REVOKE ALL ON FUNCTION public.sima_reject_supplier_record_mutation()
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_supplier_revision_audit()
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_supplier_child_create_audit()
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_supplier_offer_version_audit()
            FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_supplier_quantity_term_audit()
            FROM PUBLIC, sima_app, sima_worker;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE public.supplier_offer_quantity_terms;
        DROP TABLE public.supplier_offer_versions;
        DROP TABLE public.supplier_offers;
        DROP TABLE public.supplier_product_mappings;
        DROP TABLE public.supplier_legal_entity_links;
        DROP TABLE public.supplier_identifiers;
        DROP TABLE public.supplier_revisions;
        DROP TABLE public.suppliers;

        DROP FUNCTION public.sima_supplier_quantity_term_audit();
        DROP FUNCTION public.sima_supplier_offer_version_audit();
        DROP FUNCTION public.sima_supplier_child_create_audit();
        DROP FUNCTION public.sima_supplier_revision_audit();
        DROP FUNCTION public.sima_reject_supplier_record_mutation();

        ALTER TABLE public.catalog_product_packages
            DROP CONSTRAINT uq_catalog_product_packages_tenant_product_id;
        """
    )
