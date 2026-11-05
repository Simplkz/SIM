"""Add a tenant-scoped, versioned product catalog and controlled units."""

from __future__ import annotations

from alembic import op


revision = "0005_catalog"
down_revision = "0004_audit_outbox"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE public.catalog_units (
            code text PRIMARY KEY,
            dimension text NOT NULL,
            label_ru text NOT NULL,
            symbol text NOT NULL,
            CONSTRAINT ck_catalog_units_dimension
                CHECK (dimension IN ('count', 'mass', 'volume', 'length', 'area')),
            CONSTRAINT ck_catalog_units_code CHECK (code ~ '^[A-Z0-9]{1,8}$'),
            CONSTRAINT ck_catalog_units_label CHECK (char_length(btrim(label_ru)) BETWEEN 1 AND 64)
        );

        INSERT INTO public.catalog_units (code, dimension, label_ru, symbol) VALUES
            ('EA', 'count', 'штука', 'шт.'),
            ('G', 'mass', 'грамм', 'г'),
            ('KG', 'mass', 'килограмм', 'кг'),
            ('T', 'mass', 'тонна', 'т'),
            ('ML', 'volume', 'миллилитр', 'мл'),
            ('L', 'volume', 'литр', 'л'),
            ('MM', 'length', 'миллиметр', 'мм'),
            ('CM', 'length', 'сантиметр', 'см'),
            ('M', 'length', 'метр', 'м'),
            ('M2', 'area', 'квадратный метр', 'м²'),
            ('M3', 'volume', 'кубический метр', 'м³');

        CREATE TABLE public.catalog_categories (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            name text NOT NULL,
            is_archived boolean NOT NULL DEFAULT false,
            revision integer NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_catalog_categories PRIMARY KEY (tenant_id, id),
            CONSTRAINT fk_catalog_categories_tenant
                FOREIGN KEY (tenant_id) REFERENCES public.tenants(id) ON DELETE RESTRICT,
            CONSTRAINT ck_catalog_categories_name
                CHECK (char_length(btrim(name)) BETWEEN 1 AND 128),
            CONSTRAINT ck_catalog_categories_revision CHECK (revision > 0)
        );
        CREATE INDEX ix_catalog_categories_tenant_name
            ON public.catalog_categories (tenant_id, lower(name), id);

        CREATE TABLE public.catalog_category_revisions (
            tenant_id uuid NOT NULL,
            category_id uuid NOT NULL,
            revision integer NOT NULL,
            operation text NOT NULL,
            actor_user_id uuid NOT NULL,
            name text NOT NULL,
            is_archived boolean NOT NULL,
            recorded_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_catalog_category_revisions
                PRIMARY KEY (tenant_id, category_id, revision),
            CONSTRAINT fk_catalog_category_revisions_category
                FOREIGN KEY (tenant_id, category_id)
                REFERENCES public.catalog_categories(tenant_id, id) DEFERRABLE INITIALLY DEFERRED,
            CONSTRAINT fk_catalog_category_revisions_tenant
                FOREIGN KEY (tenant_id) REFERENCES public.tenants(id) ON DELETE RESTRICT,
            CONSTRAINT fk_catalog_category_revisions_actor
                FOREIGN KEY (actor_user_id) REFERENCES public.users(id) ON DELETE RESTRICT,
            CONSTRAINT ck_catalog_category_revisions_operation
                CHECK (operation IN ('created', 'updated', 'archived', 'restored')),
            CONSTRAINT ck_catalog_category_revisions_revision CHECK (revision > 0)
        );
        CREATE INDEX ix_catalog_category_revisions_tenant_recorded
            ON public.catalog_category_revisions (tenant_id, recorded_at, category_id, revision);

        CREATE FUNCTION public.sima_is_valid_gtin(p_gtin text)
        RETURNS boolean
        LANGUAGE plpgsql
        IMMUTABLE
        STRICT
        SET search_path = pg_catalog
        AS $function$
        DECLARE
            v_length integer;
            v_index integer;
            v_weight integer := 3;
            v_sum integer := 0;
        BEGIN
            v_length := char_length(p_gtin);
            IF v_length NOT IN (8, 12, 13, 14) OR p_gtin !~ '^[0-9]+$' THEN
                RETURN false;
            END IF;
            FOR v_index IN REVERSE v_length - 1 .. 1 LOOP
                v_sum := v_sum
                    + substring(p_gtin FROM v_index FOR 1)::integer * v_weight;
                v_weight := 4 - v_weight;
            END LOOP;
            RETURN substring(p_gtin FROM v_length FOR 1)::integer
                = (10 - (v_sum % 10)) % 10;
        END
        $function$;

        CREATE TABLE public.catalog_products (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            internal_code text NULL,
            name text NOT NULL,
            description text NULL,
            category_id uuid NULL,
            base_unit_code text NOT NULL,
            gtin text NULL,
            is_archived boolean NOT NULL DEFAULT false,
            revision integer NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_catalog_products PRIMARY KEY (tenant_id, id),
            CONSTRAINT fk_catalog_products_tenant
                FOREIGN KEY (tenant_id) REFERENCES public.tenants(id) ON DELETE RESTRICT,
            CONSTRAINT fk_catalog_products_category
                FOREIGN KEY (tenant_id, category_id)
                REFERENCES public.catalog_categories(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_catalog_products_unit
                FOREIGN KEY (base_unit_code) REFERENCES public.catalog_units(code) ON DELETE RESTRICT,
            CONSTRAINT ck_catalog_products_code
                CHECK (internal_code IS NULL OR
                    (internal_code = btrim(internal_code)
                     AND char_length(internal_code) BETWEEN 1 AND 128)),
            CONSTRAINT ck_catalog_products_name
                CHECK (char_length(btrim(name)) BETWEEN 1 AND 256),
            CONSTRAINT ck_catalog_products_description
                CHECK (description IS NULL OR char_length(description) <= 4000),
            CONSTRAINT ck_catalog_products_revision CHECK (revision > 0),
            CONSTRAINT ck_catalog_products_gtin
                CHECK (gtin IS NULL OR public.sima_is_valid_gtin(gtin))
        );
        CREATE UNIQUE INDEX uq_catalog_products_tenant_internal_code_ci
            ON public.catalog_products (tenant_id, lower(btrim(internal_code)))
            WHERE internal_code IS NOT NULL;
        CREATE UNIQUE INDEX uq_catalog_products_tenant_gtin
            ON public.catalog_products (tenant_id, gtin)
            WHERE gtin IS NOT NULL;
        CREATE INDEX ix_catalog_products_tenant_name
            ON public.catalog_products (tenant_id, lower(name), id);
        CREATE INDEX ix_catalog_products_tenant_category
            ON public.catalog_products (tenant_id, category_id, id);

        CREATE TABLE public.catalog_product_revisions (
            tenant_id uuid NOT NULL,
            product_id uuid NOT NULL,
            revision integer NOT NULL,
            operation text NOT NULL,
            actor_user_id uuid NOT NULL,
            name text NOT NULL,
            internal_code text NULL,
            description text NULL,
            category_id uuid NULL,
            base_unit_code text NOT NULL,
            gtin text NULL,
            is_archived boolean NOT NULL,
            recorded_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_catalog_product_revisions
                PRIMARY KEY (tenant_id, product_id, revision),
            CONSTRAINT fk_catalog_product_revisions_product
                FOREIGN KEY (tenant_id, product_id)
                REFERENCES public.catalog_products(tenant_id, id) DEFERRABLE INITIALLY DEFERRED,
            CONSTRAINT fk_catalog_product_revisions_tenant
                FOREIGN KEY (tenant_id) REFERENCES public.tenants(id) ON DELETE RESTRICT,
            CONSTRAINT fk_catalog_product_revisions_actor
                FOREIGN KEY (actor_user_id) REFERENCES public.users(id) ON DELETE RESTRICT,
            CONSTRAINT fk_catalog_product_revisions_category
                FOREIGN KEY (tenant_id, category_id)
                REFERENCES public.catalog_categories(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_catalog_product_revisions_unit
                FOREIGN KEY (base_unit_code) REFERENCES public.catalog_units(code) ON DELETE RESTRICT,
            CONSTRAINT ck_catalog_product_revisions_operation
                CHECK (operation IN ('created', 'updated', 'archived', 'restored')),
            CONSTRAINT ck_catalog_product_revisions_revision CHECK (revision > 0)
        );
        CREATE INDEX ix_catalog_product_revisions_tenant_recorded
            ON public.catalog_product_revisions (tenant_id, recorded_at, product_id, revision);

        CREATE TABLE public.catalog_product_packages (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            product_id uuid NOT NULL,
            name text NOT NULL,
            base_quantity numeric NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_catalog_product_packages PRIMARY KEY (tenant_id, id),
            CONSTRAINT fk_catalog_product_packages_product
                FOREIGN KEY (tenant_id, product_id)
                REFERENCES public.catalog_products(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT ck_catalog_product_packages_name
                CHECK (char_length(btrim(name)) BETWEEN 1 AND 128),
            CONSTRAINT ck_catalog_product_packages_quantity
                CHECK (base_quantity > 0
                    AND base_quantity::text NOT IN ('NaN', 'Infinity', '-Infinity'))
        );
        CREATE INDEX ix_catalog_product_packages_tenant_product
            ON public.catalog_product_packages (tenant_id, product_id, id);

        CREATE TABLE public.catalog_attribute_definitions (
            tenant_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            category_id uuid NOT NULL,
            attribute_key text NOT NULL,
            name text NOT NULL,
            data_type text NOT NULL,
            enum_options text[] NOT NULL DEFAULT ARRAY[]::text[],
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_catalog_attribute_definitions PRIMARY KEY (tenant_id, id),
            CONSTRAINT uq_catalog_attribute_definitions_key
                UNIQUE (tenant_id, category_id, attribute_key),
            CONSTRAINT fk_catalog_attribute_definitions_category
                FOREIGN KEY (tenant_id, category_id)
                REFERENCES public.catalog_categories(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT ck_catalog_attribute_definitions_key
                CHECK (attribute_key ~ '^[a-z][a-z0-9_]{0,63}$'),
            CONSTRAINT ck_catalog_attribute_definitions_name
                CHECK (char_length(btrim(name)) BETWEEN 1 AND 128),
            CONSTRAINT ck_catalog_attribute_definitions_type
                CHECK (data_type IN ('text', 'decimal', 'boolean', 'enum')),
            CONSTRAINT ck_catalog_attribute_definitions_enum
                CHECK (
                    (data_type = 'enum' AND cardinality(enum_options) BETWEEN 1 AND 100
                        AND array_position(enum_options, NULL) IS NULL)
                    OR (data_type <> 'enum' AND cardinality(enum_options) = 0)
                )
        );

        CREATE TABLE public.catalog_attribute_values (
            tenant_id uuid NOT NULL,
            product_id uuid NOT NULL,
            definition_id uuid NOT NULL,
            text_value text NULL,
            decimal_value numeric NULL,
            boolean_value boolean NULL,
            enum_value text NULL,
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_catalog_attribute_values
                PRIMARY KEY (tenant_id, product_id, definition_id),
            CONSTRAINT fk_catalog_attribute_values_product
                FOREIGN KEY (tenant_id, product_id)
                REFERENCES public.catalog_products(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT fk_catalog_attribute_values_definition
                FOREIGN KEY (tenant_id, definition_id)
                REFERENCES public.catalog_attribute_definitions(tenant_id, id) ON DELETE RESTRICT,
            CONSTRAINT ck_catalog_attribute_values_single_value
                CHECK (num_nonnulls(text_value, decimal_value, boolean_value, enum_value) = 1),
            CONSTRAINT ck_catalog_attribute_values_text
                CHECK (text_value IS NULL OR char_length(text_value) <= 2048),
            CONSTRAINT ck_catalog_attribute_values_decimal
                CHECK (decimal_value IS NULL OR
                    (decimal_value::text NOT IN ('NaN', 'Infinity', '-Infinity')))
        );

        CREATE FUNCTION public.sima_validate_catalog_attribute_value()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_type text;
            v_options text[];
            v_product_category uuid;
        BEGIN
            SELECT definition.data_type, definition.enum_options, product.category_id
            INTO v_type, v_options, v_product_category
            FROM public.catalog_attribute_definitions AS definition
            JOIN public.catalog_products AS product
              ON product.tenant_id = definition.tenant_id
            WHERE definition.tenant_id = NEW.tenant_id
              AND definition.id = NEW.definition_id
              AND product.id = NEW.product_id;

            IF NOT FOUND OR v_product_category IS DISTINCT FROM (
                SELECT definition.category_id
                FROM public.catalog_attribute_definitions AS definition
                WHERE definition.tenant_id = NEW.tenant_id
                  AND definition.id = NEW.definition_id
            ) THEN
                RAISE EXCEPTION 'catalog attribute category mismatch'
                    USING ERRCODE = '23514';
            END IF;

            IF NOT (
                (v_type = 'text' AND NEW.text_value IS NOT NULL)
                OR (v_type = 'decimal' AND NEW.decimal_value IS NOT NULL)
                OR (v_type = 'boolean' AND NEW.boolean_value IS NOT NULL)
                OR (v_type = 'enum' AND NEW.enum_value = ANY(v_options))
            ) THEN
                RAISE EXCEPTION 'catalog attribute value does not match its definition'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END
        $function$;

        CREATE TRIGGER catalog_attribute_value_typed
            BEFORE INSERT OR UPDATE ON public.catalog_attribute_values
            FOR EACH ROW EXECUTE FUNCTION public.sima_validate_catalog_attribute_value();

        CREATE FUNCTION public.sima_catalog_category_revision()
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
                RAISE EXCEPTION 'verified tenant membership required for category mutation'
                    USING ERRCODE = '42501';
            END IF;

            IF TG_OP = 'INSERT' THEN
                IF NEW.revision <> 1 THEN
                    RAISE EXCEPTION 'new catalog category must start at revision one'
                        USING ERRCODE = '40001';
                END IF;
                v_operation := 'created';
            ELSE
                IF NEW.id <> OLD.id OR NEW.tenant_id <> OLD.tenant_id
                   OR NEW.revision <> OLD.revision + 1 THEN
                    RAISE EXCEPTION 'stale or immutable catalog category revision'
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

            INSERT INTO public.catalog_category_revisions (
                tenant_id, category_id, revision, operation, actor_user_id, name, is_archived
            )
            VALUES (
                NEW.tenant_id, NEW.id, NEW.revision, v_operation, v_actor_user_id,
                NEW.name, NEW.is_archived
            );

            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, 'catalog.category.' || v_operation,
                'catalog_category', NEW.id, NULL
            );
            RETURN NEW;
        END
        $function$;

        CREATE TRIGGER catalog_categories_revision_audit
            BEFORE INSERT OR UPDATE ON public.catalog_categories
            FOR EACH ROW EXECUTE FUNCTION public.sima_catalog_category_revision();

        CREATE FUNCTION public.sima_reject_catalog_category_delete()
        RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            RAISE EXCEPTION 'catalog categories are archived instead of deleted'
                USING ERRCODE = '55000';
        END
        $function$;
        CREATE TRIGGER catalog_categories_no_delete
            BEFORE DELETE ON public.catalog_categories
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_catalog_category_delete();

        CREATE FUNCTION public.sima_catalog_product_revision()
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
                RAISE EXCEPTION 'verified tenant membership required for catalog mutation'
                    USING ERRCODE = '42501';
            END IF;

            IF TG_OP = 'INSERT' THEN
                IF NEW.revision <> 1 THEN
                    RAISE EXCEPTION 'new catalog product must start at revision one'
                        USING ERRCODE = '40001';
                END IF;
                v_operation := 'created';
            ELSE
                IF NEW.id <> OLD.id OR NEW.tenant_id <> OLD.tenant_id
                   OR NEW.revision <> OLD.revision + 1 THEN
                    RAISE EXCEPTION 'stale or immutable catalog product revision'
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

            IF TG_OP = 'INSERT' THEN
                INSERT INTO public.catalog_product_revisions (
                    tenant_id, product_id, revision, operation, actor_user_id, name,
                    internal_code, description, category_id, base_unit_code, gtin, is_archived
                )
                VALUES (
                    NEW.tenant_id, NEW.id, NEW.revision, v_operation, v_actor_user_id, NEW.name,
                    NEW.internal_code, NEW.description, NEW.category_id, NEW.base_unit_code,
                    NEW.gtin, NEW.is_archived
                );
            ELSE
                INSERT INTO public.catalog_product_revisions (
                    tenant_id, product_id, revision, operation, actor_user_id, name,
                    internal_code, description, category_id, base_unit_code, gtin, is_archived
                )
                VALUES (
                    NEW.tenant_id, NEW.id, NEW.revision, v_operation, v_actor_user_id, NEW.name,
                    NEW.internal_code, NEW.description, NEW.category_id, NEW.base_unit_code,
                    NEW.gtin, NEW.is_archived
                );
            END IF;

            PERFORM 1 FROM public.sima_record_audit_outbox(
                gen_random_uuid(), v_request_id, 'catalog.product.' || v_operation,
                'catalog_product', NEW.id, NULL
            );
            RETURN NEW;
        END
        $function$;

        CREATE TRIGGER catalog_products_revision_audit
            BEFORE INSERT OR UPDATE ON public.catalog_products
            FOR EACH ROW EXECUTE FUNCTION public.sima_catalog_product_revision();

        CREATE FUNCTION public.sima_reject_catalog_revision_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            RAISE EXCEPTION 'catalog revisions are append-only'
                USING ERRCODE = '55000';
        END
        $function$;
        CREATE TRIGGER catalog_product_revisions_append_only
            BEFORE UPDATE OR DELETE ON public.catalog_product_revisions
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_catalog_revision_mutation();
        CREATE TRIGGER catalog_category_revisions_append_only
            BEFORE UPDATE OR DELETE ON public.catalog_category_revisions
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_catalog_revision_mutation();

        CREATE FUNCTION public.sima_reject_catalog_product_delete()
        RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            RAISE EXCEPTION 'catalog products are archived instead of deleted'
                USING ERRCODE = '55000';
        END
        $function$;
        CREATE TRIGGER catalog_products_no_delete
            BEFORE DELETE ON public.catalog_products
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_catalog_product_delete();

        CREATE FUNCTION public.sima_guard_catalog_product_category()
        RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            IF NEW.category_id IS DISTINCT FROM OLD.category_id
               AND EXISTS (
                    SELECT 1
                    FROM public.catalog_attribute_values AS value
                    JOIN public.catalog_attribute_definitions AS definition
                      ON definition.tenant_id = value.tenant_id
                     AND definition.id = value.definition_id
                    WHERE value.tenant_id = OLD.tenant_id
                      AND value.product_id = OLD.id
                      AND definition.category_id IS DISTINCT FROM NEW.category_id
               ) THEN
                RAISE EXCEPTION 'product category conflicts with stored attributes'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END
        $function$;
        CREATE TRIGGER catalog_products_category_guard
            BEFORE UPDATE OF category_id ON public.catalog_products
            FOR EACH ROW EXECUTE FUNCTION public.sima_guard_catalog_product_category();

        DO $rls$
        DECLARE
            v_table text;
        BEGIN
            FOREACH v_table IN ARRAY ARRAY[
                'catalog_categories',
                'catalog_category_revisions',
                'catalog_products',
                'catalog_product_revisions',
                'catalog_product_packages',
                'catalog_attribute_definitions',
                'catalog_attribute_values'
            ] LOOP
                EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', v_table);
                EXECUTE format('ALTER TABLE public.%I FORCE ROW LEVEL SECURITY', v_table);
                EXECUTE format(
                    'CREATE POLICY %I ON public.%I FOR SELECT TO sima_app
                     USING (
                       tenant_id = NULLIF(current_setting(''sima.tenant_id'', true), '''')::uuid
                       AND EXISTS (
                         SELECT 1 FROM public.memberships AS membership
                         WHERE membership.tenant_id = %I.tenant_id
                           AND membership.user_id =
                             NULLIF(current_setting(''sima.user_id'', true), '''')::uuid
                       )
                     )',
                    v_table || '_read_member', v_table, v_table
                );
                EXECUTE format(
                    'CREATE POLICY %I ON public.%I TO sima_migrator
                     USING (true) WITH CHECK (true)',
                    v_table || '_migrator_all', v_table
                );
                EXECUTE format('GRANT SELECT ON public.%I TO sima_app', v_table);
                EXECUTE format(
                    'REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
                     ON public.%I FROM PUBLIC, sima_app, sima_worker',
                    v_table
                );
            END LOOP;
        END
        $rls$;

        GRANT SELECT ON public.catalog_units TO sima_app;
        REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON public.catalog_units FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_is_valid_gtin(text) FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_validate_catalog_attribute_value() FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_catalog_category_revision() FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_reject_catalog_category_delete() FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_catalog_product_revision() FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_reject_catalog_revision_mutation() FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_reject_catalog_product_delete() FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_guard_catalog_product_category() FROM PUBLIC, sima_app, sima_worker;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER catalog_products_category_guard ON public.catalog_products;
        DROP FUNCTION public.sima_guard_catalog_product_category();
        DROP TRIGGER catalog_categories_no_delete ON public.catalog_categories;
        DROP FUNCTION public.sima_reject_catalog_category_delete();
        DROP TRIGGER catalog_categories_revision_audit ON public.catalog_categories;
        DROP TRIGGER catalog_category_revisions_append_only ON public.catalog_category_revisions;
        DROP TRIGGER catalog_products_no_delete ON public.catalog_products;
        DROP FUNCTION public.sima_reject_catalog_product_delete();
        DROP TRIGGER catalog_product_revisions_append_only ON public.catalog_product_revisions;
        DROP FUNCTION public.sima_reject_catalog_revision_mutation();
        DROP FUNCTION public.sima_catalog_category_revision();
        DROP TRIGGER catalog_products_revision_audit ON public.catalog_products;
        DROP FUNCTION public.sima_catalog_product_revision();
        DROP TRIGGER catalog_attribute_value_typed ON public.catalog_attribute_values;
        DROP FUNCTION public.sima_validate_catalog_attribute_value();

        DROP TABLE public.catalog_attribute_values;
        DROP TABLE public.catalog_attribute_definitions;
        DROP TABLE public.catalog_product_packages;
        DROP TABLE public.catalog_product_revisions;
        DROP TABLE public.catalog_category_revisions;
        DROP TABLE public.catalog_products;
        DROP FUNCTION public.sima_is_valid_gtin(text);
        DROP TABLE public.catalog_categories;
        DROP TABLE public.catalog_units;
        """
    )
